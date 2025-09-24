#!/usr/bin/env python3
"""
Procesador de Slides con Audio y Video - Edu Video Generator
============================================================

Este módulo procesa slides educativos con el siguiente flujo:
1. Generación de audio (TTS) en paralelo
2. Generación de diapositiva markdown/MARP con prompt especializado
3. Conversión de PDF a imagen con ImageMagick
4. Conversión de imagen a video con ffmpeg usando duración del audio

Flujo completo por slide:
- Script → Audio TTS (paralelo)
- Script → Prompt → LLM → Markdown → MARP → PDF → Imagen
- Audio + Imagen → Video con duración sincronizada
"""

import os
import sys
import json
import asyncio
import tempfile
import subprocess
import time
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import requests
from datetime import datetime
import yaml
from google.cloud import storage
from openai import AzureOpenAI
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Importar módulos locales
from audio_generator import AudioGenerator
sys.path.append('./ppt-gen')
from marp_generator import MarpPresentationGenerator


@dataclass
class SlideProcessingResult:
    """Resultado del procesamiento completo de un slide"""
    slide_index: int
    slide_type: str
    success: bool
    script: str
    audio_path: Optional[str] = None
    audio_duration: float = 0.0
    markdown_content: Optional[str] = None
    pdf_path: Optional[str] = None
    image_path: Optional[str] = None
    video_path: Optional[str] = None  # URL del video en GCS
    video_url: Optional[str] = None   # URL firmada del video
    processing_time: float = 0.0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class SlideProcessingConfig:
    """Configuración para el procesamiento de slides"""
    max_workers: int = 3
    output_directory: str = "./slide_output"
    temp_directory: Optional[str] = None
    
    # Configuración de audio
    voice_id: str = "default"
    audio_quality: str = "high"
    
    # Configuración de presentación
    presentation_theme: str = "default"
    slide_format: str = "16:9"
    mobile_mode: bool = False  # Activar para formato mobile 9:16
    
    # Configuración de imagen
    image_density: int = 300  # DPI para ImageMagick
    image_format: str = "png"
    
    # Configuración de video
    video_fps: int = 1  # FPS para video estático
    video_format: str = "mp4"
    video_codec: str = "libx264"
    
    def __post_init__(self):
        if self.temp_directory is None:
            self.temp_directory = tempfile.mkdtemp(prefix="slide_processor_")


class SlideProcessor:
    """Procesador principal de slides con audio y video"""
    
    def __init__(self, config: SlideProcessingConfig):
        self.config = config
        # Crear AudioGenerator para aplicación en la nube (sin caché local)
        self.audio_generator = AudioGenerator()
        # Deshabilitar caché para aplicaciones en la nube
        self.audio_generator.use_cache = False
        
        # Crear directorios necesarios
        Path(self.config.output_directory).mkdir(parents=True, exist_ok=True)
        Path(self.config.temp_directory).mkdir(parents=True, exist_ok=True)
        
        # Cargar configuración para GCS
        self.gcs_config = self._load_gcs_config()
        
        # Configurar cliente Azure OpenAI para generación de slides
        self.openai_client = self._setup_azure_openai_client()
        
        # Prompt para generar diapositivas
        self.slide_prompt_template = """
Eres un experto en diseño de presentaciones educativas. Tu tarea es crear una diapositiva en formato Markdown compatible con MARP que acompañe perfectamente el siguiente script de audio.

SCRIPT DE AUDIO:
{script}

TIPO DE SLIDE: {slide_type}

INSTRUCCIONES:
1. Crea una diapositiva que complemente visualmente el audio
2. NO repitas exactamente el texto del script
3. Usa elementos visuales: listas, destacados, citas, etc.
4. Mantén el diseño limpio y profesional
5. Usa máximo 3-4 puntos principales por slide
6. Si es tipo "indice", crea una lista numerada clara
7. Si es tipo "desarrollo", enfócate en conceptos clave
8. Si es tipo "imagen", incluye descripción visual

FORMATO REQUERIDO:
```markdown
# Título Principal

## Subtítulo (opcional)

- Punto clave 1
- Punto clave 2  
- Punto clave 3

### Destacado importante
> Cita o concepto central

**Elementos visuales adicionales según corresponda**
```

RESPONDE SOLO CON EL MARKDOWN DE LA DIAPOSITIVA:
"""
    
    def _load_gcs_config(self) -> Dict[str, Any]:
        """Carga configuración de Google Cloud Storage"""
        try:
            with open("config.yaml", 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config.get("gcs", {})
        except Exception as e:
            print(f"⚠️  Error cargando configuración GCS: {e}")
            return {}
    
    def _setup_azure_openai_client(self) -> Optional[AzureOpenAI]:
        """Configurar cliente de Azure OpenAI para generación de slides"""
        try:
            # Verificar variables de entorno requeridas
            required_vars = [
                'AZURE_OPENAI_API_KEY_5',
                'AZURE_OPENAI_ENDPOINT_5',
                'AZURE_OPENAI_API_VERSION_5',
                'AZURE_OPENAI_DEPLOYMENT_5_MINI'
            ]
            
            missing_vars = [var for var in required_vars if not os.getenv(var)]
            if missing_vars:
                print(f"⚠️  Variables de entorno faltantes para Azure OpenAI: {missing_vars}")
                print("   Las slides se generarán con contenido hardcodeado")
                return None
            
            client = AzureOpenAI(
                api_key=os.getenv('AZURE_OPENAI_API_KEY_5'),
                api_version=os.getenv('AZURE_OPENAI_API_VERSION_5'),
                azure_endpoint=os.getenv('AZURE_OPENAI_ENDPOINT_5')
            )
            
            print("✅ Cliente Azure OpenAI configurado para generación de slides")
            return client
            
        except Exception as e:
            print(f"⚠️  Error configurando Azure OpenAI: {e}")
            print("   Las slides se generarán con contenido hardcodeado")
            return None
    
    def _upload_video_to_gcs(self, video_path: str, slide_index: int) -> Optional[str]:
        """
        Sube video a Google Cloud Storage
        
        Args:
            video_path: Ruta local del video
            slide_index: Índice del slide
            
        Returns:
            URL del video en GCS o None si falla
        """
        try:
            if not self.gcs_config.get("bucket_name") or not self.gcs_config.get("credentials_file"):
                print("⚠️  Configuración GCS incompleta, video no se subirá")
                return None
            
            # Crear cliente de GCS
            client = storage.Client.from_service_account_json(self.gcs_config.get("credentials_file"))
            bucket = client.bucket(self.gcs_config.get("bucket_name"))
            
            # Generar nombre de archivo único
            timestamp = int(time.time())
            filename = f"slide_{slide_index:03d}_{timestamp}.mp4"
            video_prefix = self.gcs_config.get("video_prefix", "videos/")
            blob_name = f"{video_prefix}{filename}"
            
            # Subir archivo
            blob = bucket.blob(blob_name)
            blob.upload_from_filename(video_path, content_type="video/mp4")
            
            # Generar URL pública
            public_url = f"https://storage.googleapis.com/{self.gcs_config.get('bucket_name')}/{blob_name}"
            
            print(f"📤 Video subido a GCS: {blob_name}")
            return public_url
            
        except Exception as e:
            print(f"❌ Error subiendo video a GCS: {str(e)}")
            return None
    
    def _generate_video_signed_url(self, video_gcs_url: str) -> Optional[str]:
        """
        Genera URL firmada para el video en GCS
        
        Args:
            video_gcs_url: URL pública del video en GCS
            
        Returns:
            URL firmada o None si falla
        """
        try:
            if not video_gcs_url:
                return None
            
            # Extraer nombre del blob de la URL
            blob_name = video_gcs_url.split('/')[-1]
            video_prefix = self.gcs_config.get("video_prefix", "videos/")
            if not blob_name.startswith(video_prefix):
                blob_name = f"{video_prefix}{blob_name}"
            
            # Usar VideoGenerator para generar URL firmada (mismo método que para audio)
            from video_generator import VideoGenerator
            video_gen = VideoGenerator("config.yaml")
            signed_url = video_gen.generate_download_signed_url_v4(blob_name, expiration_hours=24)  # 24h para videos
            
            if signed_url:
                print(f"🔗 URL firmada generada para video (válida 24h)")
                return signed_url
            else:
                print("⚠️  No se pudo generar URL firmada para video")
                return video_gcs_url  # Fallback a URL pública
            
        except Exception as e:
            print(f"❌ Error generando URL firmada para video: {str(e)}")
            return video_gcs_url  # Fallback a URL pública
    
    def _generate_audio(self, script: str, slide_index: int, slide_type: str = "unknown") -> Tuple[Optional[str], float, Optional[str]]:
        """
        Genera audio para un script
        
        Args:
            script: Texto del script
            slide_index: Índice del slide
            
        Returns:
            Tupla con (audio_path, duration, error_message)
        """
        try:
            print(f"🎵 Generando audio para slide {slide_index + 1}...")
            
            # Crear configuración de audio
            from audio_generator import AudioConfig
            audio_config = AudioConfig(
                text=script,
                voice_id=self.config.voice_id,
                output_format="mp3_44100_128" if self.config.audio_quality == "high" else "mp3_22050_64"
            )
            
            print(f"🔄 Procesando slide {slide_index + 1}: {slide_type}")
            
            # Agregar identificador único INAUDIBLE para forzar audio único
            import time
            import uuid
            import random
            
            # SOLUCIÓN DEFINITIVA: ID único por slide con timestamp + random
            timestamp_ms = int(time.time() * 1000)  # Milisegundos
            random_suffix = random.randint(1000, 9999)
            unique_id = f"{slide_index:03d}_{timestamp_ms}_{random_suffix}"
            original_text = audio_config.text
            
            # 1. NO MODIFICAMOS EL TEXTO - Solo usamos parámetros únicos
            # El texto permanece intacto para que ElevenLabs lea solo el script real
            
            # 2. Variar los parámetros de voz para cada slide de forma única
            # Esto fuerza a ElevenLabs a tratar cada request como único SIN modificar el texto
            
            # Usar el unique_id para generar variaciones determinísticas pero únicas
            hash_value = hash(unique_id) % 1000
            
            # Variaciones más amplias pero aún imperceptibles
            stability_base = 0.45 + (hash_value % 10) * 0.01  # 0.45-0.54
            similarity_base = 0.75 + (hash_value % 15) * 0.01  # 0.75-0.89
            style_base = (hash_value % 8) * 0.005  # 0.0-0.035
            
            audio_config.stability = round(stability_base, 3)
            audio_config.similarity_boost = round(similarity_base, 3)
            audio_config.style = round(style_base, 3)
            
            print(f"🔧 Audio único - ID: {unique_id} | Stability: {audio_config.stability} | Similarity: {audio_config.similarity_boost} | Style: {audio_config.style}")
            
            # Generar audio
            audio_result = self.audio_generator.generate_audio(audio_config)
            
            if not audio_result.success:
                return None, 0.0, audio_result.error_message or 'Error desconocido en generación de audio'
            
            # Obtener URL del audio y generar URL firmada para descarga
            if audio_result.audio_url:
                # Extraer el nombre del blob de la URL
                blob_name = audio_result.audio_url.split('/')[-1]
                if not blob_name.startswith('audios/'):
                    blob_name = f"audios/{blob_name}"
                
                # Generar URL firmada usando VideoGenerator (mismo método que video_avatar_gen.py)
                from video_generator import VideoGenerator
                video_gen = VideoGenerator("config.yaml")
                signed_url = video_gen.generate_download_signed_url_v4(blob_name, expiration_hours=1)
                
                if not signed_url:
                    return None, 0.0, "No se pudo generar URL firmada para el audio"
                
                # Descargar audio usando URL firmada
                audio_path = os.path.join(self.config.temp_directory, f"slide_{slide_index:03d}_audio.mp3")
                response = requests.get(signed_url)
                response.raise_for_status()
                
                with open(audio_path, 'wb') as f:
                    f.write(response.content)
                
                print(f"📁 Audio descargado usando URL firmada: {blob_name}")
            
            elif audio_result.local_path and os.path.exists(audio_result.local_path):
                # Fallback: usar archivo local si está disponible
                audio_path = os.path.join(self.config.temp_directory, f"slide_{slide_index:03d}_audio.mp3")
                import shutil
                shutil.copy2(audio_result.local_path, audio_path)
                print(f"📁 Usando archivo local: {audio_result.local_path}")
            
            else:
                return None, 0.0, "No se obtuvo URL ni archivo local de audio"
            
            # Obtener duración usando ffprobe
            duration = self._get_audio_duration(audio_path)
            
            print(f"✅ Audio generado: {duration:.2f}s")
            return audio_path, duration, None
            
        except Exception as e:
            return None, 0.0, f"Error generando audio: {str(e)}"
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """
        Obtiene la duración de un archivo de audio usando ffprobe
        
        Args:
            audio_path: Ruta al archivo de audio
            
        Returns:
            Duración en segundos
        """
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-show_entries', 
                'format=duration', '-of', 'csv=p=0', audio_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return float(result.stdout.strip())
        except Exception as e:
            print(f"⚠️  Error obteniendo duración de audio: {e}")
            # Fallback: estimar duración por número de palabras (aprox 150 palabras/minuto)
            with open(audio_path, 'rb') as f:
                # Estimación muy básica basada en tamaño de archivo
                file_size = len(f.read())
                estimated_duration = max(3.0, file_size / 50000)  # Estimación básica
                return estimated_duration
    
    def _generate_type_specific_prompt(self, script: str, slide_type: str) -> str:
        """
        Genera prompt específico según el tipo de slide
        
        Args:
            script: Script de audio
            slide_type: Tipo de slide (indice, desarrollo, imagen)
            
        Returns:
            Prompt formateado específico para el tipo
        """
        
        if slide_type == "indice":
            return f"""
Crea un ÍNDICE atrapante para esta presentación.

AUDIO: "{script}"

Crea un slide visual con:
- Título atrapante 
- Lista temas y subtemas
- Cada tema: máximo 6 palabras
- Genera expectativa y curiosidad
- Solo texto limpio, sin símbolos

"""
        
        elif slide_type == "desarrollo":
            return f"""
Crea explicaciones visuales que COMPLEMENTEN este audio.

AUDIO: "{script}"

Crea un slide con:
- Título del concepto principal
- 3-4 puntos que AMPLÍEN lo que se dice
- Cada punto: máximo 8 palabras
- NO repitas el audio exactamente
- Solo texto limpio, sin símbolos especiales

EJEMPLO:
# Depuración Literaria
• Eliminar elementos innecesarios del texto
• Conservar solo lo esencial
• Concentración máxima del mensaje
• Cada palabra debe tener propósito
"""
        
        elif slide_type == "imagen":
            # URL de imagen fallback de fal-ai
            image_url = "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg"
            
            return f"""
Crea un slide VISUAL para esta escena.

AUDIO: "{script}"

Incluye la imagen y describe la escena:
- Imagen: ![Escena]({image_url})
- 3-4 elementos visuales clave SIN emojis
- Solo texto limpio y descriptivo

EJEMPLO:
# Buenos Aires, 1940
![Escena]({image_url})

Lector descubre enciclopedia misteriosa
Periódico abierto sobre mesa porteña
Mapas y entradas superpuestas
Silueta de la ciudad desvaneciéndose
"""
        
        else:
            # Prompt genérico para otros tipos
            return f"""
TIPO: SLIDE GENERAL - Contenido engaging que complementa el audio

AUDIO: "{script}"

OBJETIVO: Crear contenido atractivo y conciso que apoye el audio

REGLAS:
• Máximo 6 elementos por slide
• Texto conciso: 4-8 palabras por elemento
• NO usar emojis ni símbolos especiales
• Solo texto limpio y markdown básico
• Complementa (no repite) el audio
• Formato visual atractivo

FORMATO:
# Título Principal
• Punto clave 1
• Punto clave 2
• Punto clave 3
"""

    def _generate_slide_markdown(self, script: str, slide_type: str) -> Optional[str]:
        """
        Genera el contenido markdown para una diapositiva usando Azure OpenAI
        
        Args:
            script: Script de audio
            slide_type: Tipo de slide
            
        Returns:
            Contenido markdown o None si falla
        """
        try:
            print(f"🤖 Generando markdown con IA para slide tipo '{slide_type}'...")
            
            # Si no hay cliente OpenAI, usar fallback hardcodeado
            if not self.openai_client:
                print("⚠️  Sin cliente OpenAI, usando contenido hardcodeado")
                return self._generate_slide_markdown_fallback(script, slide_type)
            
            # Generar prompt específico según el tipo de slide
            prompt_formatted = self._generate_type_specific_prompt(script, slide_type)
            
            start_time = time.time()
            
            # Debug del prompt antes de enviar
            print(f"🔍 DEBUG - Prompt enviado:")
            print(f"   Sistema: Eres un diseñador de slides atrapantes...")
            print(f"   Usuario: {prompt_formatted[:100]}...")
            print(f"   Modelo: {os.getenv('AZURE_OPENAI_DEPLOYMENT_5_MINI')}")
            
            # Llamada a Azure OpenAI (GPT-5-mini con parámetros soportados)
            try:
                response = self.openai_client.chat.completions.create(
                    model=os.getenv('AZURE_OPENAI_DEPLOYMENT_5_MINI'),
                    messages=[
                        {"role": "system", "content": "Eres un diseñador de slides atrapantes. Creas contenido corto y engaging que complementa el audio. Máximo 6 elementos por slide. Usa texto conciso de 4-8 palabras máximo por elemento. NO uses emojis ni símbolos especiales. Solo texto limpio y markdown básico."},
                        {"role": "user", "content": prompt_formatted}
                    ],
                    temperature=1
                )
                print(f"✅ Llamada OpenAI exitosa")
            except Exception as api_error:
                print(f"❌ Error en llamada OpenAI: {api_error}")
                return self._generate_slide_markdown_fallback(script, slide_type)
            
            # Extraer contenido y debug
            raw_content = response.choices[0].message.content
            print(f"🔍 DEBUG - Respuesta OpenAI bruta: '{raw_content}'")
            
            markdown_content = raw_content.strip() if raw_content else ""
            processing_time = time.time() - start_time
            
            # Limpiar el markdown (remover ```markdown si existe)
            if markdown_content.startswith('```markdown'):
                markdown_content = markdown_content[11:]
            if markdown_content.endswith('```'):
                markdown_content = markdown_content[:-3]
            
            markdown_content = markdown_content.strip()
            
            # Corregir headers MARP malformados de GPT-5-mini - VERSIÓN MEJORADA
            lines = markdown_content.split('\n')
            cleaned_lines = []
            in_marp_header = False
            
            for line in lines:
                line_stripped = line.strip()
                
                # Detectar inicio de header MARP
                if line_stripped == '---' and not in_marp_header:
                    in_marp_header = True
                    continue
                
                # Detectar fin de header MARP
                if line_stripped == '---' and in_marp_header:
                    in_marp_header = False
                    continue
                
                # Saltar líneas dentro del header MARP
                if in_marp_header:
                    continue
                
                # Saltar líneas sueltas de configuración MARP
                if (line_stripped.startswith('marp:') or 
                    line_stripped.startswith('class:') or
                    line_stripped.startswith('theme:') or
                    line_stripped == 'marp: true'):
                    continue
                
                cleaned_lines.append(line)
            
            markdown_content = '\n'.join(cleaned_lines).strip()
            
            # Validar que el markdown no esté vacío - criterio más permisivo
            if not markdown_content or len(markdown_content) < 5:
                print("⚠️  Markdown generado por IA muy corto, usando fallback")
                print(f"🔍 Contenido recibido: '{markdown_content}'")
                return self._generate_slide_markdown_fallback(script, slide_type)
            
            # Mostrar contenido generado para debug
            print(f"🤖 Contenido IA generado: {markdown_content[:100]}..." if len(markdown_content) > 100 else f"🤖 Contenido IA generado: {markdown_content}")
            
            print(f"✅ Markdown generado con IA en {processing_time:.2f}s")
            print(f"📄 Longitud: {len(markdown_content)} caracteres")
            
            return markdown_content
            
        except Exception as e:
            print(f"❌ Error generando markdown con IA: {e}")
            print("🔄 Usando fallback hardcodeado...")
            return self._generate_slide_markdown_fallback(script, slide_type)
    
    def _generate_slide_markdown_fallback(self, script: str, slide_type: str) -> Optional[str]:
        """
        Genera markdown hardcodeado como fallback cuando falla la IA
        
        Args:
            script: Script de audio
            slide_type: Tipo de slide
            
        Returns:
            Contenido markdown hardcodeado
        """
        try:
            print(f"📝 Generando markdown hardcodeado para '{slide_type}'...")
            
            if slide_type == "indice":
                # Parsear índice del script
                lines = script.split('.')
                items = []
                for line in lines:
                    if ')' in line and any(num in line for num in ['1)', '2)', '3)', '4)', '5)']):
                        parts = line.split(')')
                        if len(parts) > 1:
                            item = parts[1].strip()
                            if item:
                                items.append(item)
                
                markdown = f"""# Índice del Contenido

## Temas a desarrollar

{chr(10).join(f'**{i+1}.** {item}' for i, item in enumerate(items))}

---

> *Exploraremos cada punto con detalle y ejemplos prácticos*
"""
            
            elif slide_type == "desarrollo":
                # Extraer conceptos clave del script
                sentences = script.split('.')
                key_concept = sentences[0].strip() if sentences else "Concepto clave"
                
                # Crear puntos principales
                points = []
                if len(sentences) > 1:
                    for sentence in sentences[1:4]:  # Máximo 3 puntos
                        if sentence.strip() and len(sentence.strip()) > 10:
                            points.append(sentence.strip())
                
                markdown = f"""# {key_concept}

## Puntos principales

{chr(10).join(f'- {point}' for point in points[:3])}

### Concepto central
> {sentences[0] if sentences else script[:100]}

**Aplicación práctica**
- Análisis de casos específicos
- Ejemplos en contexto
"""
            
            elif slide_type == "imagen":
                # Para slides con imagen, enfocarse en la descripción visual
                markdown = f"""# Visualización del Concepto

## Escena descriptiva

{script}

### Elementos clave
- **Contexto histórico**: Situación específica en el tiempo
- **Elementos visuales**: Detalles que refuerzan el mensaje
- **Impacto conceptual**: Cómo la imagen apoya la idea principal

> *La visualización ayuda a comprender conceptos abstractos*
"""
            
            else:
                # Slide genérico
                title = script.split('.')[0] if '.' in script else "Contenido Educativo"
                markdown = f"""# {title}

## Desarrollo del tema

{script}

### Puntos de reflexión
- ¿Cómo se aplica este concepto?
- ¿Qué ejemplos podemos identificar?
- ¿Cuál es su relevancia actual?
"""
            
            print("✅ Markdown hardcodeado generado exitosamente")
            return markdown
            
        except Exception as e:
            print(f"❌ Error generando markdown hardcodeado: {e}")
            return None
    
    def _create_presentation(self, markdown_content: str, slide_index: int) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Crea presentación MARP y genera PDF e imagen
        
        Args:
            markdown_content: Contenido markdown de la diapositiva
            slide_index: Índice del slide
            
        Returns:
            Tupla con (pdf_path, image_path, error_message)
        """
        try:
            print(f"📋 Creando presentación para slide {slide_index + 1}...")
            
            # Crear archivo markdown temporal
            markdown_path = os.path.join(self.config.temp_directory, f"slide_{slide_index:03d}.md")
            
            # Configurar tema y formato según mobile_mode
            if self.config.mobile_mode:
                theme = "mobile"
                size = "1080x1920"  # Formato vertical para mobile
            else:
                theme = self.config.presentation_theme
                size = self.config.slide_format
            
            # Agregar encabezado MARP
            full_markdown = f"""---
marp: true
theme: {theme}
paginate: false
size: {size}
---

{markdown_content}
"""
            
            with open(markdown_path, 'w', encoding='utf-8') as f:
                f.write(full_markdown)
            
            # Generar PDF con MARP
            pdf_path = os.path.join(self.config.output_directory, f"slide_{slide_index:03d}.pdf")
            
            cmd_pdf = ["marp", markdown_path, "--pdf", "--output", pdf_path]
            
            # Agregar configuraciones de Puppeteer para mejor renderizado de emojis
            cmd_pdf.extend([
                "--puppeteer-arg", "--force-device-scale-factor=1",  # Mejora renderizado emojis
                "--puppeteer-arg", "--no-sandbox"  # Estabilidad en contenedores
            ])
            
            # Agregar theme mobile si está activado
            if self.config.mobile_mode:
                theme_path = os.path.join("./ppt-gen/themes/mobile.css")
                if os.path.exists(theme_path):
                    cmd_pdf.extend(["--theme-set", theme_path])
                    print(f"🎨 Usando theme mobile: {theme_path}")
                else:
                    print("⚠️  Theme mobile no encontrado, usando default")
            
            result = subprocess.run(cmd_pdf, capture_output=True, text=True, check=True)
            
            print(f"✅ PDF generado: {pdf_path}")
            
            # Convertir PDF a imagen con ImageMagick
            image_path = os.path.join(self.config.output_directory, f"slide_{slide_index:03d}.{self.config.image_format}")
            
            cmd_img = [
                "convert",
                "-density", str(self.config.image_density),
                f"{pdf_path}[0]",  # Solo la primera página
                "-quality", "95",
                image_path
            ]
            
            result = subprocess.run(cmd_img, capture_output=True, text=True, check=True)
            
            print(f"✅ Imagen generada: {image_path}")
            
            return pdf_path, image_path, None
            
        except subprocess.CalledProcessError as e:
            error_msg = f"Error en comando: {e.cmd}. Stderr: {e.stderr}"
            print(f"❌ {error_msg}")
            return None, None, error_msg
        except Exception as e:
            error_msg = f"Error creando presentación: {str(e)}"
            print(f"❌ {error_msg}")
            return None, None, error_msg
    
    def _create_video(self, image_path: str, audio_path: str, audio_duration: float, slide_index: int) -> Tuple[Optional[str], Optional[str]]:
        """
        Crea video combinando imagen estática con audio
        
        Args:
            image_path: Ruta de la imagen
            audio_path: Ruta del audio
            audio_duration: Duración del audio en segundos
            slide_index: Índice del slide
            
        Returns:
            Tupla con (video_path, error_message)
        """
        try:
            print(f"🎬 Creando video para slide {slide_index + 1} (duración: {audio_duration:.2f}s)...")
            
            video_path = os.path.join(self.config.output_directory, f"slide_{slide_index:03d}.{self.config.video_format}")
            
            # Comando ffmpeg para crear video con imagen estática y audio
            cmd = [
                "ffmpeg", "-y",  # Sobrescribir archivo existente
                "-loop", "1",  # Loop de la imagen
                "-i", image_path,  # Imagen de entrada
                "-i", audio_path,  # Audio de entrada
                "-c:v", self.config.video_codec,  # Codec de video
                "-t", str(audio_duration),  # Duración del video
                "-pix_fmt", "yuv420p",  # Formato de píxeles compatible
                "-r", str(self.config.video_fps),  # FPS
                "-shortest",  # Terminar cuando termine el stream más corto
                video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            print(f"✅ Video generado localmente: {video_path}")
            
            # Subir video a GCS
            video_gcs_url = self._upload_video_to_gcs(video_path, slide_index)
            if video_gcs_url:
                # Generar URL firmada
                signed_url = self._generate_video_signed_url(video_gcs_url)
                print(f"✅ Video disponible en GCS con URL firmada")
                return signed_url or video_gcs_url, None
            else:
                # Fallback: usar archivo local
                print("⚠️  Video no se pudo subir a GCS, usando archivo local")
                return video_path, None
            
        except subprocess.CalledProcessError as e:
            error_msg = f"Error en ffmpeg: {e.stderr}"
            print(f"❌ {error_msg}")
            return None, error_msg
        except Exception as e:
            error_msg = f"Error creando video: {str(e)}"
            print(f"❌ {error_msg}")
            return None, error_msg
    
    def _process_single_slide(self, slide_data: Dict[str, Any], slide_index: int) -> SlideProcessingResult:
        """
        Procesa un slide completo con todo el flujo
        
        Args:
            slide_data: Datos del slide
            slide_index: Índice del slide
            
        Returns:
            SlideProcessingResult con todos los resultados
        """
        start_time = time.time()
        script = slide_data.get('script', '')
        slide_type = slide_data.get('type', 'desarrollo')
        
        print(f"\n🚀 Procesando slide {slide_index + 1} (tipo: {slide_type})")
        print(f"📄 Script: {script[:80]}...")
        
        result = SlideProcessingResult(
            slide_index=slide_index,
            slide_type=slide_type,
            success=False,
            script=script
        )
        
        try:
            # Paso 1: Generar audio en paralelo (ya se hace en el futuro)
            audio_path, audio_duration, audio_error = self._generate_audio(script, slide_index, slide_type)
            
            if audio_error:
                result.error_message = audio_error
                result.processing_time = time.time() - start_time
                return result
            
            result.audio_path = audio_path
            result.audio_duration = audio_duration
            
            # Paso 2: Generar markdown para la diapositiva
            markdown_content = self._generate_slide_markdown(script, slide_type)
            
            if not markdown_content:
                result.error_message = "Error generando contenido markdown"
                result.processing_time = time.time() - start_time
                return result
            
            result.markdown_content = markdown_content
            
            # Paso 3: Crear presentación (PDF e imagen)
            pdf_path, image_path, presentation_error = self._create_presentation(markdown_content, slide_index)
            
            if presentation_error:
                result.error_message = presentation_error
                result.processing_time = time.time() - start_time
                return result
            
            result.pdf_path = pdf_path
            result.image_path = image_path
            
            # Paso 4: Crear video con imagen y audio
            video_path, video_error = self._create_video(image_path, audio_path, audio_duration, slide_index)
            
            if video_error:
                result.error_message = video_error
                result.processing_time = time.time() - start_time
                return result
            
            result.video_path = video_path
            # Si video_path es una URL firmada, también guardarla en video_url
            if video_path and video_path.startswith('https://'):
                result.video_url = video_path
            result.success = True
            result.processing_time = time.time() - start_time
            
            # Agregar metadata
            result.metadata = {
                'script_length': len(script),
                'markdown_length': len(markdown_content),
                'audio_duration': audio_duration,
                'image_size': os.path.getsize(image_path) if image_path else 0,
                'video_size': os.path.getsize(video_path) if video_path else 0
            }
            
            print(f"✅ Slide {slide_index + 1} completado en {result.processing_time:.2f}s")
            return result
            
        except Exception as e:
            result.error_message = f"Error crítico procesando slide: {str(e)}"
            result.processing_time = time.time() - start_time
            print(f"❌ Error crítico en slide {slide_index + 1}: {str(e)}")
            return result
    
    def process_slides(self, slides_data: List[Dict[str, Any]]) -> List[SlideProcessingResult]:
        """
        Procesa todos los slides en paralelo
        
        Args:
            slides_data: Lista con datos de los slides
            
        Returns:
            Lista de SlideProcessingResult
        """
        print(f"🚀 Iniciando procesamiento de {len(slides_data)} slides...")
        print(f"👥 Usando {self.config.max_workers} workers paralelos")
        
        start_time = time.time()
        results = []
        
        # Ejecutar procesamiento paralelo
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # Enviar todas las tareas
            future_to_slide = {
                executor.submit(self._process_single_slide, slide_data, idx): (slide_data, idx)
                for idx, slide_data in enumerate(slides_data)
            }
            
            # Recopilar resultados conforme se completan
            for future in as_completed(future_to_slide):
                slide_data, slide_idx = future_to_slide[future]
                try:
                    result = future.result()
                    results.append(result)
                    
                    # Mostrar progreso
                    status = "✅" if result.success else "❌"
                    print(f"{status} Slide {slide_idx + 1}/{len(slides_data)} - {result.processing_time:.2f}s")
                    
                except Exception as e:
                    # Crear resultado de error para slides que fallaron completamente
                    error_result = SlideProcessingResult(
                        slide_index=slide_idx,
                        slide_type=slide_data.get('type', 'unknown'),
                        success=False,
                        script=slide_data.get('script', ''),
                        error_message=f"Error crítico: {str(e)}"
                    )
                    results.append(error_result)
                    print(f"❌ Error crítico en slide {slide_idx + 1}: {str(e)}")
        
        # Ordenar resultados por índice
        results.sort(key=lambda x: x.slide_index)
        
        total_time = time.time() - start_time
        successful_slides = sum(1 for r in results if r.success)
        
        print(f"\n📊 Procesamiento completado:")
        print(f"   ⏱️  Tiempo total: {total_time:.2f}s")
        print(f"   ✅ Slides exitosos: {successful_slides}/{len(slides_data)}")
        print(f"   ❌ Slides fallidos: {len(slides_data) - successful_slides}/{len(slides_data)}")
        
        return results
    
    def save_results(self, results: List[SlideProcessingResult], output_path: str) -> None:
        """
        Guarda los resultados del procesamiento
        
        Args:
            results: Lista de resultados
            output_path: Ruta del archivo de salida
        """
        try:
            results_data = {
                'timestamp': datetime.now().isoformat(),
                'config': asdict(self.config),
                'total_slides': len(results),
                'successful_slides': sum(1 for r in results if r.success),
                'results': [asdict(result) for result in results]
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results_data, f, indent=2, ensure_ascii=False)
            
            print(f"💾 Resultados guardados en: {output_path}")
            
        except Exception as e:
            print(f"❌ Error guardando resultados: {str(e)}")
    
    def concatenate_videos(self, results: List[SlideProcessingResult]) -> Optional[str]:
        """
        Concatena todos los videos individuales en un video final usando URLs directamente
        
        Args:
            results: Lista de resultados de procesamiento de slides
            
        Returns:
            URL firmada del video final concatenado o None si hay error
        """
        try:
            print("🎬 Iniciando concatenación de videos...")
            
            # Filtrar solo resultados exitosos con video
            successful_results = [r for r in results if r.success and r.video_path]
            
            if len(successful_results) == 0:
                print("❌ No hay videos exitosos para concatenar")
                return None
            
            # Ordenar por slide_index para mantener el orden correcto
            successful_results.sort(key=lambda x: x.slide_index)
            
            print(f"📹 Concatenando {len(successful_results)} videos directamente desde URLs...")
            
            # Crear directorio temporal solo para archivo de lista
            temp_video_dir = os.path.join(self.config.temp_directory, "videos_concat")
            Path(temp_video_dir).mkdir(parents=True, exist_ok=True)
            
            # Crear archivo de lista para FFmpeg con URLs directas
            concat_list_path = os.path.join(temp_video_dir, "concat_list.txt")
            with open(concat_list_path, 'w') as f:
                for i, result in enumerate(successful_results):
                    # FFmpeg puede usar URLs directamente
                    f.write(f"file '{result.video_path}'\n")
                    print(f"📹 Video {i+1}: {result.slide_type} ({result.audio_duration:.1f}s)")
            
            # Nombre del video final
            timestamp = int(time.time())
            final_video_name = f"final_video_{timestamp}.mp4"
            final_video_path = os.path.join(self.config.output_directory, final_video_name)
            
            # Concatenar videos con FFmpeg usando URLs directas
            print("🔄 Concatenando videos con FFmpeg (desde URLs)...")
            ffmpeg_cmd = [
                'ffmpeg',
                '-f', 'concat',
                '-safe', '0',
                '-protocol_whitelist', 'file,http,https,tcp,tls',  # Permitir URLs HTTPS
                '-i', concat_list_path,
                '-c', 'copy',  # Copy streams sin re-encoding para velocidad
                '-y',  # Sobrescribir archivo si existe
                final_video_path
            ]
            
            result_ffmpeg = subprocess.run(
                ffmpeg_cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            if not os.path.exists(final_video_path):
                print("❌ Error: Video final no se generó")
                return None
            
            # Obtener duración total del video final
            duration_cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-show_entries', 'format=duration',
                '-of', 'csv=p=0',
                final_video_path
            ]
            
            duration_result = subprocess.run(duration_cmd, capture_output=True, text=True)
            total_duration = float(duration_result.stdout.strip()) if duration_result.returncode == 0 else 0
            
            print(f"✅ Video final generado: {final_video_name}")
            print(f"⏱️ Duración total: {total_duration:.2f}s")
            print(f"📁 Tamaño: {os.path.getsize(final_video_path) / (1024*1024):.2f} MB")
            
            # Subir video final a GCS
            print("📤 Subiendo video final a GCS...")
            
            # Cargar configuración GCS
            with open('config.yaml', 'r') as f:
                config = yaml.safe_load(f)
            
            gcs_config = config.get('gcs', {})
            credentials_file = gcs_config.get('credentials_file', 'gcp-creds.json')
            bucket_name = gcs_config.get('bucket_name', 'ai-content-generator')
            video_prefix = gcs_config.get('video_prefix', 'videos/')
            
            # Crear cliente GCS
            client = storage.Client.from_service_account_json(credentials_file)
            bucket = client.bucket(bucket_name)
            
            # Subir archivo
            blob_name = f"{video_prefix}{final_video_name}"
            blob = bucket.blob(blob_name)
            
            with open(final_video_path, 'rb') as f:
                blob.upload_from_file(f, content_type="video/mp4")
            
            print(f"✅ Video final subido a GCS: {blob_name}")
            
            # Generar URL firmada para el video final
            from video_generator import VideoGenerator
            video_gen = VideoGenerator("config.yaml")
            signed_url = video_gen.generate_download_signed_url_v4(blob_name, expiration_hours=24)
            
            if signed_url:
                print(f"🔗 URL firmada generada (válida 24h)")
                return signed_url
            else:
                print("❌ Error generando URL firmada")
                return None
                
        except subprocess.CalledProcessError as e:
            print(f"❌ Error en FFmpeg: {e}")
            print(f"STDERR: {e.stderr}")
            return None
        except Exception as e:
            print(f"❌ Error en concatenación: {str(e)}")
            return None


def check_dependencies() -> Dict[str, bool]:
    """Verifica que las dependencias necesarias estén instaladas"""
    deps = {
        "marp": False,
        "imagemagick": False,
        "ffmpeg": False,
        "ffprobe": False
    }
    
    # Verificar marp-cli
    try:
        subprocess.run(["marp", "--version"], capture_output=True, check=True)
        deps["marp"] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
        
    # Verificar ImageMagick
    try:
        subprocess.run(["convert", "-version"], capture_output=True, check=True)
        deps["imagemagick"] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    # Verificar ffmpeg
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        deps["ffmpeg"] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    # Verificar ffprobe
    try:
        subprocess.run(["ffprobe", "-version"], capture_output=True, check=True)
        deps["ffprobe"] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
        
    return deps


def process_slides_from_json(
    json_path: str, 
    config: Optional[SlideProcessingConfig] = None
) -> Tuple[List[SlideProcessingResult], Dict[str, Any]]:
    """
    Función de conveniencia para procesar slides desde archivo JSON
    
    Args:
        json_path: Ruta al archivo JSON con los slides
        config: Configuración opcional
        
    Returns:
        Tupla con (resultados, resumen)
    """
    # Usar configuración por defecto si no se proporciona
    if config is None:
        config = SlideProcessingConfig()
    
    # Cargar slides desde archivo
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            slides_data = json.load(f)
    except Exception as e:
        raise ValueError(f"Error cargando archivo JSON: {str(e)}")
    
    # Crear procesador y procesar slides
    processor = SlideProcessor(config)
    results = processor.process_slides(slides_data)
    
    # Crear resumen
    successful_results = [r for r in results if r.success]
    total_duration = sum(r.audio_duration for r in successful_results)
    
    summary = {
        'total_slides': len(results),
        'successful_slides': len(successful_results),
        'failed_slides': len(results) - len(successful_results),
        'success_rate': len(successful_results) / len(results) * 100,
        'total_audio_duration': total_duration,
        'total_processing_time': sum(r.processing_time for r in results),
        'average_processing_time': sum(r.processing_time for r in results) / len(results),
        'errors': [{'slide_index': r.slide_index, 'error': r.error_message} 
                  for r in results if not r.success and r.error_message]
    }
    
    # Guardar resultados
    results_path = os.path.join(config.output_directory, "slide_processing_results.json")
    processor.save_results(results, results_path)
    
    return results, summary


if __name__ == "__main__":
    print("🎓 Procesador de Slides con Audio y Video")
    print("=" * 45)
    
    # Verificar dependencias
    print("🔍 Verificando dependencias...")
    deps = check_dependencies()
    for dep, available in deps.items():
        status = "✅" if available else "❌"
        print(f"   {status} {dep}")
    
    missing_deps = [dep for dep, available in deps.items() if not available]
    if missing_deps:
        print(f"\n❌ Faltan dependencias: {', '.join(missing_deps)}")
        print("Instala las dependencias faltantes antes de continuar.")
        sys.exit(1)
    
    print("✅ Todas las dependencias están disponibles")
    
    # Configuración para prueba
    config = SlideProcessingConfig(
        max_workers=2,
        output_directory="./slide_test_output",
        voice_id="default",
        audio_quality="medium",
        presentation_theme="default"
    )
    
    # Procesar slides de prueba
    try:
        results, summary = process_slides_from_json("guion_test_ppt.json", config)
        
        print(f"\n📈 Resumen del procesamiento:")
        print(f"   🎬 Total de slides: {summary['total_slides']}")
        print(f"   ✅ Exitosos: {summary['successful_slides']}")
        print(f"   ❌ Fallidos: {summary['failed_slides']}")
        print(f"   📊 Tasa de éxito: {summary['success_rate']:.1f}%")
        print(f"   🎵 Duración total de audio: {summary['total_audio_duration']:.2f}s")
        print(f"   ⏱️  Tiempo de procesamiento: {summary['total_processing_time']:.2f}s")
        
        if summary['errors']:
            print("\n⚠️  Errores encontrados:")
            for error in summary['errors']:
                print(f"   Slide {error['slide_index'] + 1}: {error['error']}")
        
        print(f"\n🎉 ¡Procesamiento completado! Revisa: {config.output_directory}")
        
    except Exception as e:
        print(f"❌ Error durante el procesamiento: {str(e)}")
        sys.exit(1)
