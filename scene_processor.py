#!/usr/bin/env python3
"""
Procesador de Escenas Paralelo - Edu Video Generator
===================================================

Este módulo procesa en paralelo las diferentes escenas de un guión educativo,
utilizando diferentes generadores según el tipo de escena:

- intro/cierre: video_avatar_gen.py 
- indice/desarrollo: ppt-gen (presentaciones)
- imagen: ppt-gen con imagen específica

Características:
- Procesamiento paralelo de escenas
- Manejo de diferentes tipos de contenido
- Agregación de resultados
- Manejo robusto de errores
"""

import json
import os
import sys
import asyncio
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import time
from datetime import datetime

# Importar módulos locales
from video_avatar_gen import generar_video_avatar
sys.path.append('./ppt-gen')
from marp_generator import MarpPresentationGenerator, SlideContent


@dataclass
class SceneResult:
    """Resultado del procesamiento de una escena"""
    scene_index: int
    scene_type: str
    success: bool
    content_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    processing_time: float = 0.0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass 
class ProcessingConfig:
    """Configuración para el procesamiento de escenas"""
    max_workers: int = 3
    avatar_image_url: str = "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg"
    voice_id: str = "default"
    video_quality: str = "high"
    presentation_theme: str = "default"
    output_directory: str = "./scene_output"
    temp_directory: Optional[str] = None
    
    def __post_init__(self):
        if self.temp_directory is None:
            self.temp_directory = tempfile.mkdtemp(prefix="edu_video_gen_")


class SceneProcessor:
    """Procesador principal de escenas paralelo"""
    
    def __init__(self, config: ProcessingConfig):
        self.config = config
        self.results: List[SceneResult] = []
        
        # Crear directorios necesarios
        Path(self.config.output_directory).mkdir(parents=True, exist_ok=True)
        Path(self.config.temp_directory).mkdir(parents=True, exist_ok=True)
        
    def _process_avatar_scene(self, scene: Dict[str, Any], scene_index: int) -> SceneResult:
        """
        Procesa escenas de tipo intro/cierre usando video_avatar_gen
        
        Args:
            scene: Diccionario con datos de la escena
            scene_index: Índice de la escena
            
        Returns:
            SceneResult con el resultado del procesamiento
        """
        start_time = time.time()
        
        try:
            print(f"🎬 Procesando escena {scene_index + 1} (tipo: {scene['type']}) - Avatar...")
            
            # Generar video con avatar
            result = generar_video_avatar(
                image_url=self.config.avatar_image_url,
                texto=scene['script'],
                calidad=self.config.video_quality,
                voz=self.config.voice_id
            )
            
            processing_time = time.time() - start_time
            
            if result['exito']:
                return SceneResult(
                    scene_index=scene_index,
                    scene_type=scene['type'],
                    success=True,
                    content_url=result['video_url'],
                    thumbnail_url=result.get('thumbnail_url'),
                    processing_time=processing_time,
                    metadata={
                        'audio_url': result.get('audio_url'),
                        'quality_score': result.get('calidad_puntuacion'),
                        'script_length': len(scene['script'])
                    }
                )
            else:
                return SceneResult(
                    scene_index=scene_index,
                    scene_type=scene['type'],
                    success=False,
                    processing_time=processing_time,
                    error_message=result.get('error', 'Error desconocido en generación de avatar')
                )
                
        except Exception as e:
            processing_time = time.time() - start_time
            return SceneResult(
                scene_index=scene_index,
                scene_type=scene['type'],
                success=False,
                processing_time=processing_time,
                error_message=f"Error procesando escena avatar: {str(e)}"
            )
    
    def _process_presentation_scene(self, scene: Dict[str, Any], scene_index: int) -> SceneResult:
        """
        Procesa escenas de tipo índice/desarrollo/imagen usando ppt-gen
        
        Args:
            scene: Diccionario con datos de la escena
            scene_index: Índice de la escena
            
        Returns:
            SceneResult con el resultado del procesamiento
        """
        start_time = time.time()
        
        try:
            print(f"📋 Procesando escena {scene_index + 1} (tipo: {scene['type']}) - Presentación...")
            
            # Crear generador de presentación
            generator = MarpPresentationGenerator(
                theme=self.config.presentation_theme,
                paginate=True
            )
            
            # Agregar diapositiva según el tipo de escena
            if scene['type'] == 'indice':
                # Parsear el contenido del índice
                items = []
                lines = scene['script'].split('\n')
                for line in lines:
                    if line.strip() and ('1)' in line or '2)' in line or '3)' in line or '4)' in line or '5)' in line):
                        # Extraer elementos del índice
                        parts = line.split(')')
                        if len(parts) > 1:
                            items.append(parts[1].strip().rstrip('.'))
                
                if not items:
                    # Fallback: usar el script completo como contenido
                    items = [scene['script']]
                
                generator.add_index_slide("Índice del Contenido", items)
                
            elif scene['type'] == 'imagen':
                # Para escenas con imagen, crear diapositiva con imagen
                image_prompt = scene.get('image_prompt', '')
                # Por ahora usamos texto, en el futuro se podría generar la imagen
                generator.add_text_image_slide(
                    f"Escena Visual {scene_index + 1}",
                    scene['script'],
                    None  # image_path se puede agregar cuando se implemente generación de imágenes
                )
                
            else:  # desarrollo y otros tipos
                generator.add_text_image_slide(
                    f"Contenido {scene_index + 1}",
                    scene['script']
                )
            
            # Generar presentación
            scene_output_dir = os.path.join(self.config.output_directory, f"scene_{scene_index:03d}")
            result = generator.generate_complete_presentation(
                scene_output_dir,
                f"scene_{scene_index:03d}_{scene['type']}"
            )
            
            processing_time = time.time() - start_time
            
            if result['success']:
                # Usar la primera imagen como thumbnail si está disponible
                thumbnail_url = None
                if result['image_files']:
                    thumbnail_url = result['image_files'][0]
                
                return SceneResult(
                    scene_index=scene_index,
                    scene_type=scene['type'],
                    success=True,
                    content_url=result['pdf_path'],
                    thumbnail_url=thumbnail_url,
                    processing_time=processing_time,
                    metadata={
                        'markdown_path': result['markdown_path'],
                        'images_dir': result['images_dir'],
                        'image_count': len(result['image_files']),
                        'image_files': result['image_files'],
                        'script_length': len(scene['script'])
                    }
                )
            else:
                return SceneResult(
                    scene_index=scene_index,
                    scene_type=scene['type'],
                    success=False,
                    processing_time=processing_time,
                    error_message="Error generando presentación"
                )
                
        except Exception as e:
            processing_time = time.time() - start_time
            return SceneResult(
                scene_index=scene_index,
                scene_type=scene['type'],
                success=False,
                processing_time=processing_time,
                error_message=f"Error procesando escena presentación: {str(e)}"
            )
    
    def _process_single_scene(self, scene: Dict[str, Any], scene_index: int) -> SceneResult:
        """
        Procesa una escena individual según su tipo
        
        Args:
            scene: Diccionario con datos de la escena
            scene_index: Índice de la escena
            
        Returns:
            SceneResult con el resultado del procesamiento
        """
        scene_type = scene.get('type', '').lower()
        
        # Determinar qué procesador usar según el tipo de escena
        if scene_type in ['intro', 'cierre']:
            return self._process_avatar_scene(scene, scene_index)
        elif scene_type in ['indice', 'desarrollo', 'imagen']:
            return self._process_presentation_scene(scene, scene_index)
        else:
            # Tipo desconocido, usar presentación por defecto
            print(f"⚠️  Tipo de escena desconocido: {scene_type}. Usando presentación.")
            return self._process_presentation_scene(scene, scene_index)
    
    def process_scenes(self, scenes: List[Dict[str, Any]]) -> List[SceneResult]:
        """
        Procesa todas las escenas en paralelo
        
        Args:
            scenes: Lista de diccionarios con datos de las escenas
            
        Returns:
            Lista de SceneResult con los resultados del procesamiento
        """
        print(f"🚀 Iniciando procesamiento paralelo de {len(scenes)} escenas...")
        print(f"👥 Usando {self.config.max_workers} workers paralelos")
        
        start_time = time.time()
        results = []
        
        # Ejecutar procesamiento paralelo
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # Enviar todas las tareas
            future_to_scene = {
                executor.submit(self._process_single_scene, scene, idx): (scene, idx)
                for idx, scene in enumerate(scenes)
            }
            
            # Recopilar resultados conforme se completan
            for future in as_completed(future_to_scene):
                scene, scene_idx = future_to_scene[future]
                try:
                    result = future.result()
                    results.append(result)
                    
                    # Mostrar progreso
                    status = "✅" if result.success else "❌"
                    print(f"{status} Escena {scene_idx + 1}/{len(scenes)} completada "
                          f"({result.scene_type}) - {result.processing_time:.2f}s")
                    
                except Exception as e:
                    # Crear resultado de error para escenas que fallaron completamente
                    error_result = SceneResult(
                        scene_index=scene_idx,
                        scene_type=scene.get('type', 'unknown'),
                        success=False,
                        error_message=f"Error crítico: {str(e)}"
                    )
                    results.append(error_result)
                    print(f"❌ Error crítico en escena {scene_idx + 1}: {str(e)}")
        
        # Ordenar resultados por índice de escena
        results.sort(key=lambda x: x.scene_index)
        
        total_time = time.time() - start_time
        successful_scenes = sum(1 for r in results if r.success)
        
        print(f"\n📊 Procesamiento completado:")
        print(f"   ⏱️  Tiempo total: {total_time:.2f}s")
        print(f"   ✅ Escenas exitosas: {successful_scenes}/{len(scenes)}")
        print(f"   ❌ Escenas fallidas: {len(scenes) - successful_scenes}/{len(scenes)}")
        
        self.results = results
        return results
    
    def save_results(self, output_path: str) -> None:
        """
        Guarda los resultados del procesamiento en un archivo JSON
        
        Args:
            output_path: Ruta del archivo donde guardar los resultados
        """
        try:
            results_data = {
                'timestamp': datetime.now().isoformat(),
                'config': asdict(self.config),
                'total_scenes': len(self.results),
                'successful_scenes': sum(1 for r in self.results if r.success),
                'results': [asdict(result) for result in self.results]
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results_data, f, indent=2, ensure_ascii=False)
            
            print(f"💾 Resultados guardados en: {output_path}")
            
        except Exception as e:
            print(f"❌ Error guardando resultados: {str(e)}")
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Genera un resumen del procesamiento
        
        Returns:
            Diccionario con estadísticas del procesamiento
        """
        if not self.results:
            return {"error": "No hay resultados disponibles"}
        
        successful_results = [r for r in self.results if r.success]
        failed_results = [r for r in self.results if not r.success]
        
        # Agrupar por tipo de escena
        by_type = {}
        for result in self.results:
            scene_type = result.scene_type
            if scene_type not in by_type:
                by_type[scene_type] = {'total': 0, 'successful': 0, 'failed': 0}
            
            by_type[scene_type]['total'] += 1
            if result.success:
                by_type[scene_type]['successful'] += 1
            else:
                by_type[scene_type]['failed'] += 1
        
        return {
            'total_scenes': len(self.results),
            'successful_scenes': len(successful_results),
            'failed_scenes': len(failed_results),
            'success_rate': len(successful_results) / len(self.results) * 100,
            'total_processing_time': sum(r.processing_time for r in self.results),
            'average_processing_time': sum(r.processing_time for r in self.results) / len(self.results),
            'by_scene_type': by_type,
            'errors': [{'scene_index': r.scene_index, 'error': r.error_message} 
                      for r in failed_results if r.error_message]
        }


def process_script_scenes(
    script_path: str, 
    config: Optional[ProcessingConfig] = None
) -> Tuple[List[SceneResult], Dict[str, Any]]:
    """
    Función de conveniencia para procesar escenas desde un archivo JSON
    
    Args:
        script_path: Ruta al archivo JSON con el guión
        config: Configuración opcional (usa valores por defecto si no se proporciona)
        
    Returns:
        Tupla con (resultados, resumen)
    """
    # Usar configuración por defecto si no se proporciona
    if config is None:
        config = ProcessingConfig()
    
    # Cargar escenas desde archivo
    try:
        with open(script_path, 'r', encoding='utf-8') as f:
            scenes = json.load(f)
    except Exception as e:
        raise ValueError(f"Error cargando archivo de guión: {str(e)}")
    
    # Crear procesador y procesar escenas
    processor = SceneProcessor(config)
    results = processor.process_scenes(scenes)
    summary = processor.get_summary()
    
    # Guardar resultados
    results_path = os.path.join(config.output_directory, "processing_results.json")
    processor.save_results(results_path)
    
    return results, summary


if __name__ == "__main__":
    # Ejemplo de uso con el archivo guion_simple_result.json
    print("🎓 Procesador de Escenas Paralelo - Edu Video Generator")
    print("=" * 60)
    
    # Configuración personalizada
    config = ProcessingConfig(
        max_workers=3,
        avatar_image_url="https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
        voice_id="default",
        video_quality="high",
        presentation_theme="default",
        output_directory="./scene_processing_output"
    )
    
    # Procesar escenas
    try:
        results, summary = process_script_scenes("guion_simple_result.json", config)
        
        print("\n📈 Resumen del procesamiento:")
        print(f"   🎬 Total de escenas: {summary['total_scenes']}")
        print(f"   ✅ Exitosas: {summary['successful_scenes']}")
        print(f"   ❌ Fallidas: {summary['failed_scenes']}")
        print(f"   📊 Tasa de éxito: {summary['success_rate']:.1f}%")
        print(f"   ⏱️  Tiempo promedio: {summary['average_processing_time']:.2f}s por escena")
        
        print("\n📋 Por tipo de escena:")
        for scene_type, stats in summary['by_scene_type'].items():
            print(f"   {scene_type}: {stats['successful']}/{stats['total']} exitosas")
        
        if summary['errors']:
            print("\n⚠️  Errores encontrados:")
            for error in summary['errors'][:3]:  # Mostrar solo los primeros 3
                print(f"   Escena {error['scene_index'] + 1}: {error['error']}")
        
        print(f"\n🎉 ¡Procesamiento completado! Revisa la carpeta: {config.output_directory}")
        
    except Exception as e:
        print(f"❌ Error durante el procesamiento: {str(e)}")
        sys.exit(1)
