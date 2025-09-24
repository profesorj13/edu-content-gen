#!/usr/bin/env python3
"""
Ejemplo de Uso Completo del Generador de Contenido Educativo
===========================================================

Este script demuestra cómo usar todas las funcionalidades del sistema
de forma programática para crear un flujo completo de contenido educativo.
"""

import json
import os
from pathlib import Path

# Importar módulos principales
from curador import curar_contenido
from audio_generator import generar_audio_simple, generar_audios_lote
from video_avatar_gen import generar_video_avatar, generar_videos_paralelos


def ejemplo_curador_contenido():
    """Ejemplo de curación de contenido educativo"""
    print("🔹 EJEMPLO: Curador de Contenido")
    print("=" * 50)
    
    # Crear archivo de ejemplo si no existe
    ejemplo_texto = """
    Hola estudiantes, bienvenidos a esta clase sobre inteligencia artificial. 
    La inteligencia artificial, o IA, es una rama de la informática que se enfoca en crear sistemas capaces de realizar tareas que normalmente requieren inteligencia humana.
    
    Algunos ejemplos de IA incluyen el reconocimiento de voz, como Siri o Alexa, los sistemas de recomendación de Netflix, y los vehículos autónomos.
    
    La IA se divide en varias categorías principales. Primero tenemos el aprendizaje automático o machine learning, que permite a las computadoras aprender de los datos sin ser programadas explícitamente.
    
    Luego está el aprendizaje profundo o deep learning, que utiliza redes neuronales artificiales para procesar información de manera similar al cerebro humano.
    
    ¿Tienen alguna pregunta sobre estos conceptos básicos antes de continuar?
    """
    
    # Guardar texto de ejemplo
    with open("ejemplo_clase_ia.txt", "w", encoding="utf-8") as f:
        f.write(ejemplo_texto.strip())
    
    # Curar contenido
    resultado = curar_contenido(
        input_file="ejemplo_clase_ia.txt",
        mode="one-step",
        model_type="mini",
        output_dir="resultados_ejemplo"
    )
    
    if resultado["exito"]:
        print("✅ Contenido curado exitosamente")
        print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
        print(f"🔢 Tokens: {resultado.get('uso_tokens', {}).get('total_tokens', 'N/A')}")
        print("📄 Contenido curado (primeros 200 caracteres):")
        print(resultado["contenido"][:200] + "...")
        return resultado["contenido"]
    else:
        print(f"❌ Error: {resultado['error']}")
        return None


def ejemplo_generador_audio():
    """Ejemplo de generación de audio individual"""
    print("\n🔹 EJEMPLO: Generador de Audio Individual")
    print("=" * 50)
    
    texto_ejemplo = "Bienvenidos a esta lección sobre inteligencia artificial. Hoy aprenderemos los conceptos fundamentales que necesitan conocer."
    
    resultado = generar_audio_simple(
        texto=texto_ejemplo,
        voz="profesora_femenina",
        calidad="high"
    )
    
    if resultado["exito"]:
        print("✅ Audio generado exitosamente")
        print(f"📁 Ruta local: {resultado['ruta_local']}")
        print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
        print(f"📊 Tamaño: {resultado['tamaño_bytes']} bytes")
        if resultado["url_audio"]:
            print(f"🌐 URL: {resultado['url_audio']}")
        return resultado["ruta_local"]
    else:
        print(f"❌ Error: {resultado['error']}")
        return None


def ejemplo_generador_audio_lote():
    """Ejemplo de generación de audio en lote"""
    print("\n🔹 EJEMPLO: Generador de Audio en Lote")
    print("=" * 50)
    
    # Lista de textos para generar
    lista_textos = [
        {
            "texto": "Lección 1: Introducción a la inteligencia artificial",
            "voz": "profesora_femenina"
        },
        {
            "texto": "Lección 2: Machine Learning y sus aplicaciones",
            "voz": "profesor_masculino"
        },
        {
            "texto": "Lección 3: Redes neuronales y deep learning",
            "voz": "narradora_femenina"
        }
    ]
    
    # Guardar configuración en JSON
    with open("ejemplo_audios_lote.json", "w", encoding="utf-8") as f:
        json.dump(lista_textos, f, ensure_ascii=False, indent=2)
    
    # Generar audios
    resultados = generar_audios_lote(lista_textos)
    
    exitosos = sum(1 for r in resultados if r["exito"])
    print(f"📊 Resultados: {exitosos}/{len(resultados)} audios generados")
    
    for i, resultado in enumerate(resultados, 1):
        if resultado["exito"]:
            print(f"✅ Audio {i}: {resultado['ruta_local']}")
        else:
            print(f"❌ Audio {i}: {resultado['error']}")
    
    return [r["ruta_local"] for r in resultados if r["exito"]]


def ejemplo_generador_video():
    """Ejemplo de generación de video individual"""
    print("\n🔹 EJEMPLO: Generador de Video Individual")
    print("=" * 50)
    
    # URL de imagen de avatar de ejemplo (puedes cambiar por tu propia imagen)
    imagen_avatar = "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg"
    
    texto_script = """
    Hola estudiantes, soy su profesora virtual de inteligencia artificial.
    En esta lección vamos a explorar los conceptos fundamentales de la IA.
    Comenzaremos con una definición clara y luego veremos ejemplos prácticos.
    ¿Están listos para comenzar este fascinante viaje?
    """
    
    resultado = generar_video_avatar(
        image_url=imagen_avatar,
        texto=texto_script.strip(),
        calidad="high",
        voz="profesora_femenina"
    )
    
    if resultado["exito"]:
        print("✅ Video generado exitosamente")
        print(f"📹 URL del video: {resultado['video_url']}")
        print(f"🎵 URL del audio: {resultado['audio_url']}")
        print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
        return resultado["video_url"]
    else:
        print(f"❌ Error: {resultado['error']}")
        return None


def ejemplo_generador_videos_lote():
    """Ejemplo de generación de videos en lote"""
    print("\n🔹 EJEMPLO: Generador de Videos en Lote")
    print("=" * 50)
    
    # Lista de videos para generar
    imagen_avatar = "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg"
    
    lista_videos = [
        {
            "image_url": imagen_avatar,
            "texto": "Introducción: ¿Qué es la inteligencia artificial?",
            "calidad": "high",
            "voz": "profesora_femenina"
        },
        {
            "image_url": imagen_avatar,
            "texto": "Capítulo 1: Historia y evolución de la IA",
            "calidad": "medium",
            "voz": "profesor_masculino"
        },
        {
            "image_url": imagen_avatar,
            "texto": "Capítulo 2: Aplicaciones actuales de la IA",
            "calidad": "high",
            "voz": "narradora_femenina"
        }
    ]
    
    # Guardar configuración en JSON
    with open("ejemplo_videos_lote.json", "w", encoding="utf-8") as f:
        json.dump(lista_videos, f, ensure_ascii=False, indent=2)
    
    # Generar videos en paralelo
    resultados = generar_videos_paralelos(lista_videos, max_workers=2)
    
    exitosos = sum(1 for r in resultados if r["exito"])
    print(f"📊 Resultados: {exitosos}/{len(resultados)} videos generados")
    
    for i, resultado in enumerate(resultados, 1):
        if resultado["exito"]:
            print(f"✅ Video {i}: {resultado['video_url']}")
        else:
            print(f"❌ Video {i}: {resultado['error']}")
    
    return [r["video_url"] for r in resultados if r["exito"]]


def flujo_completo_ejemplo():
    """Ejemplo de flujo completo: texto → contenido curado → audio → video"""
    print("\n🔹 EJEMPLO: Flujo Completo de Producción")
    print("=" * 50)
    
    # 1. Curar contenido
    print("Paso 1: Curando contenido...")
    contenido_curado = ejemplo_curador_contenido()
    
    if not contenido_curado:
        print("❌ No se pudo curar el contenido, abortando flujo")
        return
    
    # Extraer primer párrafo para el video
    primer_parrafo = contenido_curado.split('\n')[0][:200] + "..."
    
    # 2. Generar audio
    print("\nPaso 2: Generando audio...")
    audio_generado = generar_audio_simple(
        texto=primer_parrafo,
        voz="profesora_femenina",
        calidad="high"
    )
    
    # 3. Generar video
    print("\nPaso 3: Generando video...")
    if audio_generado["exito"]:
        video_generado = generar_video_avatar(
            image_url="https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
            texto=primer_parrafo,
            calidad="high",
            voz="profesora_femenina"
        )
        
        if video_generado["exito"]:
            print("🎉 ¡Flujo completo exitoso!")
            print(f"📄 Contenido curado guardado en: resultados_ejemplo/")
            print(f"🎵 Audio generado: {audio_generado['ruta_local']}")
            print(f"📹 Video generado: {video_generado['video_url']}")
        else:
            print(f"❌ Error generando video: {video_generado['error']}")
    else:
        print(f"❌ Error generando audio: {audio_generado['error']}")


def limpiar_archivos_ejemplo():
    """Limpia los archivos de ejemplo generados"""
    archivos_a_limpiar = [
        "ejemplo_clase_ia.txt",
        "ejemplo_audios_lote.json",
        "ejemplo_videos_lote.json"
    ]
    
    for archivo in archivos_a_limpiar:
        if os.path.exists(archivo):
            os.remove(archivo)
            print(f"🗑️  Eliminado: {archivo}")


def main():
    """Función principal que ejecuta todos los ejemplos"""
    print("🚀 EJEMPLOS DE USO - GENERADOR DE CONTENIDO EDUCATIVO")
    print("=" * 60)
    
    try:
        # Verificar variables de entorno básicas
        required_vars = ["ELEVENLABS_API_KEY", "FAL_KEY"]
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            print("⚠️  Variables de entorno faltantes para algunos ejemplos:")
            for var in missing_vars:
                print(f"   - {var}")
            print("\n💡 Configura tu archivo .env para ejecutar todos los ejemplos")
            print("   Algunos ejemplos pueden no funcionar sin estas variables")
            input("\nPresiona Enter para continuar con los ejemplos disponibles...")
        
        # Ejecutar ejemplos individuales
        ejemplo_curador_contenido()
        
        if os.getenv("ELEVENLABS_API_KEY"):
            ejemplo_generador_audio()
            ejemplo_generador_audio_lote()
        else:
            print("\n⚠️  Saltando ejemplos de audio (ELEVENLABS_API_KEY no configurada)")
        
        if os.getenv("FAL_KEY") and os.getenv("ELEVENLABS_API_KEY"):
            ejemplo_generador_video()
            ejemplo_generador_videos_lote()
        else:
            print("\n⚠️  Saltando ejemplos de video (FAL_KEY o ELEVENLABS_API_KEY no configuradas)")
        
        # Flujo completo (solo si todas las APIs están disponibles)
        if all(os.getenv(var) for var in ["AZURE_OPENAI_API_KEY_5", "ELEVENLABS_API_KEY", "FAL_KEY"]):
            flujo_completo_ejemplo()
        else:
            print("\n⚠️  Saltando flujo completo (algunas API keys no están configuradas)")
        
        print("\n🎉 ¡Ejemplos completados!")
        
        # Preguntar si limpiar archivos
        respuesta = input("\n¿Deseas limpiar los archivos de ejemplo generados? (s/n): ")
        if respuesta.lower() in ['s', 'sí', 'si', 'y', 'yes']:
            limpiar_archivos_ejemplo()
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Ejemplos interrumpidos por el usuario")
    except Exception as e:
        print(f"\n❌ Error ejecutando ejemplos: {e}")
    
    print("\n📚 Para más información, consulta el archivo README.md")


if __name__ == "__main__":
    main()
