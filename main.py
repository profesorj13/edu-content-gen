#!/usr/bin/env python3
"""
Generador de Contenido Educativo - Interfaz Principal
====================================================

Este es el punto de entrada principal para todas las funcionalidades
del generador de contenido educativo:

1. Curador de Contenido - Limpia y estructura texto educativo
2. Generador de Audio - Crea audio con ElevenLabs TTS  
3. Generador de Videos - Crea videos con AI Avatar
4. Generador de Presentaciones - Crea presentaciones Marp/Reveal.js

Uso:
    python main.py --help
    python main.py curar --input texto.txt --mode one-step
    python main.py audio --texto "Hola mundo" --voz profesora_femenina
    python main.py video --imagen url --texto "Script" --voz default
    python main.py presentacion --input contenido.md --tema simple
"""

import os
import sys
import argparse
import json
from pathlib import Path
from typing import Dict, Any, List
from dotenv import load_dotenv

# Importar módulos principales
from curador import ContentCurator, CuradorConfig, curar_contenido
from audio_generator import AudioGenerator, generar_audio_simple, generar_audios_lote
from video_avatar_gen import generar_video_avatar, generar_videos_paralelos
from ppt_gen.marp_generator import MarpPresentationGenerator

# Cargar variables de entorno
load_dotenv()


def setup_environment():
    """Verifica que el entorno esté configurado correctamente"""
    required_vars = {
        "curador": [
            "AZURE_OPENAI_API_KEY_5",
            "AZURE_OPENAI_ENDPOINT_5",
            "AZURE_OPENAI_API_VERSION_5",
            "AZURE_OPENAI_DEPLOYMENT_5_MINI"
        ],
        "audio": ["ELEVENLABS_API_KEY"],
        "video": ["FAL_KEY", "ELEVENLABS_API_KEY"]
    }
    
    missing = {}
    for module, vars_list in required_vars.items():
        missing_vars = [var for var in vars_list if not os.getenv(var)]
        if missing_vars:
            missing[module] = missing_vars
    
    if missing:
        print("⚠️  Variables de entorno faltantes:")
        for module, vars_list in missing.items():
            print(f"  {module.upper()}: {', '.join(vars_list)}")
        print("\n💡 Configura las variables en tu archivo .env")
        return False
    
    return True


def comando_curar(args):
    """Ejecuta el curador de contenido"""
    print("📝 Iniciando curación de contenido...")
    
    if not os.path.exists(args.input):
        print(f"❌ Archivo no encontrado: {args.input}")
        return False
    
    resultado = curar_contenido(
        input_file=args.input,
        mode=args.mode,
        model_type=args.model,
        output_dir=args.output
    )
    
    if resultado["exito"]:
        print("✅ Curación completada exitosamente!")
        print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
        print(f"📁 Resultado guardado en: {args.output}")
        if resultado["uso_tokens"]:
            print(f"🔢 Tokens usados: {resultado['uso_tokens'].get('total_tokens', 'N/A')}")
    else:
        print(f"❌ Error: {resultado['error']}")
        return False
    
    return True


def comando_audio(args):
    """Ejecuta el generador de audio"""
    print("🎵 Iniciando generación de audio...")
    
    if args.lote:
        # Procesamiento en lote desde archivo JSON
        if not os.path.exists(args.lote):
            print(f"❌ Archivo no encontrado: {args.lote}")
            return False
        
        try:
            with open(args.lote, 'r', encoding='utf-8') as f:
                lista_textos = json.load(f)
            
            resultados = generar_audios_lote(lista_textos)
            exitosos = sum(1 for r in resultados if r["exito"])
            
            print(f"📊 Resultados: {exitosos}/{len(resultados)} audios generados")
            
            for i, resultado in enumerate(resultados, 1):
                if resultado["exito"]:
                    print(f"✅ Audio {i}: {resultado['ruta_local']}")
                else:
                    print(f"❌ Audio {i}: {resultado['error']}")
            
        except Exception as e:
            print(f"❌ Error procesando lote: {e}")
            return False
    
    else:
        # Audio individual
        if not args.texto:
            print("❌ Debes proporcionar --texto para generar audio individual")
            return False
        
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
            return False
    
    return True


def comando_video(args):
    """Ejecuta el generador de videos"""
    print("🎬 Iniciando generación de video...")
    
    if args.lote:
        # Procesamiento en lote desde archivo JSON
        if not os.path.exists(args.lote):
            print(f"❌ Archivo no encontrado: {args.lote}")
            return False
        
        try:
            with open(args.lote, 'r', encoding='utf-8') as f:
                lista_videos = json.load(f)
            
            resultados = generar_videos_paralelos(
                lista_videos, 
                max_workers=args.workers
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
            return False
    
    else:
        # Video individual
        if not args.imagen or not args.texto:
            print("❌ Debes proporcionar --imagen y --texto para generar video individual")
            return False
        
        resultado = generar_video_avatar(
            image_url=args.imagen,
            texto=args.texto,
            calidad=args.calidad,
            voz=args.voz
        )
        
        if resultado["exito"]:
            print("✅ Video generado exitosamente!")
            print(f"📹 URL: {resultado['video_url']}")
            print(f"🎵 Audio: {resultado['audio_url']}")
            print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
        else:
            print(f"❌ Error: {resultado['error']}")
            return False
    
    return True


def comando_presentacion(args):
    """Ejecuta el generador de presentaciones"""
    print("📊 Iniciando generación de presentación...")
    
    if not os.path.exists(args.input):
        print(f"❌ Archivo no encontrado: {args.input}")
        return False
    
    try:
        # Leer contenido
        with open(args.input, 'r', encoding='utf-8') as f:
            contenido = f.read()
        
        # Generar presentación
        generator = MarpPresentationGenerator(theme=args.tema)
        
        # Crear diapositiva simple con el contenido
        generator.add_text_image_slide("Contenido", contenido)
        
        resultado = generator.generate_complete_presentation(
            output_dir=args.output,
            presentation_name="presentacion"
        )
        
        if resultado.get("success"):
            print("✅ Presentación generada exitosamente!")
            print(f"📁 Archivos generados:")
            print(f"  - Markdown: {resultado.get('markdown_path', '')}")
            print(f"  - PDF: {resultado.get('pdf_path', '')}")
            print(f"  - Imágenes: {resultado.get('images_dir', '')}")
            if resultado.get("image_files"):
                for img in resultado["image_files"]:
                    print(f"    • {img}")
        else:
            print(f"❌ Error: {resultado.get('error', 'Error desconocido')}")
            return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    return True


def comando_listar_voces(args):
    """Lista las voces disponibles"""
    try:
        from audio_generator import AudioGenerator
        generator = AudioGenerator()
        voces = generator.list_available_voices()
        
        print("🎤 Voces disponibles:")
        print("=" * 50)
        
        # Agrupar por tipo
        educativas = {}
        populares = {}
        otras = {}
        
        for nombre, voice_id in voces.items():
            if nombre.startswith("educational_"):
                educativas[nombre.replace("educational_", "")] = voice_id
            elif nombre.startswith("popular_"):
                populares[nombre.replace("popular_", "")] = voice_id
            else:
                otras[nombre] = voice_id
        
        if educativas:
            print("\n📚 Voces Educativas:")
            for nombre, voice_id in educativas.items():
                print(f"  - {nombre}: {voice_id}")
        
        if populares:
            print("\n⭐ Voces Populares:")
            for nombre, voice_id in populares.items():
                print(f"  - {nombre}: {voice_id}")
        
        if otras:
            print("\n🎵 Otras Voces:")
            for nombre, voice_id in otras.items():
                print(f"  - {nombre}: {voice_id}")
        
        print(f"\n💡 Usa 'default' para la voz por defecto")
        
    except Exception as e:
        print(f"❌ Error listando voces: {e}")
        return False
    
    return True


def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description="Generador de Contenido Educativo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:

# Curar contenido
python main.py curar --input texto.txt --mode one-step --model mini

# Generar audio individual
python main.py audio --texto "Hola mundo" --voz profesora_femenina --calidad high

# Generar audio en lote
python main.py audio --lote audios.json

# Generar video individual
python main.py video --imagen "https://example.com/avatar.jpg" --texto "Script educativo"

# Generar videos en lote
python main.py video --lote videos.json --workers 3

# Generar presentación
python main.py presentacion --input contenido.md --tema simple --aspecto 16:9

# Listar voces disponibles
python main.py listar-voces
        """
    )
    
    subparsers = parser.add_subparsers(dest='comando', help='Comandos disponibles')
    
    # Comando curar
    parser_curar = subparsers.add_parser('curar', help='Curar contenido educativo')
    parser_curar.add_argument('--input', required=True, help='Archivo de texto a procesar')
    parser_curar.add_argument('--mode', choices=['baseline', 'one-step', 'two-meta'], 
                             default='one-step', help='Modo de procesamiento')
    parser_curar.add_argument('--model', choices=['mini', 'nano'], 
                             default='mini', help='Modelo GPT-5 a usar')
    parser_curar.add_argument('--output', default='results', help='Directorio de salida')
    
    # Comando audio
    parser_audio = subparsers.add_parser('audio', help='Generar audio educativo')
    parser_audio.add_argument('--texto', help='Texto a convertir en audio')
    parser_audio.add_argument('--voz', default='default', help='ID o nombre de voz')
    parser_audio.add_argument('--calidad', choices=['high', 'medium', 'low'], 
                             default='high', help='Calidad del audio')
    parser_audio.add_argument('--lote', help='Archivo JSON con lista de textos')
    
    # Comando video
    parser_video = subparsers.add_parser('video', help='Generar videos educativos')
    parser_video.add_argument('--imagen', help='URL de la imagen del avatar')
    parser_video.add_argument('--texto', help='Texto del script educativo')
    parser_video.add_argument('--voz', default='default', help='ID o nombre de voz')
    parser_video.add_argument('--calidad', choices=['high', 'medium', 'low'], 
                             default='high', help='Calidad del video')
    parser_video.add_argument('--lote', help='Archivo JSON con lista de videos')
    parser_video.add_argument('--workers', type=int, default=3, 
                             help='Número de workers paralelos para lotes')
    
    # Comando presentación
    parser_ppt = subparsers.add_parser('presentacion', help='Generar presentaciones')
    parser_ppt.add_argument('--input', required=True, help='Archivo markdown con contenido')
    parser_ppt.add_argument('--tema', default='simple', help='Tema de la presentación')
    parser_ppt.add_argument('--aspecto', default='16:9', choices=['16:9', '4:3'], 
                           help='Relación de aspecto')
    parser_ppt.add_argument('--output', default='output', help='Directorio de salida')
    
    # Comando listar voces
    parser_voces = subparsers.add_parser('listar-voces', help='Listar voces disponibles')
    
    args = parser.parse_args()
    
    # Verificar que se proporcionó un comando
    if not args.comando:
        parser.print_help()
        return
    
    # Verificar entorno solo para comandos que lo necesitan
    if args.comando in ['curar', 'audio', 'video']:
        if not setup_environment():
            sys.exit(1)
    
    # Ejecutar comando correspondiente
    success = False
    
    if args.comando == 'curar':
        success = comando_curar(args)
    elif args.comando == 'audio':
        success = comando_audio(args)
    elif args.comando == 'video':
        success = comando_video(args)
    elif args.comando == 'presentacion':
        success = comando_presentacion(args)
    elif args.comando == 'listar-voces':
        success = comando_listar_voces(args)
    
    if not success:
        sys.exit(1)
    
    print("\n🎉 ¡Proceso completado exitosamente!")


if __name__ == "__main__":
    main()
