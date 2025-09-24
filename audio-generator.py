#!/usr/bin/env python3
"""
Generador de Audio Educativo - ElevenLabs TTS
============================================

Este módulo proporciona funcionalidades para generar audio de alta calidad
usando ElevenLabs TTS con soporte para múltiples voces, configuración flexible
y almacenamiento en Google Cloud Storage.

Funciones principales:
- Generación de audio con ElevenLabs
- Gestión de voces y configuración
- Almacenamiento en GCS con URLs firmadas
- Procesamiento en lote de múltiples textos
"""

import os
import time
import logging
import hashlib
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import yaml
import requests
from google.cloud import storage
import datetime
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


@dataclass
class AudioConfig:
    """Configuración para la generación de audio"""
    text: str
    voice_id: str = "default"
    model: str = "eleven_multilingual_v2"
    stability: float = 0.5
    similarity_boost: float = 0.8
    style: float = 0.0
    use_speaker_boost: bool = True
    output_format: str = "mp3_44100_128"


@dataclass
class AudioResult:
    """Resultado de la generación de audio"""
    success: bool
    audio_url: Optional[str] = None
    local_path: Optional[str] = None
    processing_time: float = 0.0
    error_message: Optional[str] = None
    file_size_bytes: Optional[int] = None


class AudioGenerator:
    """
    Generador principal de audio educativo con ElevenLabs
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Inicializa el generador de audio
        
        Args:
            config_path: Ruta al archivo de configuración
        """
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        self.cache_dir = Path("cache")
        self.cache_dir.mkdir(exist_ok=True)
        # Flag para habilitar/deshabilitar caché (útil para aplicaciones en la nube)
        self.use_cache = True
        
        # Verificar API key
        self.api_key = os.getenv("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError("ELEVENLABS_API_KEY no está configurada")
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Carga la configuración desde archivo YAML"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                config = yaml.safe_load(file)
                return config
        except FileNotFoundError:
            self.logger.warning(f"Archivo de configuración {config_path} no encontrado, usando configuración por defecto")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Configuración por defecto"""
        return {
            "elevenlabs": {
                "api_key": "${ELEVENLABS_API_KEY}",
                "base_url": "https://api.elevenlabs.io/v1",
                "default_voice": "EXAVITQu4vr4xnSDxMaL"
            },
            "gcs": {
                "credentials_file": "gcp-creds.json",
                "bucket_name": "ai-content-generator",
                "audio_prefix": "audios/"
            },
            "voices": {
                "educational": {
                    "profesor_masculino": "pNInz6obpgDQGcFmaJgB",
                    "profesora_femenina": "21m00Tcm4TlvDq8ikWAM",
                    "narrador_masculino": "ErXwobaYiN019PkySvjV",
                    "narradora_femenina": "EXAVITQu4vr4xnSDxMaL"
                }
            }
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Configura el sistema de logging"""
        logger = logging.getLogger("AudioGenerator")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _get_voice_id(self, voice_identifier: str) -> str:
        """
        Obtiene el ID de voz desde el identificador
        
        Args:
            voice_identifier: Nombre de voz o ID directo
            
        Returns:
            ID de voz de ElevenLabs
        """
        if voice_identifier == "default":
            return self.config["elevenlabs"]["default_voice"]
        
        # Buscar en voces educativas
        educational_voices = self.config.get("voices", {}).get("educational", {})
        if voice_identifier in educational_voices:
            return educational_voices[voice_identifier]
        
        # Buscar en voces populares
        popular_voices = self.config.get("voices", {}).get("popular", {})
        if voice_identifier in popular_voices:
            return popular_voices[voice_identifier]
        
        # Asumir que es un ID directo
        return voice_identifier
    
    def _get_cache_key(self, config: AudioConfig) -> str:
        """Genera clave única para caché"""
        content = f"{config.text}_{config.voice_id}_{config.model}_{config.stability}_{config.similarity_boost}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _is_cached(self, cache_key: str) -> Optional[str]:
        """Verifica si el audio está en caché"""
        cache_file = self.cache_dir / f"{cache_key}.mp3"
        if cache_file.exists():
            return str(cache_file)
        return None
    
    def generate_audio(self, config: AudioConfig) -> AudioResult:
        """
        Genera audio usando ElevenLabs TTS
        
        Args:
            config: Configuración del audio
            
        Returns:
            Resultado de la generación
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"Generando audio: {config.text[:50]}...")
            
            # Verificar caché solo si está habilitado
            cache_key = self._get_cache_key(config)
            if self.use_cache:
                cached_file = self._is_cached(cache_key)
                if cached_file:
                    self.logger.info("Usando audio del caché")
                    return AudioResult(
                        success=True,
                        local_path=cached_file,
                        processing_time=time.time() - start_time,
                        file_size_bytes=os.path.getsize(cached_file)
                    )
            
            # Obtener ID de voz
            voice_id = self._get_voice_id(config.voice_id)
            
            # Preparar request
            url = f"{self.config['elevenlabs']['base_url']}/text-to-speech/{voice_id}"
            headers = {
                "xi-api-key": self.api_key,
                "Accept": "audio/mpeg",
                "Content-Type": "application/json"
            }
            
            data = {
                "text": config.text,
                "model_id": config.model,
                "voice_settings": {
                    "stability": config.stability,
                    "similarity_boost": config.similarity_boost,
                    "style": config.style,
                    "use_speaker_boost": config.use_speaker_boost
                }
            }
            
            # Realizar request
            self.logger.info(f"Llamando a ElevenLabs con voz: {voice_id}")
            response = requests.post(url, headers=headers, json=data, timeout=60)
            response.raise_for_status()
            
            # Obtener bytes del audio
            audio_bytes = response.content
            file_size = len(audio_bytes)
            
            # Crear archivo temporal o de caché según configuración
            cache_file = self.cache_dir / f"{cache_key}.mp3"
            if self.use_cache:
                # Modo caché: guardar permanentemente
                with open(cache_file, 'wb') as f:
                    f.write(audio_bytes)
                local_file_path = str(cache_file)
            else:
                # Modo nube: crear archivo temporal
                import tempfile
                temp_file = tempfile.NamedTemporaryFile(suffix='.mp3', delete=False)
                temp_file.write(audio_bytes)
                temp_file.close()
                local_file_path = temp_file.name
            
            processing_time = time.time() - start_time
            
            # Intentar subir a GCS si está configurado
            gcs_url = None
            gcs_config = self.config.get("gcs", {})
            if gcs_config.get("bucket_name") and gcs_config.get("credentials_file"):
                gcs_url = self._upload_to_gcs(audio_bytes, config.text)
            
            self.logger.info(f"Audio generado exitosamente en {processing_time:.2f}s")
            
            return AudioResult(
                success=True,
                audio_url=gcs_url,
                local_path=local_file_path,
                processing_time=processing_time,
                file_size_bytes=file_size
            )
            
        except Exception as e:
            error_msg = f"Error generando audio: {str(e)}"
            self.logger.error(error_msg)
            return AudioResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
    
    def _upload_to_gcs(self, audio_bytes: bytes, text: str) -> Optional[str]:
        """
        Sube audio a Google Cloud Storage
        
        Args:
            audio_bytes: Bytes del audio
            text: Texto original (para generar nombre)
            
        Returns:
            URL del audio subido o None si falla
        """
        try:
            gcs_config = self.config.get("gcs", {})
            credentials_file = gcs_config.get("credentials_file")
            bucket_name = gcs_config.get("bucket_name")
            audio_prefix = gcs_config.get("audio_prefix", "audios/")
            
            if not credentials_file or not bucket_name:
                self.logger.warning("Configuración de GCS incompleta")
                return None
            
            # Crear cliente de GCS
            client = storage.Client.from_service_account_json(credentials_file)
            bucket = client.bucket(bucket_name)
            
            # Generar nombre de archivo único con timestamp de alta resolución
            import uuid
            timestamp = int(time.time() * 1000)  # Milisegundos para mayor unicidad
            unique_suffix = str(uuid.uuid4())[:8]  # 8 caracteres únicos
            filename = f"audio_{timestamp}_{unique_suffix}.mp3"
            blob_name = f"{audio_prefix}{filename}"
            
            # Subir archivo
            blob = bucket.blob(blob_name)
            blob.upload_from_string(audio_bytes, content_type="audio/mpeg")
            
            # Generar URL pública
            public_url = f"https://storage.googleapis.com/{bucket_name}/{blob_name}"
            
            self.logger.info(f"Audio subido a GCS: {public_url}")
            return public_url
            
        except Exception as e:
            self.logger.error(f"Error subiendo a GCS: {str(e)}")
            return None
    
    def generate_signed_url(self, blob_name: str, expiration_hours: int = 1) -> Optional[str]:
        """
        Genera URL firmada para un archivo en GCS
        
        Args:
            blob_name: Nombre del archivo en el bucket
            expiration_hours: Horas de validez
            
        Returns:
            URL firmada o None si falla
        """
        try:
            gcs_config = self.config.get("gcs", {})
            bucket_name = gcs_config.get("bucket_name")
            credentials_file = gcs_config.get("credentials_file")
            
            if not bucket_name or not credentials_file:
                self.logger.error("Configuración de GCS incompleta")
                return None
            
            client = storage.Client.from_service_account_json(credentials_file)
            bucket = client.bucket(bucket_name)
            blob = bucket.blob(blob_name)
            
            # Verificar que el archivo existe
            if not blob.exists():
                self.logger.error(f"Archivo no encontrado: {blob_name}")
                return None
            
            # Generar URL firmada
            url = blob.generate_signed_url(
                version="v4",
                expiration=datetime.timedelta(hours=expiration_hours),
                method="GET"
            )
            
            self.logger.info(f"URL firmada generada para {blob_name}")
            return url
            
        except Exception as e:
            self.logger.error(f"Error generando URL firmada: {str(e)}")
            return None
    
    def generate_audio_batch(self, configs: List[AudioConfig]) -> List[AudioResult]:
        """
        Genera múltiples audios en secuencia
        
        Args:
            configs: Lista de configuraciones de audio
            
        Returns:
            Lista de resultados
        """
        self.logger.info(f"Generando {len(configs)} audios en lote")
        
        results = []
        for i, config in enumerate(configs, 1):
            self.logger.info(f"Procesando audio {i}/{len(configs)}")
            result = self.generate_audio(config)
            results.append(result)
            
            # Pausa entre requests para evitar rate limiting
            if i < len(configs):
                time.sleep(1)
        
        successful = sum(1 for r in results if r.success)
        self.logger.info(f"Lote completado: {successful}/{len(configs)} audios generados")
        
        return results
    
    def list_available_voices(self) -> Dict[str, str]:
        """
        Lista las voces disponibles desde la configuración
        
        Returns:
            Diccionario con nombre -> ID de voz
        """
        voices = {}
        
        # Voces educativas
        educational = self.config.get("voices", {}).get("educational", {})
        for name, voice_id in educational.items():
            voices[f"educational_{name}"] = voice_id
        
        # Voces populares
        popular = self.config.get("voices", {}).get("popular", {})
        for name, voice_id in popular.items():
            voices[f"popular_{name}"] = voice_id
        
        return voices


# Funciones de conveniencia para uso simple
def generar_audio_simple(
    texto: str,
    voz: str = "default",
    calidad: str = "high"
) -> Dict[str, Any]:
    """
    Función de conveniencia para generar audio simple
    
    Args:
        texto: Texto a convertir en audio
        voz: Identificador de voz
        calidad: Calidad del audio (high/medium/low)
        
    Returns:
        Diccionario con resultado
    """
    try:
        generator = AudioGenerator()
        
        # Configurar según calidad
        if calidad == "high":
            config = AudioConfig(
                text=texto,
                voice_id=voz,
                stability=0.5,
                similarity_boost=0.8,
                output_format="mp3_44100_128"
            )
        elif calidad == "medium":
            config = AudioConfig(
                text=texto,
                voice_id=voz,
                stability=0.6,
                similarity_boost=0.7,
                output_format="mp3_22050_64"
            )
        else:  # low
            config = AudioConfig(
                text=texto,
                voice_id=voz,
                stability=0.7,
                similarity_boost=0.6,
                output_format="mp3_16000_32"
            )
        
        result = generator.generate_audio(config)
        
        return {
            "exito": result.success,
            "url_audio": result.audio_url,
            "ruta_local": result.local_path,
            "tiempo_procesamiento": result.processing_time,
            "tamaño_bytes": result.file_size_bytes,
            "error": result.error_message
        }
        
    except Exception as e:
        return {
            "exito": False,
            "url_audio": None,
            "ruta_local": None,
            "tiempo_procesamiento": 0.0,
            "tamaño_bytes": None,
            "error": str(e)
        }


def generar_audios_lote(
    lista_textos: List[Dict[str, str]]
) -> List[Dict[str, Any]]:
    """
    Genera múltiples audios en lote
    
    Args:
        lista_textos: Lista con diccionarios {"texto": str, "voz": str (opcional)}
        
    Returns:
        Lista de resultados
    """
    try:
        generator = AudioGenerator()
        
        # Convertir a configuraciones
        configs = []
        for item in lista_textos:
            config = AudioConfig(
                text=item["texto"],
                voice_id=item.get("voz", "default")
            )
            configs.append(config)
        
        results = generator.generate_audio_batch(configs)
        
        # Convertir a formato simple
        return [
            {
                "exito": result.success,
                "url_audio": result.audio_url,
                "ruta_local": result.local_path,
                "tiempo_procesamiento": result.processing_time,
                "tamaño_bytes": result.file_size_bytes,
                "error": result.error_message
            }
            for result in results
        ]
        
    except Exception as e:
        return [{
            "exito": False,
            "url_audio": None,
            "ruta_local": None,
            "tiempo_procesamiento": 0.0,
            "tamaño_bytes": None,
            "error": str(e)
        } for _ in lista_textos]


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Generador de Audio Educativo",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--texto", help="Texto a convertir en audio")
    parser.add_argument("--voz", default="default", help="ID o nombre de voz")
    parser.add_argument("--calidad", choices=["high", "medium", "low"], 
                       default="high", help="Calidad del audio")
    parser.add_argument("--listar-voces", action="store_true", 
                       help="Listar voces disponibles")
    
    args = parser.parse_args()
    
    if args.listar_voces:
        generator = AudioGenerator()
        voces = generator.list_available_voices()
        print("🎤 Voces disponibles:")
        for nombre, voice_id in voces.items():
            print(f"  - {nombre}: {voice_id}")
    
    elif args.texto:
        print(f"🎵 Generando audio...")
        print(f"📝 Texto: {args.texto[:50]}...")
        print(f"🎤 Voz: {args.voz}")
        print(f"⚙️  Calidad: {args.calidad}")
        
        resultado = generar_audio_simple(
            texto=args.texto,
            voz=args.voz,
            calidad=args.calidad
        )
        
        if resultado["exito"]:
            print("✅ Audio generado exitosamente!")
            print(f"📁 Ruta local: {resultado['ruta_local']}")
            if resultado["url_audio"]:
                print(f"🌐 URL: {resultado['url_audio']}")
            print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
            print(f"📊 Tamaño: {resultado['tamaño_bytes']} bytes")
        else:
            print(f"❌ Error: {resultado['error']}")
    
    else:
        parser.print_help()
