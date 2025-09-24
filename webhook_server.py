#!/usr/bin/env python3
"""
Webhook Server para Generación de Contenido Educativo
====================================================

Este servidor recibe solicitudes HTTP con contenido educativo y dispara
procesos paralelos para generar:
1. Videos educativos (avatar + PPT + imágenes)
2. Audio resumen
3. Actividades de comprobación

Estructura de solicitud JSON:
{
    "request_id": "unique_id",
    "content": {
        "section1": "texto largo de la sección 1...",
        "section2": "texto largo de la sección 2...", 
        "section3": "texto largo de la sección 3..."
    },
    "config": {
        "voice_id": "profesora_femenina",
        "video_quality": "high",
        "presentation_theme": "simple"
    }
}
"""

import asyncio
import logging
import os
import time
import uuid
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import json

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# Importar nuestros módulos
from curador import ContentCurator, CuradorConfig
from audio_generator import AudioGenerator, AudioConfig
from video_avatar_gen import VideoGenerator, VideoConfig
from generar_guion_simple import GeneradorGuionSimple
from process_slides_main import process_slides_from_json
# from ppt_gen.marp_generator import MarpGenerator  # Temporalmente deshabilitado


# Modelos Pydantic para validación de datos

# Modelo para curación de contenido
class ContentCurationRequest(BaseModel):
    content_array: List[str] = Field(..., min_items=1, description="Array de strings con contenido a curar")
    model_type: str = Field(default="mini", description="Tipo de modelo: mini o nano")

class ContentCurationResponse(BaseModel):
    success: bool
    curated_content: Optional[str] = None
    processing_time: float
    usage_info: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None

# Modelo para generación de video desde transcripción
class TranscriptionVideoRequest(BaseModel):
    transcription: Union[str, List[str]] = Field(..., description="Transcripción de texto (string único o array de strings) para convertir en guión y video")
    voice_id: Optional[str] = Field(default='pNInz6obpgDQGcFmaJgB', description="ID de voz de ElevenLabs")
    avatar_image_url: Optional[str] = Field(default=None, description="URL de imagen del avatar personalizado hosteada en fal.ai")
    mobile_mode: bool = Field(default=True, description="Usar formato móvil 9:16")
    exclude_avatar_types: bool = Field(default=True, description="Excluir tipos 'intro' y 'cierre' para procesamiento con avatar")
    request_id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), description="ID único de solicitud")

class TranscriptionVideoResponse(BaseModel):
    success: bool
    request_id: str
    guion: Optional[List[Dict[str, Any]]] = None
    video_results: Optional[Dict[str, Any]] = None
    processing_time: float
    error_message: Optional[str] = None

# Modelos para procesamiento completo (legacy)
class ContentSections(BaseModel):
    section1: str = Field(..., min_length=10, description="Contenido de la sección 1")
    section2: str = Field(..., min_length=10, description="Contenido de la sección 2") 
    section3: str = Field(..., min_length=10, description="Contenido de la sección 3")


class ProcessingConfig(BaseModel):
    # Configuración de Avatar
    avatar_image_url: Optional[str] = Field(
        default=None, 
        description="URL de imagen del avatar personalizado. Si no se proporciona, usa el avatar por defecto"
    )
    
    # Configuración de Voz
    voice_id: Optional[str] = Field(
        default=None, 
        description="ID directo de voz de ElevenLabs (ej: 'EXAVITQu4vr4xnSDxMaL'). Si no se proporciona, usa voz por defecto"
    )
    
    # Configuraciones de calidad y presentación
    video_quality: str = Field(default="high", description="Calidad de video: high, medium, low")
    presentation_theme: str = Field(default="simple", description="Tema de presentación")
    
    # Configuraciones adicionales
    use_custom_avatar: bool = Field(default=True, description="Si usar avatar personalizado o el por defecto")
    use_custom_voice: bool = Field(default=True, description="Si usar voz personalizada o la por defecto")


class WebhookRequest(BaseModel):
    request_id: Optional[str] = Field(default_factory=lambda: str(uuid.uuid4()), description="ID único de solicitud")
    content: ContentSections
    config: ProcessingConfig = Field(default_factory=ProcessingConfig)


class ProcessingStatus(BaseModel):
    request_id: str
    status: str  # "processing", "completed", "failed"
    progress: Dict[str, Any]
    results: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    created_at: float
    updated_at: float


@dataclass
class VideoGenerationResult:
    """Resultado del proceso de generación de videos"""
    success: bool
    videos: List[Dict[str, Any]] = None
    presentation_files: List[str] = None
    processing_time: float = 0.0
    error_message: Optional[str] = None


@dataclass
class AudioSummaryResult:
    """Resultado del proceso de generación de audio resumen"""
    success: bool
    audio_url: Optional[str] = None
    local_path: Optional[str] = None
    processing_time: float = 0.0
    error_message: Optional[str] = None


@dataclass
class ActivitiesResult:
    """Resultado del proceso de generación de actividades"""
    success: bool
    activities: List[Dict[str, Any]] = None
    processing_time: float = 0.0
    error_message: Optional[str] = None


# Configuración del servidor
app = FastAPI(
    title="Webhook Generador de Contenido Educativo",
    description="API para procesar contenido educativo y generar videos, audio y actividades",
    version="1.0.0"
)

# ============================================================================
# ENDPOINTS DE CURACIÓN DE CONTENIDO
# ============================================================================

@app.post("/curate", response_model=ContentCurationResponse)
async def curate_content(request: ContentCurationRequest):
    """
    Endpoint para curar contenido educativo
    
    Recibe un array de strings y devuelve contenido curado en un solo string
    usando el módulo curador.py
    """
    logger.info(f"Recibida solicitud de curación con {len(request.content_array)} elementos")
    
    try:
        # Combinar el array de strings en un solo texto
        combined_text = "\n\n".join(request.content_array)
        
        # Crear instancia del curador
        curator = ContentCurator()
        
        # Procesar contenido
        result = curator.process_one_step(combined_text, request.model_type)
        
        if result.success:
            logger.info(f"Curación exitosa en {result.processing_time:.2f}s")
            logger.info(f"Contenido curado - longitud: {len(result.content) if result.content else 0}")
            if not result.content:
                logger.warning("⚠️  Contenido curado está vacío!")
            return ContentCurationResponse(
                success=True,
                curated_content=result.content,
                processing_time=result.processing_time,
                usage_info=result.usage_info
            )
        else:
            logger.error(f"Error en curación: {result.error_message}")
            return ContentCurationResponse(
                success=False,
                processing_time=result.processing_time,
                error_message=result.error_message
            )
            
    except Exception as e:
        logger.error(f"Error inesperado en curación: {str(e)}")
        return ContentCurationResponse(
            success=False,
            processing_time=0.0,
            error_message=f"Error inesperado: {str(e)}"
        )


@app.post("/webhook/transcription-to-video", response_model=TranscriptionVideoResponse)
async def process_transcription_to_video(request: TranscriptionVideoRequest, background_tasks: BackgroundTasks):
    """
    Nuevo endpoint principal: Transcripción → Guión → Video
    
    Este endpoint:
    1. Recibe una transcripción de texto
    2. Genera un guión estructurado usando generar_guion_simple
    3. Procesa el guión para crear videos usando process_slides_main
    4. Devuelve tanto el guión como los URLs de videos
    """
    try:
        logger.info(f"🎬 Recibida solicitud de transcripción a video: {request.request_id}")
        
        # Procesar transcripción (string único o array)
        if isinstance(request.transcription, list):
            # Es un array, unir todos los elementos
            combined_transcription = "\n\n".join(request.transcription)
            logger.info(f"📝 Array de transcripción: {len(request.transcription)} elementos → {len(combined_transcription)} caracteres")
        else:
            # Es un string único
            combined_transcription = request.transcription
            logger.info(f"📝 Transcripción única: {len(combined_transcription)} caracteres")
        
        # Validar transcripción combinada
        if not combined_transcription.strip():
            raise HTTPException(status_code=400, detail="La transcripción no puede estar vacía")
        
        if len(combined_transcription.strip()) < 50:
            raise HTTPException(status_code=400, detail="La transcripción debe tener al menos 50 caracteres")
        
        # Crear estado inicial
        processing_status[request.request_id] = ProcessingStatus(
            request_id=request.request_id,
            status="processing",
            progress={"transcription_to_video": "starting"},
            created_at=time.time(),
            updated_at=time.time()
        )
        
        # Procesar en background
        async def process_task():
            result = await processor.process_transcription_to_video(
                transcription=combined_transcription,
                voice_id=request.voice_id,
                avatar_image_url=request.avatar_image_url,
                mobile_mode=request.mobile_mode,
                exclude_avatar_types=request.exclude_avatar_types
            )
            
            # Guardar resultado para consulta posterior
            processing_status[request.request_id] = ProcessingStatus(
                request_id=request.request_id,
                status="completed" if result.get('success') else "failed",
                progress={"transcription_to_video": "completed"},
                results=result,
                error_message=result.get('error_message'),
                created_at=time.time(),
                updated_at=time.time()
            )
            
            return result
        
        # Iniciar procesamiento
        background_tasks.add_task(process_task)
        
        return JSONResponse(
            status_code=202,
            content={
                "message": "Procesamiento de transcripción iniciado",
                "request_id": request.request_id,
                "status": "processing",
                "status_url": f"/webhook/status/{request.request_id}"
            }
        )
        
    except Exception as e:
        logger.error(f"Error en endpoint transcripción a video: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Almacén en memoria para el estado de las solicitudes (en producción usar Redis/DB)
processing_status: Dict[str, ProcessingStatus] = {}

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContentProcessor:
    """Procesador principal de contenido educativo"""
    
    def __init__(self):
        self.curator = ContentCurator()
        self.audio_generator = AudioGenerator()
        self.video_generator = VideoGenerator()
        self.guion_generator = GeneradorGuionSimple()  # Nuevo generador de guiones
        # self.ppt_generator = MarpGenerator()  # Temporalmente deshabilitado
        self.output_dir = Path("webhook_output")
        self.output_dir.mkdir(exist_ok=True)
        
        # Configuraciones por defecto
        self.default_config = {
            "avatar_image_url": "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
            "voice_id": "EXAVITQu4vr4xnSDxMaL",  # Sarah - voz femenina profesional
            "voice_name": "default"  # Nombre amigable para logs
        }
    
    def _resolve_config(self, config: ProcessingConfig) -> Dict[str, str]:
        """
        Resuelve la configuración aplicando fallbacks por defecto
        
        Args:
            config: Configuración de la solicitud
            
        Returns:
            Diccionario con configuración resuelta
        """
        resolved = {
            "video_quality": config.video_quality,
            "presentation_theme": config.presentation_theme
        }
        
        # Resolver URL del avatar
        if config.use_custom_avatar and config.avatar_image_url:
            resolved["avatar_image_url"] = config.avatar_image_url
            logger.info(f"Usando avatar personalizado: {config.avatar_image_url}")
        else:
            resolved["avatar_image_url"] = self.default_config["avatar_image_url"]
            logger.info("Usando avatar por defecto")
        
        # Resolver ID de voz
        if config.use_custom_voice and config.voice_id:
            resolved["voice_id"] = config.voice_id
            logger.info(f"Usando voz personalizada: {config.voice_id}")
        else:
            resolved["voice_id"] = self.default_config["voice_id"]
            logger.info(f"Usando voz por defecto: {self.default_config['voice_name']}")
        
        return resolved
    
    async def process_video_generation(
        self, 
        request_id: str, 
        content_sections: ContentSections, 
        config: ProcessingConfig
    ) -> VideoGenerationResult:
        """
        Proceso de generación de videos:
        1. Video avatar con section1 (introducción)
        2. Videos con PPT para section2 (contenido principal)
        3. Video avatar con section3 (conclusión)
        """
        start_time = time.time()
        logger.info(f"Iniciando generación de videos para request {request_id}")
        
        try:
            # Resolver configuración con fallbacks
            resolved_config = self._resolve_config(config)
            
            videos_generados = []
            presentation_files = []
            
            # 1. Video avatar de introducción (section1)
            logger.info(f"Generando video avatar de introducción...")
            intro_config = VideoConfig(
                image_url=resolved_config["avatar_image_url"],
                script_text=content_sections.section1,
                voice_id=resolved_config["voice_id"],
                quality=resolved_config["video_quality"]
            )
            
            intro_result = self.video_generator.generate_video(intro_config)
            if intro_result.success:
                videos_generados.append({
                    "type": "avatar_intro",
                    "video_url": intro_result.video_url,
                    "audio_url": intro_result.audio_url,
                    "section": "section1"
                })
            else:
                logger.error(f"Error en video de introducción: {intro_result.error_message}")
            
            # 2. Generar presentación PPT para section2 - TEMPORALMENTE DESHABILITADO
            # logger.info(f"Generando presentación para contenido principal...")
            # ppt_result = self.ppt_generator.generate_presentation(
            #     content=content_sections.section2,
            #     theme=resolved_config["presentation_theme"],
            #     aspect_ratio="16:9",
            #     output_dir=str(self.output_dir / request_id / "presentation")
            # )
            logger.info("Generación de presentación PPT temporalmente deshabilitada")
            
            # if ppt_result.get("success"):
            #     presentation_files = ppt_result.get("files", [])
            #     logger.info(f"Presentación generada: {len(presentation_files)} archivos")
            #     
            #     # TODO: Generar videos con imágenes de la presentación + audio
            # Por ahora, generamos un video avatar para section2 como placeholder
            content_config = VideoConfig(
                image_url=resolved_config["avatar_image_url"],
                script_text=content_sections.section2[:500] + "...",  # Limitar texto
                voice_id=resolved_config["voice_id"],
                quality=resolved_config["video_quality"]
            )
            
            content_result = self.video_generator.generate_video(content_config)
            if content_result.success:
                videos_generados.append({
                    "type": "content_with_ppt",
                    "video_url": content_result.video_url,
                    "audio_url": content_result.audio_url,
                    "presentation_files": [],  # Sin archivos de presentación por ahora
                    "section": "section2"
                })
            
            # 3. Video avatar de conclusión (section3)
            logger.info(f"Generando video avatar de conclusión...")
            outro_config = VideoConfig(
                image_url=resolved_config["avatar_image_url"],
                script_text=content_sections.section3,
                voice_id=resolved_config["voice_id"],
                quality=resolved_config["video_quality"]
            )
            
            outro_result = self.video_generator.generate_video(outro_config)
            if outro_result.success:
                videos_generados.append({
                    "type": "avatar_outro",
                    "video_url": outro_result.video_url,
                    "audio_url": outro_result.audio_url,
                    "section": "section3"
                })
            else:
                logger.error(f"Error en video de conclusión: {outro_result.error_message}")
            
            processing_time = time.time() - start_time
            logger.info(f"Generación de videos completada en {processing_time:.2f}s")
            
            return VideoGenerationResult(
                success=True,
                videos=videos_generados,
                presentation_files=presentation_files,
                processing_time=processing_time
            )
            
        except Exception as e:
            error_msg = f"Error en generación de videos: {str(e)}"
            logger.error(error_msg)
            return VideoGenerationResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
    
    async def process_audio_summary(
        self, 
        request_id: str, 
        content_sections: ContentSections, 
        config: ProcessingConfig
    ) -> AudioSummaryResult:
        """
        Proceso de generación de audio resumen:
        Combina las 3 secciones en un resumen coherente
        """
        start_time = time.time()
        logger.info(f"Iniciando generación de audio resumen para request {request_id}")
        
        try:
            # Resolver configuración con fallbacks
            resolved_config = self._resolve_config(config)
            
            # Combinar contenido para resumen
            combined_content = f"""
            Resumen del contenido educativo:
            
            Introducción: {content_sections.section1[:200]}...
            
            Desarrollo: {content_sections.section2[:300]}...
            
            Conclusión: {content_sections.section3[:200]}...
            """
            
            # Generar audio resumen
            audio_config = AudioConfig(
                text=combined_content.strip(),
                voice_id=resolved_config["voice_id"],
                model="eleven_multilingual_v2",
                stability=0.5,
                similarity_boost=0.8
            )
            
            audio_result = self.audio_generator.generate_audio(audio_config)
            
            processing_time = time.time() - start_time
            
            if audio_result.success:
                logger.info(f"Audio resumen generado en {processing_time:.2f}s")
                return AudioSummaryResult(
                    success=True,
                    audio_url=audio_result.audio_url,
                    local_path=audio_result.local_path,
                    processing_time=processing_time
                )
            else:
                return AudioSummaryResult(
                    success=False,
                    error_message=audio_result.error_message,
                    processing_time=processing_time
                )
                
        except Exception as e:
            error_msg = f"Error en generación de audio resumen: {str(e)}"
            logger.error(error_msg)
            return AudioSummaryResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
    
    async def process_activities_generation(
        self, 
        request_id: str, 
        content_sections: ContentSections, 
        config: ProcessingConfig
    ) -> ActivitiesResult:
        """
        Proceso de generación de actividades de comprobación:
        Genera preguntas, ejercicios y evaluaciones basadas en el contenido
        """
        start_time = time.time()
        logger.info(f"Iniciando generación de actividades para request {request_id}")
        
        try:
            # TODO: Implementar generador de actividades usando GPT-5
            # Por ahora, generar actividades básicas como placeholder
            
            activities = [
                {
                    "type": "multiple_choice",
                    "question": "¿Cuál es el tema principal de la sección 1?",
                    "options": ["Opción A", "Opción B", "Opción C", "Opción D"],
                    "correct_answer": 0,
                    "explanation": "Basado en el contenido de la introducción..."
                },
                {
                    "type": "true_false",
                    "question": "El contenido presentado es aplicable en contextos reales.",
                    "correct_answer": True,
                    "explanation": "Según el desarrollo del tema..."
                },
                {
                    "type": "open_question",
                    "question": "Explica con tus propias palabras el concepto principal presentado.",
                    "sample_answer": "Una respuesta modelo basada en la conclusión..."
                }
            ]
            
            processing_time = time.time() - start_time
            logger.info(f"Actividades generadas en {processing_time:.2f}s")
            
            return ActivitiesResult(
                success=True,
                activities=activities,
                processing_time=processing_time
            )
            
        except Exception as e:
            error_msg = f"Error en generación de actividades: {str(e)}"
            logger.error(error_msg)
            return ActivitiesResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
    
    async def process_request(self, request: WebhookRequest) -> Dict[str, Any]:
        """
        Procesa una solicitud completa ejecutando los 3 procesos en paralelo
        """
        request_id = request.request_id
        logger.info(f"Procesando solicitud {request_id}")
        
        # Inicializar estado
        status = ProcessingStatus(
            request_id=request_id,
            status="processing",
            progress={
                "video_generation": "starting",
                "audio_summary": "starting", 
                "activities_generation": "starting"
            },
            created_at=time.time(),
            updated_at=time.time()
        )
        processing_status[request_id] = status
        
        try:
            # Ejecutar los 3 procesos en paralelo
            video_task = self.process_video_generation(request_id, request.content, request.config)
            audio_task = self.process_audio_summary(request_id, request.content, request.config)
            activities_task = self.process_activities_generation(request_id, request.content, request.config)
            
            # Actualizar progreso
            status.progress.update({
                "video_generation": "processing",
                "audio_summary": "processing",
                "activities_generation": "processing"
            })
            status.updated_at = time.time()
            
            # Esperar a que todos los procesos terminen
            video_result, audio_result, activities_result = await asyncio.gather(
                video_task, audio_task, activities_task, return_exceptions=True
            )
            
            # Procesar resultados
            results = {}
            all_successful = True
            
            if isinstance(video_result, VideoGenerationResult):
                results["video_generation"] = asdict(video_result)
                status.progress["video_generation"] = "completed" if video_result.success else "failed"
                all_successful &= video_result.success
            else:
                results["video_generation"] = {"success": False, "error": str(video_result)}
                status.progress["video_generation"] = "failed"
                all_successful = False
            
            if isinstance(audio_result, AudioSummaryResult):
                results["audio_summary"] = asdict(audio_result)
                status.progress["audio_summary"] = "completed" if audio_result.success else "failed"
                all_successful &= audio_result.success
            else:
                results["audio_summary"] = {"success": False, "error": str(audio_result)}
                status.progress["audio_summary"] = "failed"
                all_successful = False
            
            if isinstance(activities_result, ActivitiesResult):
                results["activities_generation"] = asdict(activities_result)
                status.progress["activities_generation"] = "completed" if activities_result.success else "failed"
                all_successful &= activities_result.success
            else:
                results["activities_generation"] = {"success": False, "error": str(activities_result)}
                status.progress["activities_generation"] = "failed"
                all_successful = False
            
            # Actualizar estado final
            status.status = "completed" if all_successful else "failed"
            status.results = results
            status.updated_at = time.time()
            
            logger.info(f"Solicitud {request_id} procesada - Estado: {status.status}")
            
            return {
                "request_id": request_id,
                "status": status.status,
                "results": results
            }
            
        except Exception as e:
            error_msg = f"Error procesando solicitud {request_id}: {str(e)}"
            logger.error(error_msg)
            
            status.status = "failed"
            status.error_message = error_msg
            status.updated_at = time.time()
            
            return {
                "request_id": request_id,
                "status": "failed",
                "error": error_msg
            }
    
    async def process_transcription_to_video(
        self, 
        transcription: str,
        voice_id: str = 'pNInz6obpgDQGcFmaJgB',
        avatar_image_url: Optional[str] = None,
        mobile_mode: bool = True,
        exclude_avatar_types: bool = True
    ) -> Dict[str, Any]:
        """
        Procesa una transcripción completa:
        1. Genera guión usando generar_guion_simple
        2. Procesa slides usando process_slides_main
        
        Args:
            transcription: Texto de transcripción
            voice_id: ID de voz de ElevenLabs
            avatar_image_url: URL de imagen del avatar personalizado
            mobile_mode: Usar formato móvil 9:16
            exclude_avatar_types: Excluir tipos 'intro' y 'cierre'
            
        Returns:
            Dict con guión generado y resultados de video
        """
        start_time = time.time()
        logger.info(f"Iniciando procesamiento de transcripción ({len(transcription)} caracteres)")
        logger.info(f"🎤 Voz: {voice_id}")
        logger.info(f"🖼️ Avatar: {avatar_image_url if avatar_image_url else 'Por defecto'}")
        logger.info(f"📱 Modo móvil: {mobile_mode}")
        logger.info(f"⏭️ Excluir intro/cierre: {exclude_avatar_types}")
        
        try:
            # Paso 1: Generar guión desde transcripción
            logger.info("🎬 Paso 1: Generando guión desde transcripción...")
            
            # Escribir transcripción a archivo temporal
            temp_input_file = "temp_transcription.txt"
            with open(temp_input_file, 'w', encoding='utf-8') as f:
                f.write(transcription)
            
            # Generar guión
            guion = self.guion_generator.generar_guion(temp_input_file)
            
            # Limpiar archivo temporal
            try:
                os.remove(temp_input_file)
            except:
                pass
            
            logger.info(f"✅ Guión generado: {len(guion)} escenas")
            
            # Paso 2: Procesar slides para generar videos
            logger.info("🎥 Paso 2: Procesando slides para generar videos...")
            
            video_results = process_slides_from_json(
                slides_json=guion,
                voice_id=voice_id,
                mobile_mode=mobile_mode,
                exclude_avatar_types=exclude_avatar_types
            )
            
            total_time = time.time() - start_time
            
            logger.info(f"✅ Procesamiento completado en {total_time:.2f}s")
            logger.info(f"📊 Videos generados: {video_results.get('successful_slides', 0)}/{video_results.get('processed_slides', 0)}")
            
            # Enriquecer escenas excluidas con información del avatar
            excluded_scenes = video_results.get('excluded_slides', [])
            for scene in excluded_scenes:
                scene['recommended_avatar_url'] = avatar_image_url
                scene['recommended_voice_id'] = voice_id

            return {
                'success': video_results.get('success', False),
                'guion': guion,
                'video_results': video_results,
                'processing_time': total_time,
                'total_scenes': len(guion),
                'processed_scenes': video_results.get('processed_slides', 0),
                'excluded_scenes': excluded_scenes,
                'avatar_config': {
                    'avatar_image_url': avatar_image_url,
                    'voice_id': voice_id
                }
            }
            
        except Exception as e:
            error_msg = f"Error procesando transcripción: {str(e)}"
            logger.error(error_msg)
            return {
                'success': False,
                'error_message': error_msg,
                'processing_time': time.time() - start_time
            }


# Instancia global del procesador
processor = ContentProcessor()


@app.post("/webhook/process")
async def process_content(request: WebhookRequest, background_tasks: BackgroundTasks):
    """
    Endpoint principal para procesar contenido educativo
    """
    try:
        logger.info(f"Recibida solicitud de procesamiento: {request.request_id}")
        
        # Validar que el contenido no esté vacío
        if not request.content.section1.strip() or not request.content.section2.strip() or not request.content.section3.strip():
            raise HTTPException(status_code=400, detail="Todas las secciones deben tener contenido")
        
        # Iniciar procesamiento en background
        background_tasks.add_task(processor.process_request, request)
        
        return JSONResponse(
            status_code=202,
            content={
                "message": "Solicitud recibida y procesamiento iniciado",
                "request_id": request.request_id,
                "status": "processing",
                "status_url": f"/webhook/status/{request.request_id}"
            }
        )
        
    except Exception as e:
        logger.error(f"Error en endpoint de procesamiento: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/webhook/status/{request_id}")
async def get_processing_status(request_id: str):
    """
    Obtener el estado de procesamiento de una solicitud
    """
    if request_id not in processing_status:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    
    status = processing_status[request_id]
    
    # Manejar diferentes tipos de status (dataclass o dict)
    if hasattr(status, '__dataclass_fields__'):
        # Es un dataclass, usar asdict
        return JSONResponse(content=asdict(status))
    elif isinstance(status, dict):
        # Es un diccionario, devolver directamente
        return JSONResponse(content=status)
    else:
        # Fallback: convertir a dict manualmente
        return JSONResponse(content={
            "request_id": request_id,
            "status": getattr(status, 'status', 'unknown'),
            "progress": getattr(status, 'progress', {}),
            "results": getattr(status, 'results', {}),
            "error_message": getattr(status, 'error_message', None),
            "created_at": getattr(status, 'created_at', time.time()),
            "updated_at": getattr(status, 'updated_at', time.time())
        })


@app.get("/webhook/health")
async def health_check():
    """
    Endpoint de salud del servicio
    """
    return {"status": "healthy", "timestamp": time.time()}


@app.get("/")
async def root():
    """
    Endpoint raíz con información del servicio
    """
    return {
        "service": "Webhook Generador de Contenido Educativo",
        "version": "2.0.0",
        "endpoints": {
            "curate": "/curate",
            "transcription_to_video": "/webhook/transcription-to-video",  # NUEVO
            "process": "/webhook/process",  # Legacy
            "status": "/webhook/status/{request_id}",
            "health": "/webhook/health"
        },
        "features": {
            "transcription_to_video": "Convierte transcripción (string o array) → guión → video automáticamente",
            "content_curation": "Cura contenido educativo usando IA",
            "legacy_processing": "Procesamiento original con 3 secciones"
        }
    }


if __name__ == "__main__":
    # Configuración del servidor
    uvicorn.run(
        "webhook_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
