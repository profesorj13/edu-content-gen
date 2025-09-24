#!/usr/bin/env python3
"""
Generador de Videos con Avatar - Interfaz Simplificada
======================================================

Este módulo proporciona una interfaz simplificada para generar videos con AI Avatar,
manteniendo toda la funcionalidad de procesamiento paralelo y características avanzadas.

Funciones principales:
- generar_video_avatar(): Genera un video individual
- generar_videos_paralelos(): Genera múltiples videos en paralelo
- VideoGenerator: Clase completa para control avanzado
"""

import os
import sys
import argparse
from typing import List, Dict, Any, Optional, Union
from dotenv import load_dotenv
from video_generator import VideoGenerator, VideoConfig, ProcessingResult

# Cargar variables de entorno
load_dotenv()


def generar_video_avatar(
    image_url: str,
    texto: str,
    calidad: str = "high",
    voz: str = "default",
    config_path: str = "config.yaml"
) -> Dict[str, Any]:
    """
    Genera un video individual con AI Avatar de forma simple
    
    Args:
        image_url: URL de la imagen del avatar
        texto: Texto del script educativo
        calidad: Calidad del video (high/medium/low)
        voz: ID de la voz TTS (default para voz automática)
        config_path: Ruta al archivo de configuración
        
    Returns:
        Diccionario con resultado:
        {
            "exito": bool,
            "video_url": str o None,
            "audio_url": str o None,
            "tiempo_procesamiento": float,
            "calidad_puntuacion": float o None,
            "error": str o None
        }
    """
    try:
        # Crear generador
        generator = VideoGenerator(config_path)
        
        # Crear configuración
        config = VideoConfig(
            image_url=image_url,
            script_text=texto,
            voice_id=voz,
            quality=calidad
        )
        
        # Generar video
        result = generator.generate_video(config)
        
        # Convertir resultado a formato simple
        return {
            "exito": result.success,
            "video_url": result.video_url,
            "audio_url": result.audio_url,
            "tiempo_procesamiento": result.processing_time,
            "calidad_puntuacion": result.quality_score,
            "error": result.error_message
        }
        
    except Exception as e:
        return {
            "exito": False,
            "video_url": None,
            "audio_url": None,
            "tiempo_procesamiento": 0.0,
            "calidad_puntuacion": None,
            "error": str(e)
        }


def generar_videos_paralelos(
    lista_videos: List[Dict[str, str]],
    max_workers: int = 3,
    config_path: str = "config.yaml"
) -> List[Dict[str, Any]]:
    """
    Genera múltiples videos en paralelo de forma simple
    
    Args:
        lista_videos: Lista de diccionarios con:
            {
                "image_url": str,
                "texto": str,
                "calidad": str (opcional, default="high"),
                "voz": str (opcional, default="default")
            }
        max_workers: Número máximo de workers paralelos
        config_path: Ruta al archivo de configuración
        
    Returns:
        Lista de resultados en el mismo orden que la entrada
    """
    try:
        # Crear generador
        generator = VideoGenerator(config_path)
        
        # Convertir lista a VideoConfig
        configs = []
        for video_data in lista_videos:
            config = VideoConfig(
                image_url=video_data["image_url"],
                script_text=video_data["texto"],
                voice_id=video_data.get("voz", "default"),
                quality=video_data.get("calidad", "high")
            )
            configs.append(config)
        
        # Generar videos en paralelo
        results = generator.generate_videos_batch(configs, max_workers)
        
        # Convertir resultados a formato simple
        resultados_simples = []
        for result in results:
            resultados_simples.append({
                "exito": result.success,
                "video_url": result.video_url,
                "audio_url": result.audio_url,
                "tiempo_procesamiento": result.processing_time,
                "calidad_puntuacion": result.quality_score,
                "error": result.error_message
            })
        
        return resultados_simples
        
    except Exception as e:
        # En caso de error, retornar lista con error
        return [{
            "exito": False,
            "video_url": None,
            "audio_url": None,
            "tiempo_procesamiento": 0.0,
            "calidad_puntuacion": None,
            "error": str(e)
        } for _ in lista_videos]


def ejemplo_uso_individual():
    """Ejemplo de uso para un video individual"""
    print("🎬 Ejemplo - Video Individual")
    print("=" * 40)
    
    resultado = generar_video_avatar(
        image_url="https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
        texto="¡Hola! Este es un ejemplo de video educativo generado con AI Avatar.",
        calidad="high"
    )
    
    if resultado["exito"]:
        print(f"✅ Video generado exitosamente!")
        print(f"📹 URL: {resultado['video_url']}")
        print(f"🎵 Audio: {resultado['audio_url']}")
        print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
    else:
        print(f"❌ Error: {resultado['error']}")


def ejemplo_uso_paralelo():
    """Ejemplo de uso para múltiples videos en paralelo"""
    print("\n🎬 Ejemplo - Videos Paralelos")
    print("=" * 40)
    
    lista_videos = [
        {
            "image_url": "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
            "texto": "Lección 1: Introducción a Python",
            "calidad": "high"
        },
        {
            "image_url": "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
            "texto": "Lección 2: Variables y tipos de datos",
            "calidad": "medium"
        },
        {
            "image_url": "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
            "texto": "Lección 3: Estructuras de control",
            "calidad": "high"
        }
    ]
    
    resultados = generar_videos_paralelos(lista_videos, max_workers=3)
    
    exitosos = sum(1 for r in resultados if r["exito"])
    print(f"📊 Resultados: {exitosos}/{len(resultados)} videos generados")
    
    for i, resultado in enumerate(resultados, 1):
        if resultado["exito"]:
            print(f"✅ Video {i}: {resultado['video_url']}")
        else:
            print(f"❌ Video {i}: {resultado['error']}")


def main():
    """Función principal para uso como script ejecutable"""
    parser = argparse.ArgumentParser(
        description="Generador de Videos con AI Avatar",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:

# Video individual
python video_avatar_gen.py --imagen "https://example.com/avatar.jpg" --texto "Hola mundo"

# Video con calidad específica
python video_avatar_gen.py --imagen "https://example.com/avatar.jpg" --texto "Hola mundo" --calidad "high"

# Múltiples videos (archivo JSON)
python video_avatar_gen.py --lote videos.json --workers 3

# Ejemplos de uso
python video_avatar_gen.py --ejemplos
        """
    )
    
    # Argumentos principales
    parser.add_argument("--imagen", help="URL de la imagen del avatar")
    parser.add_argument("--texto", help="Texto del script educativo")
    parser.add_argument("--calidad", choices=["high", "medium", "low"], 
                       default="high", help="Calidad del video")
    parser.add_argument("--voz", default="default", help="ID de la voz TTS")
    parser.add_argument("--config", default="config.yaml", help="Archivo de configuración")
    
    # Argumentos para lotes
    parser.add_argument("--lote", help="Archivo JSON con lista de videos")
    parser.add_argument("--workers", type=int, default=3, help="Número de workers paralelos")
    
    # Modo de ejemplo
    parser.add_argument("--ejemplos", action="store_true", help="Ejecutar ejemplos de uso")
    
    args = parser.parse_args()
    
    # Verificar FAL_KEY
    if not os.getenv("FAL_KEY"):
        print("❌ Error: FAL_KEY no está configurada")
        print("   Configura tu clave en el archivo .env o ejecuta:")
        print("   export FAL_KEY='tu_clave_aqui'")
        sys.exit(1)
    
    # Ejecutar ejemplos
    if args.ejemplos:
        ejemplo_uso_individual()
        ejemplo_uso_paralelo()
        return
    
    # Video individual
    if args.imagen and args.texto:
        print("🎬 Generando video individual...")
        resultado = generar_video_avatar(
            image_url=args.imagen,
            texto=args.texto,
            calidad=args.calidad,
            voz=args.voz,
            config_path=args.config
        )
        
        if resultado["exito"]:
            print("✅ Video generado exitosamente!")
            print(f"📹 URL: {resultado['video_url']}")
            print(f"🎵 Audio: {resultado['audio_url']}")
            print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
        else:
            print(f"❌ Error: {resultado['error']}")
            sys.exit(1)
    
    # Procesamiento en lote
    elif args.lote:
        print("🎬 Generando videos en lote...")
        try:
            import json
            with open(args.lote, 'r', encoding='utf-8') as f:
                lista_videos = json.load(f)
            
            resultados = generar_videos_paralelos(
                lista_videos, 
                max_workers=args.workers,
                config_path=args.config
            )
            
            exitosos = sum(1 for r in resultados if r["exito"])
            print(f"📊 Resultados: {exitosos}/{len(resultados)} videos generados")
            
            for i, resultado in enumerate(resultados, 1):
                if resultado["exito"]:
                    print(f"✅ Video {i}: {resultado['video_url']}")
                else:
                    print(f"❌ Video {i}: {resultado['error']}")
                    
        except Exception as e:
            print(f"❌ Error procesando lote: {e}")
            sys.exit(1)
    
    else:
        parser.print_help()


def generar_video_avatar_elevenlabs_directo(image_url, texto, voz="default", calidad="high"):
    """
    Genera un video con avatar usando ElevenLabs directo (no fal.ai)
    
    Args:
        image_url: URL de la imagen del avatar
        texto: Texto del script educativo
        voz: ID de la voz a usar (opcional)
        calidad: Calidad del video (high/medium/low)
        
    Returns:
        dict: Resultado con éxito, URLs y tiempo de procesamiento
    """
    generator = VideoGenerator("config.yaml")
    config = VideoConfig(
        image_url=image_url,
        script_text=texto,
        voice_id=voz,
        quality=calidad
    )
    
    result = generator.generate_video_with_elevenlabs_direct(config)
    
    return {
        "exito": result.success,
        "video_url": result.video_url,
        "audio_url": result.audio_url,
        "tiempo_procesamiento": result.processing_time,
        "error": result.error
    }

def generar_url_descarga_firmada(blob_name, horas_validez=1):
    """
    Genera una URL firmada para descargar un archivo de Google Cloud Storage
    
    Args:
        blob_name: Nombre del archivo en el bucket (ej: "audios/audio_123.mp3")
        horas_validez: Horas de validez de la URL (default: 1)
        
    Returns:
        str: URL firmada o None si falla
    """
    generator = VideoGenerator("config.yaml")
    return generator.generate_download_signed_url_v4(blob_name, horas_validez)

def generar_url_upload_firmada(blob_name, horas_validez=1):
    """
    Genera una URL firmada para subir un archivo a Google Cloud Storage
    
    Args:
        blob_name: Nombre del archivo en el bucket (ej: "audios/audio_123.mp3")
        horas_validez: Horas de validez de la URL (default: 1)
        
    Returns:
        str: URL firmada o None si falla
    """
    generator = VideoGenerator("config.yaml")
    return generator.generate_upload_signed_url_v4(blob_name, horas_validez)

if __name__ == "__main__":
    main()