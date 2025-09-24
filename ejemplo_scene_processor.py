#!/usr/bin/env python3
"""
Ejemplo de uso del Procesador de Escenas Paralelo
=================================================

Este script demuestra cómo usar el SceneProcessor para procesar
todas las escenas de un guión educativo en paralelo.
"""

import os
import json
from scene_processor import SceneProcessor, ProcessingConfig, process_script_scenes


def ejemplo_basico():
    """Ejemplo básico usando la función de conveniencia"""
    print("🎓 Ejemplo Básico - Procesamiento de Escenas")
    print("=" * 50)
    
    # Verificar que existe el archivo de guión
    if not os.path.exists("guion_simple_result.json"):
        print("❌ No se encontró el archivo guion_simple_result.json")
        print("   Ejecuta primero el generador de guiones para crear este archivo.")
        return
    
    # Configuración personalizada
    config = ProcessingConfig(
        max_workers=2,  # Reducido para evitar sobrecargar el sistema
        avatar_image_url="https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
        voice_id="default",
        video_quality="medium",  # Calidad media para procesamiento más rápido
        presentation_theme="default",
        output_directory="./ejemplo_scene_output"
    )
    
    try:
        # Procesar todas las escenas
        results, summary = process_script_scenes("guion_simple_result.json", config)
        
        # Mostrar resumen detallado
        print_detailed_summary(summary, results)
        
        # Mostrar archivos generados
        print_generated_files(config.output_directory)
        
    except Exception as e:
        print(f"❌ Error durante el procesamiento: {str(e)}")


def ejemplo_avanzado():
    """Ejemplo avanzado con control granular"""
    print("\n🚀 Ejemplo Avanzado - Control Granular")
    print("=" * 50)
    
    # Cargar escenas manualmente
    try:
        with open("guion_simple_result.json", 'r', encoding='utf-8') as f:
            scenes = json.load(f)
    except FileNotFoundError:
        print("❌ No se encontró el archivo guion_simple_result.json")
        return
    
    # Configuración avanzada
    config = ProcessingConfig(
        max_workers=3,
        avatar_image_url="https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
        voice_id="default",
        video_quality="high",
        presentation_theme="gaia",  # Tema diferente
        output_directory="./ejemplo_scene_output_avanzado"
    )
    
    # Crear procesador
    processor = SceneProcessor(config)
    
    print(f"📋 Procesando {len(scenes)} escenas con configuración avanzada...")
    
    # Mostrar preview de las escenas
    print("\n📝 Preview de escenas a procesar:")
    for i, scene in enumerate(scenes):
        scene_type = scene.get('type', 'unknown')
        script_preview = scene.get('script', '')[:80] + "..." if len(scene.get('script', '')) > 80 else scene.get('script', '')
        print(f"   {i+1:2d}. [{scene_type:10}] {script_preview}")
    
    # Procesar escenas
    try:
        results = processor.process_scenes(scenes)
        summary = processor.get_summary()
        
        # Guardar resultados
        results_path = os.path.join(config.output_directory, "detailed_results.json")
        processor.save_results(results_path)
        
        # Análisis detallado
        analyze_results(results, summary)
        
    except Exception as e:
        print(f"❌ Error durante el procesamiento avanzado: {str(e)}")


def print_detailed_summary(summary: dict, results: list):
    """Imprime un resumen detallado del procesamiento"""
    print("\n📈 Resumen Detallado del Procesamiento:")
    print(f"   🎬 Total de escenas: {summary['total_scenes']}")
    print(f"   ✅ Exitosas: {summary['successful_scenes']}")
    print(f"   ❌ Fallidas: {summary['failed_scenes']}")
    print(f"   📊 Tasa de éxito: {summary['success_rate']:.1f}%")
    print(f"   ⏱️  Tiempo total: {summary['total_processing_time']:.2f}s")
    print(f"   ⏱️  Tiempo promedio: {summary['average_processing_time']:.2f}s por escena")
    
    print("\n📋 Estadísticas por tipo de escena:")
    for scene_type, stats in summary['by_scene_type'].items():
        success_rate = (stats['successful'] / stats['total']) * 100
        print(f"   📌 {scene_type.upper():12}: {stats['successful']:2d}/{stats['total']:2d} ({success_rate:5.1f}%)")
    
    # Mostrar detalles de escenas exitosas
    successful_results = [r for r in results if r.success]
    if successful_results:
        print("\n✅ Escenas procesadas exitosamente:")
        for result in successful_results:
            content_type = "Video" if result.content_url and 'video' in result.content_url else "Presentación"
            print(f"   {result.scene_index+1:2d}. [{result.scene_type:10}] {content_type} - {result.processing_time:.2f}s")
    
    # Mostrar errores si los hay
    if summary['errors']:
        print("\n⚠️  Errores encontrados:")
        for error in summary['errors']:
            print(f"   Escena {error['scene_index'] + 1}: {error['error']}")


def print_generated_files(output_directory: str):
    """Muestra los archivos generados en el directorio de salida"""
    print(f"\n📁 Archivos generados en: {output_directory}")
    
    if not os.path.exists(output_directory):
        print("   ⚠️  El directorio de salida no existe")
        return
    
    try:
        # Listar contenido del directorio
        items = []
        for root, dirs, files in os.walk(output_directory):
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, output_directory)
                file_size = os.path.getsize(file_path)
                items.append((rel_path, file_size))
        
        if not items:
            print("   📭 No se encontraron archivos generados")
            return
        
        # Ordenar por tipo y tamaño
        items.sort()
        
        print(f"   📊 Total: {len(items)} archivos")
        for rel_path, file_size in items:
            size_str = format_file_size(file_size)
            file_type = get_file_type_icon(rel_path)
            print(f"   {file_type} {rel_path:40} ({size_str:>8})")
            
    except Exception as e:
        print(f"   ❌ Error listando archivos: {str(e)}")


def analyze_results(results: list, summary: dict):
    """Análisis detallado de los resultados"""
    print("\n🔍 Análisis Detallado de Resultados:")
    
    # Análisis de rendimiento
    processing_times = [r.processing_time for r in results if r.success]
    if processing_times:
        min_time = min(processing_times)
        max_time = max(processing_times)
        avg_time = sum(processing_times) / len(processing_times)
        
        print(f"   ⏱️  Tiempos de procesamiento:")
        print(f"      Mínimo: {min_time:.2f}s")
        print(f"      Máximo: {max_time:.2f}s") 
        print(f"      Promedio: {avg_time:.2f}s")
    
    # Análisis por tipo de contenido
    avatar_scenes = [r for r in results if r.scene_type in ['intro', 'cierre']]
    presentation_scenes = [r for r in results if r.scene_type in ['indice', 'desarrollo', 'imagen']]
    
    if avatar_scenes:
        avatar_success = sum(1 for r in avatar_scenes if r.success)
        avatar_avg_time = sum(r.processing_time for r in avatar_scenes) / len(avatar_scenes)
        print(f"   🎬 Escenas de Avatar: {avatar_success}/{len(avatar_scenes)} exitosas, {avatar_avg_time:.2f}s promedio")
    
    if presentation_scenes:
        pres_success = sum(1 for r in presentation_scenes if r.success)
        pres_avg_time = sum(r.processing_time for r in presentation_scenes) / len(presentation_scenes)
        print(f"   📋 Escenas de Presentación: {pres_success}/{len(presentation_scenes)} exitosas, {pres_avg_time:.2f}s promedio")
    
    # Recomendaciones
    print("\n💡 Recomendaciones:")
    if summary['success_rate'] < 80:
        print("   ⚠️  Tasa de éxito baja. Considera reducir el número de workers o revisar la configuración.")
    if summary['average_processing_time'] > 30:
        print("   ⚠️  Tiempo promedio alto. Considera usar calidad 'medium' para procesamiento más rápido.")
    if len([r for r in results if not r.success]) > 0:
        print("   🔧 Revisa los errores específicos para identificar problemas recurrentes.")


def format_file_size(size_bytes: int) -> str:
    """Formatea el tamaño de archivo de forma legible"""
    if size_bytes < 1024:
        return f"{size_bytes}B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes/1024:.1f}KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes/(1024*1024):.1f}MB"
    else:
        return f"{size_bytes/(1024*1024*1024):.1f}GB"


def get_file_type_icon(filename: str) -> str:
    """Retorna un icono según el tipo de archivo"""
    ext = os.path.splitext(filename)[1].lower()
    icons = {
        '.json': '📋',
        '.pdf': '📄',
        '.png': '🖼️',
        '.jpg': '🖼️',
        '.jpeg': '🖼️',
        '.mp4': '🎬',
        '.mp3': '🎵',
        '.md': '📝'
    }
    return icons.get(ext, '📄')


def main():
    """Función principal que ejecuta los ejemplos"""
    print("🎓 Procesador de Escenas Paralelo - Ejemplos de Uso")
    print("=" * 60)
    
    # Verificar dependencias básicas
    if not os.path.exists("scene_processor.py"):
        print("❌ No se encontró scene_processor.py")
        return
    
    if not os.path.exists("video_avatar_gen.py"):
        print("❌ No se encontró video_avatar_gen.py")
        return
    
    if not os.path.exists("ppt-gen/marp_generator.py"):
        print("❌ No se encontró ppt-gen/marp_generator.py")
        return
    
    print("✅ Dependencias básicas encontradas")
    
    # Ejecutar ejemplos
    ejemplo_basico()
    ejemplo_avanzado()
    
    print("\n🎉 Ejemplos completados!")
    print("📚 Para más información, revisa la documentación en scene_processor.py")


if __name__ == "__main__":
    main()
