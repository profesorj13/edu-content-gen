# Generador de Contenido Educativo 🎓

Un sistema completo en Python para generar contenido educativo de alta calidad usando inteligencia artificial.

## 🚀 Funcionalidades Principales

### 1. 📝 Curador de Contenido
- Limpia y estructura texto educativo usando GPT-5 (Azure OpenAI)
- Múltiples modos de procesamiento (one-step, two-meta, baseline)
- Categorización automática de fragmentos educativos
- Estructuración jerárquica en markdown

### 2. 🎵 Generador de Audio
- Síntesis de voz de alta calidad con ElevenLabs
- Múltiples voces especializadas en educación
- Procesamiento en lote para múltiples textos
- Almacenamiento automático en Google Cloud Storage

### 3. 🎬 Generador de Videos
- Videos con AI Avatar usando fal.ai
- Integración completa con generador de audio
- Procesamiento paralelo para múltiples videos
- Soporte para diferentes calidades de video

### 4. 📊 Generador de Presentaciones
- Presentaciones Marp desde markdown educativo
- 3 tipos de diapositivas: índice, texto+imagen, solo imagen
- Múltiples temas (default, gaia, uncover)
- Exportación automática a PDF e imágenes individuales
- Diseño responsive para diferentes dispositivos

## 📦 Instalación

### Prerrequisitos
- Python 3.8 o superior
- Node.js y npm (para presentaciones)
- ImageMagick (para conversión PDF a imágenes)
- Cuentas activas en:
  - Azure OpenAI (GPT-5)
  - ElevenLabs
  - fal.ai
  - Google Cloud Platform (opcional)

### Instalación de dependencias

#### Dependencias Python
```bash
pip install -r requirements.txt
```

#### Dependencias del sistema para presentaciones
```bash
# Instalar Node.js y MARP CLI
npm install -g @marp-team/marp-cli

# Instalar ImageMagick
# macOS:
brew install imagemagick

# Ubuntu/Debian:
sudo apt-get install imagemagick

# Windows: Descargar desde https://imagemagick.org/script/download.php#windows
```

### Configuración de variables de entorno
Crea un archivo `.env` en la raíz del proyecto:

```env
# Azure OpenAI (para curador de contenido)
AZURE_OPENAI_API_KEY_5=tu_api_key_azure
AZURE_OPENAI_ENDPOINT_5=https://tu-endpoint.openai.azure.com/
AZURE_OPENAI_API_VERSION_5=2024-02-15-preview
AZURE_OPENAI_DEPLOYMENT_5_MINI=tu-deployment-gpt5-mini
AZURE_OPENAI_DEPLOYMENT_5_NANO=tu-deployment-gpt5-nano

# ElevenLabs (para audio)
ELEVENLABS_API_KEY=tu_api_key_elevenlabs

# fal.ai (para videos)
FAL_KEY=tu_api_key_fal
```

## 🎯 Uso Rápido

### Interfaz Principal
```bash
# Ver todas las opciones disponibles
python main.py --help

# Curar contenido educativo
python main.py curar --input mi_texto.txt --mode one-step

# Generar audio individual
python main.py audio --texto "Hola estudiantes, bienvenidos a la clase" --voz profesora_femenina

# Generar video individual
python main.py video --imagen "https://example.com/avatar.jpg" --texto "Script educativo"

# Generar presentación
python main.py presentacion --input contenido.md --tema default --output ./output
```

### Uso Programático

#### Curador de Contenido
```python
from curador import curar_contenido

resultado = curar_contenido(
    input_file="mi_clase.txt",
    mode="one-step",
    model_type="mini"
)

if resultado["exito"]:
    print("Contenido curado:", resultado["contenido"])
```

#### Generador de Audio
```python
from audio_generator import generar_audio_simple

resultado = generar_audio_simple(
    texto="Bienvenidos a la lección de hoy",
    voz="profesora_femenina",
    calidad="high"
)

if resultado["exito"]:
    print("Audio generado:", resultado["ruta_local"])
```

#### Generador de Videos
```python
from video_avatar_gen import generar_video_avatar

resultado = generar_video_avatar(
    image_url="https://example.com/avatar.jpg",
    texto="Script del video educativo",
    calidad="high"
)

if resultado["exito"]:
    print("Video generado:", resultado["video_url"])
```

#### Generador de Presentaciones
```python
from ppt_gen.marp_generator import MarpPresentationGenerator

# Crear el generador
generator = MarpPresentationGenerator(theme="default", paginate=True)

# Agregar diapositiva de índice
generator.add_index_slide(
    "Contenidos del Curso",
    ["Introducción", "Desarrollo", "Conclusiones"]
)

# Agregar diapositiva con texto e imagen
generator.add_text_image_slide(
    "Conceptos Importantes",
    "- Punto 1\n- Punto 2\n- Punto 3",
    image_path="./mi_imagen.png"  # Opcional
)

# Generar presentación completa
resultado = generator.generate_complete_presentation(
    output_dir="./mi_presentacion",
    presentation_name="ejemplo"
)

if resultado["success"]:
    print("Presentación generada:", resultado["pdf_path"])
```

## 📁 Estructura del Proyecto

```
Edu-video-gen/
├── main.py                 # Interfaz principal unificada
├── curador.py             # Curador de contenido (GPT-5)
├── audio_generator.py     # Generador de audio (ElevenLabs)
├── video_generator.py     # Generador de videos (core)
├── video_avatar_gen.py    # Interfaz simplificada para videos
├── config.yaml           # Configuración centralizada
├── requirements.txt      # Dependencias de Python
├── gcp-creds.json        # Credenciales de Google Cloud (opcional)
└── ppt-gen/              # Generador de presentaciones
    ├── marp_generator.py     # Generador principal MARP
    ├── reveal_generator.py   # Generador Reveal.js
    ├── themes/               # Temas personalizados
    ├── ejemplo_completo.py   # Ejemplos de uso
    └── install_dependencies.sh # Instalador de dependencias
```

## ⚙️ Configuración Avanzada

### Archivo config.yaml
El archivo `config.yaml` permite configurar todos los aspectos del sistema:

```yaml
# Configuración de ElevenLabs
elevenlabs:
  api_key: "${ELEVENLABS_API_KEY}"
  base_url: "https://api.elevenlabs.io/v1"
  default_voice: "EXAVITQu4vr4xnSDxMaL"

# Configuración de Google Cloud Storage
gcs:
  credentials_file: "gcp-creds.json"
  bucket_name: "mi-bucket-educativo"
  audio_prefix: "audios/"

# Voces disponibles
voices:
  educational:
    profesor_masculino: "pNInz6obpgDQGcFmaJgB"
    profesora_femenina: "21m00Tcm4TlvDq8ikWAM"
    narrador_masculino: "ErXwobaYiN019PkySvjV"
    narradora_femenina: "EXAVITQu4vr4xnSDxMaL"
```

### Procesamiento en Lote

#### Audio en Lote
Crea un archivo `audios.json`:
```json
[
  {
    "texto": "Lección 1: Introducción",
    "voz": "profesora_femenina"
  },
  {
    "texto": "Lección 2: Conceptos básicos",
    "voz": "profesor_masculino"
  }
]
```

Ejecuta:
```bash
python main.py audio --lote audios.json
```

#### Videos en Lote
Crea un archivo `videos.json`:
```json
[
  {
    "image_url": "https://example.com/avatar1.jpg",
    "texto": "Lección 1: Introducción a Python",
    "calidad": "high",
    "voz": "profesora_femenina"
  },
  {
    "image_url": "https://example.com/avatar2.jpg", 
    "texto": "Lección 2: Variables y tipos de datos",
    "calidad": "medium",
    "voz": "profesor_masculino"
  }
]
```

Ejecuta:
```bash
python main.py video --lote videos.json --workers 3
```

## 🎤 Voces Disponibles

### Voces Educativas Especializadas
- `profesora_femenina` - Voz femenina profesional ideal para educación
- `profesor_masculino` - Voz masculina profesional para explicaciones
- `narradora_femenina` - Voz femenina suave para narración
- `narrador_masculino` - Voz masculina cálida para storytelling

### Listar todas las voces
```bash
python main.py listar-voces
```

## 📊 Temas de Presentaciones

### Temas Disponibles
- `default` - Tema estándar limpio y profesional
- `gaia` - Tema moderno con colores vibrantes
- `uncover` - Tema minimalista para presentaciones profesionales

### Tipos de Diapositivas
- **Índice**: Para mostrar listas de contenidos o puntos principales
- **Texto + Imagen**: Combina contenido textual con imágenes opcionales
- **Solo Imagen/Esquema**: Para diagramas, gráficos o imágenes explicativas

## 🔧 Modos de Curación de Contenido

### One-Step (Recomendado)
Procesa todo el contenido en una sola llamada a la API:
```bash
python main.py curar --input texto.txt --mode one-step
```

### Two-Meta
Procesamiento en dos pasos con metadata estructurada:
```bash
python main.py curar --input texto.txt --mode two-meta
```

### Baseline
Procesamiento clásico en 3 pasos (limpieza, categorización, estructuración):
```bash
python main.py curar --input texto.txt --mode baseline
```

## 📊 Calidades de Video y Audio

### Audio
- `high` - 44.1kHz, 128kbps (mejor calidad)
- `medium` - 22.05kHz, 64kbps (balance)
- `low` - 16kHz, 32kbps (menor tamaño)

### Video
- `high` - 1080p, 30fps (mejor calidad)
- `medium` - 720p, 24fps (balance)
- `low` - 480p, 24fps (menor tamaño)

## 🚨 Solución de Problemas

### Error: Variables de entorno faltantes
Asegúrate de tener configurado el archivo `.env` con todas las API keys necesarias.

### Error: Archivo no encontrado
Verifica que las rutas de archivos sean correctas y que los archivos existan.

### Error de conexión con APIs
- Verifica que las API keys sean válidas
- Revisa que tengas créditos suficientes en las plataformas
- Comprueba tu conexión a internet

### Error con Google Cloud Storage
- Asegúrate de tener el archivo `gcp-creds.json` configurado
- Verifica que el bucket exista y tengas permisos

## 📝 Ejemplos Completos

### Flujo Completo: De Texto a Video
```bash
# 1. Curar contenido
python main.py curar --input clase_original.txt --mode one-step

# 2. Generar audio
python main.py audio --texto "Contenido curado aquí" --voz profesora_femenina

# 3. Generar video
python main.py video --imagen "https://example.com/avatar.jpg" --texto "Contenido curado aquí"

# 4. Generar presentación (opcional)
python main.py presentacion --input results/curated_content_one-step_mini.md --tema default --output ./presentaciones
```

### Procesamiento Masivo
```python
# Script para procesar múltiples clases
import json
from curador import curar_contenido
from video_avatar_gen import generar_videos_paralelos

# 1. Curar múltiples archivos
archivos = ["clase1.txt", "clase2.txt", "clase3.txt"]
contenidos_curados = []

for archivo in archivos:
    resultado = curar_contenido(input_file=archivo, mode="one-step")
    if resultado["exito"]:
        contenidos_curados.append(resultado["contenido"])

# 2. Generar videos en paralelo
videos_config = [
    {
        "image_url": "https://example.com/avatar.jpg",
        "texto": contenido,
        "calidad": "high"
    }
    for contenido in contenidos_curados
]

resultados = generar_videos_paralelos(videos_config, max_workers=3)
print(f"Videos generados: {sum(1 for r in resultados if r['exito'])}/{len(resultados)}")
```

## 🤝 Contribuciones

Este proyecto está diseñado para ser extensible. Para agregar nuevas funcionalidades:

1. Crea nuevos módulos siguiendo la estructura existente
2. Añade las dependencias necesarias a `requirements.txt`
3. Integra con `main.py` para acceso unificado
4. Actualiza la documentación

## 📄 Licencia

Este proyecto es de uso educativo. Consulta las licencias de las APIs utilizadas:
- Azure OpenAI
- ElevenLabs
- fal.ai

---

**¡Feliz creación de contenido educativo! 🎓✨**
