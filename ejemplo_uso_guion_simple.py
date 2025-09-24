#!/usr/bin/env python3
"""
Ejemplo de Uso - Generador de Guión Simple
==========================================

Ejemplo práctico de cómo usar el generador de guiones simplificado.

Autor: Asistente IA
Fecha: 2025-09-23
"""

import os
import json
from generar_guion_simple import GeneradorGuionSimple


def ejemplo_basico():
    """Ejemplo básico de uso del generador."""
    print("🎬 Ejemplo Básico - Generador de Guión Simple")
    print("=" * 50)
    
    # Verificar configuración
    if not os.getenv('AZURE_OPENAI_ENDPOINT') or not os.getenv('AZURE_OPENAI_API_KEY'):
        print("❌ Error: Variables de entorno de Azure OpenAI no configuradas")
        print("   Configura AZURE_OPENAI_ENDPOINT y AZURE_OPENAI_API_KEY")
        return
    
    try:
        # 1. Crear instancia del generador
        print("1️⃣ Inicializando generador...")
        generador = GeneradorGuionSimple()
        
        # 2. Generar guión desde input_text.txt
        print("2️⃣ Generando guión desde transcripción...")
        guion = generador.generar_guion("input_text.txt")
        
        # 3. Mostrar resultados
        print(f"\n✅ ¡Guión generado exitosamente!")
        print(f"📊 Total de escenas: {len(guion)}")
        
        # 4. Mostrar cada escena
        print(f"\n📖 Escenas generadas:")
        for i, escena in enumerate(guion, 1):
            tipo = escena['type']
            script = escena['script']
            
            print(f"\n{i}. [{tipo.upper()}]")
            print(f"   Script: {script}")
            
            if 'image_prompt' in escena:
                print(f"   🖼️ Prompt imagen: {escena['image_prompt']}")
        
        # 5. Guardar resultado
        output_file = "ejemplo_guion_result.json"
        generador.save_guion(guion, output_file)
        print(f"\n💾 Guión guardado en: {output_file}")
        
        # 6. Mostrar estadísticas
        tipos = {}
        total_chars = 0
        for escena in guion:
            tipo = escena['type']
            tipos[tipo] = tipos.get(tipo, 0) + 1
            total_chars += len(escena['script'])
        
        print(f"\n📈 Estadísticas:")
        print(f"   • Total caracteres: {total_chars:,}")
        print(f"   • Promedio por escena: {total_chars // len(guion)} caracteres")
        print(f"   • Distribución por tipo:")
        for tipo, count in tipos.items():
            print(f"     - {tipo}: {count} escenas")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def ejemplo_personalizado():
    """Ejemplo con texto personalizado."""
    print("\n🎬 Ejemplo con Texto Personalizado")
    print("=" * 50)
    
    # Crear archivo de texto de ejemplo
    texto_ejemplo = """
    Hola, eh, bueno, hoy vamos a hablar sobre, este, sobre la inteligencia artificial.
    La inteligencia artificial es, digamos, es una tecnología que está, que está 
    revolucionando el mundo, ¿no? Eh, básicamente lo que hace es, este, simular
    la inteligencia humana en las máquinas. 
    
    Hay diferentes tipos de inteligencia artificial, ¿no? Está el machine learning,
    que es como, digamos, cuando las máquinas aprenden de los datos. También está
    el deep learning, que es más avanzado, usa redes neuronales artificiales.
    
    Y bueno, las aplicaciones son infinitas, ¿no? Desde asistentes virtuales hasta,
    este, carros autónomos, diagnósticos médicos, eh, todo eso.
    
    Es importante que entendamos estas tecnologías porque van a cambiar, van a cambiar
    completamente nuestra forma de trabajar y de vivir en los próximos años.
    """
    
    # Guardar texto de ejemplo
    with open("ejemplo_personalizado.txt", "w", encoding="utf-8") as f:
        f.write(texto_ejemplo)
    
    try:
        generador = GeneradorGuionSimple()
        guion = generador.generar_guion("ejemplo_personalizado.txt")
        
        print(f"✅ Guión personalizado generado: {len(guion)} escenas")
        
        # Mostrar solo intro y cierre
        intro = next((e for e in guion if e['type'] == 'intro'), None)
        cierre = next((e for e in guion if e['type'] == 'cierre'), None)
        
        if intro:
            print(f"\n🎬 INTRO: {intro['script']}")
        if cierre:
            print(f"\n🎯 CIERRE: {cierre['script']}")
        
        # Limpiar archivo temporal
        os.remove("ejemplo_personalizado.txt")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def ejemplo_integracion_pipeline():
    """Ejemplo de integración con el pipeline completo."""
    print("\n🎬 Ejemplo de Integración con Pipeline")
    print("=" * 50)
    
    try:
        # 1. Generar guión
        generador = GeneradorGuionSimple()
        guion = generador.generar_guion("input_text.txt")
        
        # 2. Preparar para pipeline posterior
        print("🔄 Preparando para pipeline TTS + Video...")
        
        pipeline_data = []
        for i, escena in enumerate(guion):
            item = {
                "id": f"escena_{i+1:02d}",
                "script": escena["script"],
                "type": escena["type"],
                "duration_estimate": len(escena["script"]) * 0.08,  # ~0.08s por carácter
                "tts_ready": True
            }
            
            # Agregar prompt de imagen si existe
            if "image_prompt" in escena:
                item["image_prompt"] = escena["image_prompt"]
                item["needs_image_generation"] = True
            
            pipeline_data.append(item)
        
        # 3. Guardar datos del pipeline
        with open("pipeline_ready_data.json", "w", encoding="utf-8") as f:
            json.dump(pipeline_data, f, ensure_ascii=False, indent=2)
        
        # 4. Mostrar resumen
        total_duration = sum(item["duration_estimate"] for item in pipeline_data)
        images_needed = sum(1 for item in pipeline_data if item.get("needs_image_generation"))
        
        print(f"✅ Pipeline preparado:")
        print(f"   📊 {len(pipeline_data)} elementos para procesar")
        print(f"   ⏱️ Duración estimada: {total_duration:.1f} segundos")
        print(f"   🖼️ Imágenes a generar: {images_needed}")
        print(f"   💾 Datos guardados en: pipeline_ready_data.json")
        
        # 5. Mostrar ejemplo de elemento del pipeline
        if pipeline_data:
            print(f"\n📋 Ejemplo de elemento del pipeline:")
            ejemplo = pipeline_data[0]
            print(json.dumps(ejemplo, ensure_ascii=False, indent=2))
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def main():
    """Función principal con ejemplos."""
    print("🎬 Ejemplos de Uso - Generador de Guión Simple")
    print("==============================================")
    
    # Ejemplo básico
    ejemplo_basico()
    
    # Ejemplo personalizado
    ejemplo_personalizado()
    
    # Ejemplo de integración
    ejemplo_integracion_pipeline()
    
    print("\n🎉 ¡Ejemplos completados!")
    print("\n📚 Para usar en tu código:")
    print("""
from generar_guion_simple import GeneradorGuionSimple

# Uso básico
generador = GeneradorGuionSimple()
guion = generador.generar_guion("mi_transcripcion.txt")

# Procesar resultado
for escena in guion:
    print(f"[{escena['type']}] {escena['script']}")
    """)


if __name__ == "__main__":
    main()
