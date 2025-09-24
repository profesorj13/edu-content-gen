#!/usr/bin/env python3
"""
Función principal para procesar slides desde JSON y devolver URLs de videos.
Esta es la interfaz principal que se usará en producción.
"""

import json
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
from slide_processor import SlideProcessor, SlideProcessingConfig


def process_slides_from_json(
    slides_json: List[Dict[str, Any]], 
    voice_id: str = 'pNInz6obpgDQGcFmaJgB',
    mobile_mode: bool = True,
    max_workers: Optional[int] = None,
    exclude_avatar_types: bool = True
) -> Dict[str, Any]:
    """
    Procesa slides desde JSON y devuelve URLs de videos listos.
    
    Args:
        slides_json: Lista de slides con estructura [{"type": "indice", "script": "..."}]
        voice_id: ID de voz de ElevenLabs
        mobile_mode: Si usar formato móvil 9:16
        max_workers: Número de workers paralelos (None = auto)
        exclude_avatar_types: Si excluir tipos "intro" y "cierre" (para flujo avatar)
    
    Returns:
        Dict con:
        - success: bool
        - videos: List[Dict] con URLs ordenadas
        - final_video_url: URL del video concatenado
        - total_time: float
        - errors: List[str] si hay errores
        - excluded_slides: List[Dict] slides excluidos para avatar
    """
    
    start_time = time.time()
    
    # Filtrar slides según el tipo
    excluded_slides = []
    slides_to_process = []
    
    if exclude_avatar_types:
        for slide in slides_json:
            if slide.get('type') in ['intro', 'cierre']:
                excluded_slides.append(slide)
                print(f"⏭️ Excluido para avatar: {slide['type'].upper()}")
            else:
                slides_to_process.append(slide)
        
        print(f"🎬 Procesando {len(slides_to_process)} slides (excluidos {len(excluded_slides)} para avatar)")
    else:
        slides_to_process = slides_json
        print(f"🎬 Procesando todos los {len(slides_to_process)} slides")
    
    # Si no hay slides para procesar, devolver resultado vacío
    if len(slides_to_process) == 0:
        return {
            'success': True,
            'videos': [],
            'final_video_url': None,
            'total_slides': len(slides_json),
            'successful_slides': 0,
            'failed_slides': 0,
            'total_time': 0,
            'errors': [],
            'excluded_slides': excluded_slides
        }
    
    # Configuración automática
    config = SlideProcessingConfig(
        output_directory=f'./output_{int(time.time())}',
        temp_directory=f'./temp_{int(time.time())}',
        voice_id=voice_id,
        max_workers=max_workers or len(slides_to_process),
        mobile_mode=mobile_mode,
        presentation_theme='mobile' if mobile_mode else 'default',
        slide_format='9:16' if mobile_mode else '16:9',
        image_density=150
    )
    
    # Procesar slides
    processor = SlideProcessor(config)
    results = processor.process_slides(slides_to_process)
    
    total_time = time.time() - start_time
    
    # Formatear respuesta
    videos = []
    errors = []
    
    for i, result in enumerate(results):
        slide_data = slides_to_process[i]  # Usar slides_to_process en lugar de slides_json
        
        if result.success and hasattr(result, 'video_path') and result.video_path:
            videos.append({
                'index': i + 1,
                'type': slide_data['type'],
                'duration': getattr(result, 'audio_duration', 0),
                'url': result.video_path
            })
        else:
            error_msg = getattr(result, 'error_message', 'Error desconocido')
            errors.append(f"Slide {i+1} ({slide_data['type']}): {error_msg}")
    
    # Concatenar videos si hay videos exitosos
    final_video_url = None
    if len(videos) > 1:
        print(f"\n🎬 Concatenando {len(videos)} videos en uno solo...")
        final_video_url = processor.concatenate_videos(results)
        if final_video_url:
            print(f"✅ Video final creado exitosamente")
        else:
            print(f"❌ Error creando video final")
    
    return {
        'success': len(errors) == 0,
        'videos': videos,
        'final_video_url': final_video_url,  # URL del video concatenado
        'total_slides': len(slides_json),
        'processed_slides': len(slides_to_process),
        'successful_slides': len(videos),
        'failed_slides': len(errors),
        'excluded_slides': excluded_slides,  # Slides excluidos para avatar
        'total_time': round(total_time, 2),
        'errors': errors
    }


def main():
    """Función principal para testing directo"""
    
    # Cargar JSON de test
    try:
        with open('guion_test_ppt.json', 'r', encoding='utf-8') as f:
            slides_data = json.load(f)
    except FileNotFoundError:
        print("❌ Error: No se encontró guion_test_ppt.json")
        return
    
    print(f"🚀 Procesando {len(slides_data)} slides...")
    
    # Procesar
    result = process_slides_from_json(
        slides_json=slides_data,
        voice_id='pNInz6obpgDQGcFmaJgB',
        mobile_mode=True
    )
    
    # Mostrar resultado
    print(f"\n📊 RESULTADO:")
    print(f"✅ Éxito: {result['success']}")
    print(f"📹 Videos generados: {result['successful_slides']}/{result['processed_slides']}")
    print(f"📊 Total slides: {result['total_slides']} (procesados: {result['processed_slides']}, excluidos: {len(result['excluded_slides'])})")
    print(f"⏱️ Tiempo total: {result['total_time']}s")
    
    if result['excluded_slides']:
        print(f"\n⏭️ SLIDES EXCLUIDOS PARA AVATAR:")
        for slide in result['excluded_slides']:
            print(f"  - {slide['type'].upper()}: {slide.get('script', '')[:50]}...")
    
    if result['errors']:
        print(f"\n❌ ERRORES:")
        for error in result['errors']:
            print(f"  - {error}")
    
    if result['videos']:
        print(f"\n🔗 VIDEOS INDIVIDUALES:")
        for video in result['videos']:
            print(f"{video['index']}. [{video['type'].upper()}] ({video['duration']:.1f}s):")
            print(f"   {video['url']}")
            print()
    
    if result.get('final_video_url'):
        print(f"🎬 VIDEO FINAL CONCATENADO:")
        print(f"   {result['final_video_url']}")
        print()


if __name__ == "__main__":
    main()
