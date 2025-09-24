# Procesador de Escenas Paralelo

## 📋 Descripción

El **Procesador de Escenas Paralelo** es un sistema que permite generar contenido educativo en paralelo para diferentes tipos de escenas de un guión, optimizando el tiempo de procesamiento y utilizando los módulos especializados según el tipo de contenido.

## 🎯 Funcionalidades

### Tipos de Escenas Soportadas

| Tipo de Escena | Módulo Utilizado | Descripción |
|----------------|------------------|-------------|
| `intro` | `video_avatar_gen.py` | Videos con avatar para introducción |
| `cierre` | `video_avatar_gen.py` | Videos con avatar para cierre |
| `indice` | `ppt-gen` | Presentaciones con lista de contenidos |
| `desarrollo` | `ppt-gen` | Presentaciones con contenido educativo |
| `imagen` | `ppt-gen` | Presentaciones con imágenes y descripciones |

### Características Principales

- ✅ **Procesamiento Paralelo**: Múltiples escenas procesadas simultáneamente
- ✅ **Manejo de Errores Robusto**: Continúa procesando aunque fallen escenas individuales
- ✅ **Agregación de Resultados**: Recopila todos los resultados en formato estructurado
- ✅ **Configuración Flexible**: Personalizable según necesidades
- ✅ **Monitoreo de Progreso**: Feedback en tiempo real del procesamiento

## 🚀 Instalación y Configuración

### Dependencias

```bash
# Dependencias Python (ya incluidas en requirements.txt)
pip install -r requirements.txt

# Dependencias del sistema para ppt-gen
npm install -g @marp-team/marp-cli
brew install imagemagick  # macOS
# apt-get install imagemagick  # Linux
```

### Variables de Entorno

```bash
# Para generación de videos con avatar
export FAL_KEY="tu_clave_fal_ai"
export ELEVENLABS_API_KEY="tu_clave_elevenlabs"  # opcional

# Para Google Cloud Storage (opcional)
export GOOGLE_APPLICATION_CREDENTIALS="path/to/gcp-creds.json"
```

## 📖 Uso Básico

### 1. Uso Simple con Función de Conveniencia

```python
from scene_processor import process_script_scenes, ProcessingConfig

# Configuración básica
config = ProcessingConfig(
    max_workers=3,
    video_quality="high",
    output_directory="./mi_contenido"
)

# Procesar todas las escenas
results, summary = process_script_scenes("guion_simple_result.json", config)

print(f"Procesadas {summary['successful_scenes']}/{summary['total_scenes']} escenas")
```

### 2. Uso Avanzado con Control Granular

```python
import json
from scene_processor import SceneProcessor, ProcessingConfig

# Cargar escenas
with open("guion_simple_result.json", 'r') as f:
    scenes = json.load(f)

# Configuración personalizada
config = ProcessingConfig(
    max_workers=2,
    avatar_image_url="https://mi-avatar.jpg",
    voice_id="es-ES-Standard-A",
    video_quality="medium",
    presentation_theme="gaia"
)

# Crear procesador
processor = SceneProcessor(config)

# Procesar escenas
results = processor.process_scenes(scenes)

# Obtener resumen
summary = processor.get_summary()

# Guardar resultados
processor.save_results("./resultados.json")
```

## ⚙️ Configuración

### Clase ProcessingConfig

```python
@dataclass
class ProcessingConfig:
    max_workers: int = 3                    # Número de procesos paralelos
    avatar_image_url: str = "..."           # URL de imagen para avatar
    voice_id: str = "default"               # ID de voz para TTS
    video_quality: str = "high"             # Calidad: high/medium/low
    presentation_theme: str = "default"     # Tema MARP: default/gaia/uncover
    output_directory: str = "./scene_output" # Directorio de salida
    temp_directory: Optional[str] = None    # Directorio temporal
```

### Parámetros Recomendados

| Escenario | max_workers | video_quality | Tiempo Estimado |
|-----------|-------------|---------------|-----------------|
| **Desarrollo/Pruebas** | 2 | medium | ~15s por escena |
| **Producción Rápida** | 3 | medium | ~10s por escena |
| **Producción Calidad** | 2 | high | ~25s por escena |
| **Recursos Limitados** | 1 | low | ~8s por escena |

## 📊 Estructura de Resultados

### SceneResult

```python
@dataclass
class SceneResult:
    scene_index: int                    # Índice de la escena (0-based)
    scene_type: str                     # Tipo: intro/cierre/indice/desarrollo/imagen
    success: bool                       # Si el procesamiento fue exitoso
    content_url: Optional[str]          # URL/path del contenido generado
    thumbnail_url: Optional[str]        # URL/path de la miniatura
    processing_time: float              # Tiempo de procesamiento en segundos
    error_message: Optional[str]        # Mensaje de error si falló
    metadata: Dict[str, Any]            # Metadatos adicionales
```

### Ejemplo de Resultado

```json
{
  "scene_index": 0,
  "scene_type": "intro",
  "success": true,
  "content_url": "https://fal.media/files/video_123.mp4",
  "thumbnail_url": null,
  "processing_time": 23.45,
  "error_message": null,
  "metadata": {
    "audio_url": "https://fal.media/files/audio_123.mp3",
    "quality_score": 0.95,
    "script_length": 234
  }
}
```

## 🔧 Ejemplos de Uso

### Ejemplo 1: Procesamiento Básico

```bash
# Ejecutar el ejemplo básico
python ejemplo_scene_processor.py
```

### Ejemplo 2: Script Personalizado

```python
#!/usr/bin/env python3
from scene_processor import SceneProcessor, ProcessingConfig

def procesar_mi_guion():
    # Mi configuración personalizada
    config = ProcessingConfig(
        max_workers=4,
        avatar_image_url="https://mi-dominio.com/profesor.jpg",
        voice_id="es-MX-DaliaNeural",  # Voz mexicana
        video_quality="high",
        presentation_theme="gaia",
        output_directory="./curso_matematicas"
    )
    
    # Cargar mi guión
    import json
    with open("mi_guion_matematicas.json", 'r') as f:
        escenas = json.load(f)
    
    # Procesar
    processor = SceneProcessor(config)
    resultados = processor.process_scenes(escenas)
    
    # Mostrar estadísticas
    exitosas = sum(1 for r in resultados if r.success)
    print(f"✅ {exitosas}/{len(resultados)} escenas procesadas")
    
    # Guardar resultados
    processor.save_results("./curso_matematicas/resultados.json")

if __name__ == "__main__":
    procesar_mi_guion()
```

## 📁 Estructura de Salida

```
scene_output/
├── processing_results.json          # Resultados completos del procesamiento
├── scene_000/                       # Escena 0 (intro)
│   └── video_url_from_fal.mp4      # Video generado (URL externa)
├── scene_001/                       # Escena 1 (índice)  
│   ├── scene_001_indice.md          # Markdown de la presentación
│   ├── scene_001_indice.pdf         # PDF generado
│   └── images/                      # Imágenes extraídas del PDF
│       ├── slide-00.png
│       └── slide-01.png
└── scene_002/                       # Escena 2 (desarrollo)
    ├── scene_002_desarrollo.md
    ├── scene_002_desarrollo.pdf
    └── images/
        └── slide-00.png
```

## 🐛 Solución de Problemas

### Error: "FAL_KEY no está configurada"

```bash
export FAL_KEY="tu_clave_aqui"
# o agregar al archivo .env
echo "FAL_KEY=tu_clave_aqui" >> .env
```

### Error: "marp-cli no está instalado"

```bash
npm install -g @marp-team/marp-cli
```

### Error: "ImageMagick no está instalado"

```bash
# macOS
brew install imagemagick

# Ubuntu/Debian
sudo apt-get install imagemagick

# CentOS/RHEL
sudo yum install ImageMagick
```

### Escenas Fallan Constantemente

1. **Reducir max_workers**: Menos procesos paralelos
2. **Bajar calidad**: Usar `video_quality="medium"`
3. **Verificar conectividad**: Problemas con APIs externas
4. **Revisar logs**: Examinar mensajes de error específicos

### Procesamiento Muy Lento

1. **Aumentar max_workers**: Más paralelización (cuidado con límites de API)
2. **Usar calidad media**: `video_quality="medium"`
3. **Verificar recursos**: CPU, memoria, ancho de banda

## 📈 Monitoreo y Análisis

### Métricas Clave

- **Tasa de Éxito**: Porcentaje de escenas procesadas exitosamente
- **Tiempo Promedio**: Tiempo promedio por escena
- **Distribución por Tipo**: Rendimiento según tipo de escena
- **Errores Recurrentes**: Patrones en los fallos

### Análisis de Rendimiento

```python
# Obtener resumen detallado
summary = processor.get_summary()

print(f"Tasa de éxito: {summary['success_rate']:.1f}%")
print(f"Tiempo total: {summary['total_processing_time']:.2f}s")

# Análisis por tipo
for scene_type, stats in summary['by_scene_type'].items():
    success_rate = (stats['successful'] / stats['total']) * 100
    print(f"{scene_type}: {success_rate:.1f}% éxito")
```

## 🚀 Próximas Mejoras

- [ ] **Generación de Imágenes**: Integrar DALL-E/Midjourney para escenas tipo 'imagen'
- [ ] **Cache Inteligente**: Evitar reprocesar escenas sin cambios
- [ ] **Webhooks**: Notificaciones en tiempo real del progreso
- [ ] **Plantillas Personalizadas**: Temas y estilos personalizados para presentaciones
- [ ] **Optimización de Recursos**: Balanceador de carga dinámico
- [ ] **Integración con CMS**: Conectar con sistemas de gestión de contenido

## 📞 Soporte

Para reportar problemas o solicitar funcionalidades:

1. **Revisar logs**: Examinar mensajes de error detallados
2. **Verificar configuración**: Confirmar variables de entorno y dependencias
3. **Probar con menos workers**: Reducir paralelización para debug
4. **Documentar el error**: Incluir configuración, logs y pasos para reproducir

---

*Procesador de Escenas Paralelo - Parte del Edu Video Generator*
