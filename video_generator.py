"""
Generador de Videos Educativos con AI Avatar
============================================

Este módulo proporciona una interfaz robusta para generar videos educativos
usando fal.ai y ElevenLabs, con manejo de errores, configuración flexible
y procesamiento en paralelo.
"""

import os
import time
import logging
import asyncio
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import yaml
import fal_client
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from google.cloud import storage
import datetime


@dataclass
class VideoConfig:
    """Configuración para la generación de video"""
    image_url: str
    script_text: str
    voice_id: str = "default"
    quality: str = "high"
    output_path: Optional[str] = None
    cache_enabled: bool = True


@dataclass
class ProcessingResult:
    """Resultado del procesamiento de un video"""
    success: bool
    video_url: Optional[str] = None
    audio_url: Optional[str] = None
    error_message: Optional[str] = None
    processing_time: float = 0.0
    quality_score: Optional[float] = None


class VideoGenerator:
    """
    Generador principal de videos educativos con AI Avatar
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Inicializa el generador de videos
        
        Args:
            config_path: Ruta al archivo de configuración
        """
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        self.cache_dir = Path("cache")
        self.cache_dir.mkdir(exist_ok=True)
        
        # Verificar que la API key esté configurada
        if not os.getenv("FAL_KEY"):
            raise ValueError("FAL_KEY no está configurada. Ejecuta: export FAL_KEY='tu_clave'")
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Carga la configuración desde archivo YAML"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            self.logger.warning(f"Archivo de configuración {config_path} no encontrado, usando configuración por defecto")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Configuración por defecto"""
        return {
            "fal_ai": {
                "avatar_model": "fal-ai/ai-avatar",
                "tts_model": "fal-ai/elevenlabs/tts/eleven_v3"
            },
            "quality_settings": {
                "high": {"resolution": "1080p", "fps": 30},
                "medium": {"resolution": "720p", "fps": 24},
                "low": {"resolution": "480p", "fps": 24}
            },
            "retry_settings": {
                "max_retries": 3,
                "retry_delay": 5
            },
            "cache_settings": {
                "enabled": True,
                "ttl_hours": 24
            }
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Configura el sistema de logging"""
        logger = logging.getLogger("VideoGenerator")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _validate_inputs(self, config: VideoConfig) -> Tuple[bool, Optional[str]]:
        """
        Valida las entradas del video
        
        Args:
            config: Configuración del video
            
        Returns:
            Tuple con (es_válido, mensaje_error)
        """
        if not config.image_url or not config.image_url.startswith(('http://', 'https://')):
            return False, "URL de imagen inválida"
        
        if not config.script_text or len(config.script_text.strip()) < 10:
            return False, "Script de texto muy corto (mínimo 10 caracteres)"
        
        if config.quality not in self.config["quality_settings"]:
            return False, f"Calidad inválida. Opciones: {list(self.config['quality_settings'].keys())}"
        
        return True, None
    
    def _get_cache_key(self, config: VideoConfig) -> str:
        """Genera una clave única para el caché basada en la configuración"""
        import hashlib
        content = f"{config.image_url}_{config.script_text}_{config.voice_id}_{config.quality}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _is_cached(self, cache_key: str) -> Optional[Dict[str, str]]:
        """Verifica si el resultado está en caché"""
        if not self.config["cache_settings"]["enabled"]:
            return None
        
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            import json
            try:
                with open(cache_file, 'r') as f:
                    cached_data = json.load(f)
                    # Verificar TTL
                    if time.time() - cached_data.get('timestamp', 0) < self.config["cache_settings"]["ttl_hours"] * 3600:
                        return cached_data
            except Exception as e:
                self.logger.warning(f"Error leyendo caché: {e}")
        
        return None
    
    def _save_to_cache(self, cache_key: str, result: Dict[str, str]):
        """Guarda el resultado en caché"""
        if not self.config["cache_settings"]["enabled"]:
            return
        
        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            import json
            cached_data = {
                **result,
                'timestamp': time.time()
            }
            with open(cache_file, 'w') as f:
                json.dump(cached_data, f)
        except Exception as e:
            self.logger.warning(f"Error guardando en caché: {e}")
    
    def _generate_audio(self, script_text: str, voice_id: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Genera audio usando ElevenLabs TTS
        
        Args:
            script_text: Texto a convertir en audio
            voice_id: ID de la voz a usar (puede ser nombre o ID de ElevenLabs)
            
        Returns:
            Tuple con (éxito, URL_audio, mensaje_error)
        """
        try:
            self.logger.info("Generando audio con ElevenLabs...")
            
            def on_queue_update(update):
                if isinstance(update, fal_client.InProgress):
                    for log in update.logs:
                        self.logger.info(f"TTS: {log['message']}")
            
            # Convertir nombre de voz a ID de ElevenLabs si es necesario
            if voice_id == "default":
                # Usar voz por defecto (no enviar parámetro voice)
                arguments = {"text": script_text}
                self.logger.info("Usando voz por defecto de ElevenLabs")
            else:
                # Intentar obtener ID de voz
                voz_id = obtener_voz_id(voice_id)
                if voz_id:
                    arguments = {"text": script_text, "voice": voz_id}
                    self.logger.info(f"Usando voz: {voice_id} (ID: {voz_id})")
                else:
                    # Si no se encuentra, usar como ID directo
                    arguments = {"text": script_text, "voice": voice_id}
                    self.logger.info(f"Usando ID de voz directo: {voice_id}")
            
            result = fal_client.subscribe(
                self.config["fal_ai"]["tts_model"],
                arguments=arguments,
                with_logs=True,
                on_queue_update=on_queue_update
            )
            
            if "audio" in result and "url" in result["audio"]:
                audio_url = result["audio"]["url"]
                self.logger.info(f"Audio generado exitosamente: {audio_url}")
                return True, audio_url, None
            else:
                error_msg = f"Respuesta inesperada de TTS: {result}"
                self.logger.error(error_msg)
                return False, None, error_msg
                
        except Exception as e:
            error_msg = f"Error generando audio: {str(e)}"
            self.logger.error(error_msg)
            return False, None, error_msg
    
    def _generate_avatar_video(self, image_url: str, audio_url: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Genera video con AI Avatar
        
        Args:
            image_url: URL de la imagen del avatar
            audio_url: URL del audio generado
            
        Returns:
            Tuple con (éxito, URL_video, mensaje_error)
        """
        try:
            self.logger.info("Generando video con AI Avatar...")
            
            def on_queue_update(update):
                if isinstance(update, fal_client.InProgress):
                    for log in update.logs:
                        self.logger.info(f"Avatar: {log['message']}")
            
            result = fal_client.subscribe(
                self.config["fal_ai"]["avatar_model"],
                arguments={
                    "image_url": image_url,
                    "audio_url": audio_url,
                    "prompt": "A person speaking naturally"  # Prompt requerido para el avatar
                },
                with_logs=True,
                on_queue_update=on_queue_update
            )
            
            if "video" in result and "url" in result["video"]:
                video_url = result["video"]["url"]
                self.logger.info(f"Video generado exitosamente: {video_url}")
                return True, video_url, None
            else:
                error_msg = f"Respuesta inesperada de AI Avatar: {result}"
                self.logger.error(error_msg)
                return False, None, error_msg
                
        except Exception as e:
            error_msg = f"Error generando video: {str(e)}"
            self.logger.error(error_msg)
            return False, None, error_msg
    
    def _validate_quality(self, video_url: str) -> float:
        """
        Valida la calidad del video generado
        
        Args:
            video_url: URL del video generado
            
        Returns:
            Puntuación de calidad (0-1)
        """
        try:
            # Aquí podrías implementar validaciones más sofisticadas
            # Por ahora, retornamos un valor por defecto
            return 0.8
        except Exception as e:
            self.logger.warning(f"Error validando calidad: {e}")
            return 0.5
    
    def generate_video(self, config: VideoConfig) -> ProcessingResult:
        """
        Genera un video educativo completo
        
        Args:
            config: Configuración del video a generar
            
        Returns:
            Resultado del procesamiento
        """
        start_time = time.time()
        
        # Validar entradas
        is_valid, error_msg = self._validate_inputs(config)
        if not is_valid:
            return ProcessingResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
        
        # Verificar caché
        cache_key = self._get_cache_key(config)
        cached_result = self._is_cached(cache_key)
        if cached_result:
            self.logger.info("Usando resultado del caché")
            return ProcessingResult(
                success=True,
                video_url=cached_result.get('video_url'),
                audio_url=cached_result.get('audio_url'),
                processing_time=time.time() - start_time,
                quality_score=cached_result.get('quality_score', 0.8)
            )
        
        # Generar audio
        audio_success, audio_url, audio_error = self._generate_audio(
            config.script_text, 
            config.voice_id
        )
        
        if not audio_success:
            return ProcessingResult(
                success=False,
                error_message=audio_error,
                processing_time=time.time() - start_time
            )
        
        # Generar video
        video_success, video_url, video_error = self._generate_avatar_video(
            config.image_url,
            audio_url
        )
        
        if not video_success:
            return ProcessingResult(
                success=False,
                error_message=video_error,
                processing_time=time.time() - start_time
            )
        
        # Validar calidad
        quality_score = self._validate_quality(video_url)
        
        # Guardar en caché
        result_data = {
            'video_url': video_url,
            'audio_url': audio_url,
            'quality_score': quality_score
        }
        self._save_to_cache(cache_key, result_data)
        
        processing_time = time.time() - start_time
        self.logger.info(f"Video generado exitosamente en {processing_time:.2f} segundos")
        
        return ProcessingResult(
            success=True,
            video_url=video_url,
            audio_url=audio_url,
            processing_time=processing_time,
            quality_score=quality_score
        )
    
    def generate_videos_batch(self, configs: List[VideoConfig], max_workers: int = 3) -> List[ProcessingResult]:
        """
        Genera múltiples videos en paralelo
        
        Args:
            configs: Lista de configuraciones de video
            max_workers: Número máximo de workers paralelos
            
        Returns:
            Lista de resultados del procesamiento
        """
        self.logger.info(f"Generando {len(configs)} videos en paralelo (max {max_workers} workers)")
        
       
        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Enviar todas las tareas
            future_to_config = {
                executor.submit(self.generate_video, config): config 
                for config in configs
            }
            
            # Procesar resultados conforme se completan
            for future in as_completed(future_to_config):
                config = future_to_config[future]
                try:
                    result = future.result()
                    results.append(result)
                    self.logger.info(f"Completado: {config.script_text[:50]}... - {'✓' if result.success else '✗'}")
                except Exception as e:
                    self.logger.error(f"Error procesando {config.script_text[:50]}...: {e}")
                    results.append(ProcessingResult(
                        success=False,
                        error_message=str(e)
                    ))
        
        return results

    def _generate_audio_elevenlabs_direct(self, script_text: str, voice_id: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Genera audio usando ElevenLabs directamente (no fal.ai)
        
        Args:
            script_text: Texto a convertir en audio
            voice_id: ID de la voz a usar
            
        Returns:
            Tuple con (éxito, URL_audio, mensaje_error)
        """
        try:
            self.logger.info("Generando audio con ElevenLabs directo...")
            
            # Obtener configuración de ElevenLabs
            elevenlabs_config = self.config.get("elevenlabs", {})
            api_key = os.getenv("ELEVENLABS_API_KEY")
            
            if not api_key:
                error_msg = "ELEVENLABS_API_KEY no está configurada"
                self.logger.error(error_msg)
                return False, None, error_msg
            
            # Usar voz por defecto si no se especifica
            if not voice_id or voice_id == "default":
                voice_id = elevenlabs_config.get("default_voice", "EXAVITQu4vr4xnSDxMaL")
            
            # Preparar request
            url = f"{elevenlabs_config.get('base_url', 'https://api.elevenlabs.io/v1')}/text-to-speech/{voice_id}"
            headers = {
                "xi-api-key": api_key,
                "Accept": "audio/mpeg",
                "Content-Type": "application/json"
            }
            
            data = {"text": script_text}
            
            # Realizar request
            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()
            
            # Obtener bytes del audio
            audio_bytes = response.content
            
            # Subir a Google Cloud Storage si está configurado
            gcs_config = self.config.get("gcs", {})
            if gcs_config.get("bucket_name"):
                audio_url = self._upload_audio_to_gcs(audio_bytes, script_text)
                if audio_url:
                    self.logger.info(f"Audio subido a GCS: {audio_url}")
                    return True, audio_url, None
                else:
                    self.logger.warning("No se pudo subir a GCS, usando audio local")
            
            # Si no hay GCS, guardar localmente
            audio_filename = f"audio_{int(time.time())}.mp3"
            audio_path = os.path.join(self.cache_dir, audio_filename)
            
            with open(audio_path, 'wb') as f:
                f.write(audio_bytes)
            
            self.logger.info(f"Audio generado exitosamente: {audio_path}")
            return True, audio_path, None
            
        except Exception as e:
            error_msg = f"Error generando audio con ElevenLabs directo: {str(e)}"
            self.logger.error(error_msg)
            return False, None, error_msg

    def _upload_audio_to_gcs(self, audio_bytes: bytes, script_text: str) -> Optional[str]:
        """
        Sube audio a Google Cloud Storage
        
        Args:
            audio_bytes: Bytes del audio
            script_text: Texto del script (para nombre de archivo)
            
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
            
            # Generar nombre de archivo
            filename = f"audio_{int(time.time())}.mp3"
            blob_name = f"{audio_prefix}{filename}"
            
            # Subir archivo
            blob = bucket.blob(blob_name)
            blob.upload_from_string(audio_bytes, content_type="audio/mpeg")
            
            # Retornar URL pública
            return f"https://storage.googleapis.com/{bucket_name}/{blob_name}"
            
        except Exception as e:
            self.logger.error(f"Error subiendo a GCS: {str(e)}")
            return None

    def generate_download_signed_url_v4(self, blob_name: str, expiration_hours: int = 1) -> Optional[str]:
        """
        Genera una URL firmada v4 para descargar un archivo de Google Cloud Storage
        
        Args:
            blob_name: Nombre del archivo en el bucket (ej: "audios/audio_123.mp3")
            expiration_hours: Horas de validez de la URL (default: 1 hora)
            
        Returns:
            URL firmada o None si falla
        """
        try:
            gcs_config = self.config.get("gcs", {})
            bucket_name = gcs_config.get("bucket_name")
            
            if not bucket_name:
                self.logger.error("Bucket name no configurado en GCS")
                return None
            
            # Crear cliente de GCS
            client = storage.Client.from_service_account_json(gcs_config.get("credentials_file"))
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
            
            self.logger.info(f"URL firmada generada para {blob_name} (válida por {expiration_hours}h)")
            return url
            
        except Exception as e:
            self.logger.error(f"Error generando URL firmada: {str(e)}")
            return None

    def generate_upload_signed_url_v4(self, blob_name: str, expiration_hours: int = 1) -> Optional[str]:
        """
        Genera una URL firmada v4 para subir un archivo a Google Cloud Storage
        
        Args:
            blob_name: Nombre del archivo en el bucket (ej: "audios/audio_123.mp3")
            expiration_hours: Horas de validez de la URL (default: 1 hora)
            
        Returns:
            URL firmada o None si falla
        """
        try:
            gcs_config = self.config.get("gcs", {})
            bucket_name = gcs_config.get("bucket_name")
            
            if not bucket_name:
                self.logger.error("Bucket name no configurado en GCS")
                return None
            
            # Crear cliente de GCS
            client = storage.Client.from_service_account_json(gcs_config.get("credentials_file"))
            bucket = client.bucket(bucket_name)
            blob = bucket.blob(blob_name)
            
            # Generar URL firmada para upload
            url = blob.generate_signed_url(
                version="v4",
                expiration=datetime.timedelta(hours=expiration_hours),
                method="PUT"
            )
            
            self.logger.info(f"URL firmada de upload generada para {blob_name} (válida por {expiration_hours}h)")
            return url
            
        except Exception as e:
            self.logger.error(f"Error generando URL firmada de upload: {str(e)}")
            return None

    def generate_video_with_elevenlabs_direct(self, config: VideoConfig) -> ProcessingResult:
        """
        Genera video usando ElevenLabs directo en lugar de fal.ai
        
        Args:
            config: Configuración del video
            
        Returns:
            Resultado del procesamiento
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"Iniciando generación de video con ElevenLabs directo: {config.script_text[:50]}...")
            
            # Generar audio con ElevenLabs directo
            audio_success, audio_url, audio_error = self._generate_audio_elevenlabs_direct(
                config.script_text, config.voice_id
            )
            
            if not audio_success:
                return ProcessingResult(
                    success=False,
                    error=f"Error generando audio: {audio_error}",
                    processing_time=time.time() - start_time
                )
            
            # Generar video con AI Avatar (usando fal.ai)
            video_success, video_url, video_error = self._generate_avatar_video(
                config.image_url, audio_url
            )
            
            if not video_success:
                return ProcessingResult(
                    success=False,
                    error=f"Error generando video: {video_error}",
                    processing_time=time.time() - start_time
                )
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                video_url=video_url,
                audio_url=audio_url,
                processing_time=processing_time
            )
            
        except Exception as e:
            error_msg = f"Error en generación con ElevenLabs directo: {str(e)}"
            self.logger.error(error_msg)
            return ProcessingResult(
                success=False,
                error=error_msg,
                processing_time=time.time() - start_time
            )


# Función de conveniencia para uso rápido
def generate_educational_video(
    image_url: str,
    script_text: str,
    voice_id: str = "default",
    quality: str = "high",
    config_path: str = "config.yaml"
) -> ProcessingResult:
    """
    Función de conveniencia para generar un video educativo
    
    Args:
        image_url: URL de la imagen del avatar
        script_text: Texto del script educativo
        voice_id: ID de la voz (opcional)
        quality: Calidad del video (high/medium/low)
        config_path: Ruta al archivo de configuración
        
    Returns:
        Resultado del procesamiento
    """
    generator = VideoGenerator(config_path)
    config = VideoConfig(
        image_url=image_url,
        script_text=script_text,
        voice_id=voice_id,
        quality=quality
    )
    return generator.generate_video(config)
