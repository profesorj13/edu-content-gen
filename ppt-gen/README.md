# Generador de Presentaciones MARP

Un programa en Python para generar presentaciones usando MARP (Markdown Presentation Ecosystem) con soporte para 3 tipos de diapositivas diferentes.

## Características

- **3 tipos de diapositivas:**
  - **Índice**: Para mostrar listas de contenidos o puntos principales
  - **Texto + Imagen**: Combina contenido textual con imágenes opcionales
  - **Solo Imagen/Esquema**: Para diagramas, gráficos o imágenes explicativas

- **Generación completa:** Markdown → PDF → Imágenes individuales
- **Fácil integración:** Diseñado para ser usado por sistemas externos
- **Temas personalizables:** Soporte para temas de MARP (default, gaia, uncover)

## Requisitos del Sistema

### Dependencias Externas

1. **Node.js y MARP CLI:**
   ```bash
   npm install -g @marp-team/marp-cli
   ```

2. **ImageMagick:**
   - **macOS:** `brew install imagemagick`
   - **Ubuntu/Debian:** `sudo apt-get install imagemagick`
   - **Windows:** Descargar desde [imagemagick.org](https://imagemagick.org/script/download.php#windows)

### Python
- Python 3.6 o superior
- No requiere dependencias adicionales de Python (usa solo la biblioteca estándar)

## Instalación

### 🚀 Instalación Rápida

```bash
# Opción 1: Usar script automático (Recomendado)
chmod +x install_dependencies.sh
./install_dependencies.sh

# Opción 2: Con Docker (Más fácil para compartir)
docker-compose up -d
docker-compose exec marp-generator bash

# Opción 3: Manual (ver INSTALACION.md para detalles)
```

### 📋 Instalación Completa

Para instrucciones detalladas por sistema operativo, consulta: **[INSTALACION.md](INSTALACION.md)**

## Uso Básico

### Ejemplo Simple

```python
from marp_generator import MarpPresentationGenerator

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

# Agregar diapositiva solo con imagen
generator.add_image_slide(
    "Diagrama del Proceso",
    image_path="./diagrama.png",
    description="Descripción del diagrama"
)

# Generar presentación completa
result = generator.generate_complete_presentation(
    output_dir="./mi_presentacion",
    presentation_name="ejemplo"
)

if result["success"]:
    print("¡Presentación generada exitosamente!")
```

### Uso Programático (Para Sistemas Externos)

```python
# Datos que vendrían de tu sistema externo
slides_data = [
    {
        "tipo": "index",
        "titulo": "Agenda",
        "contenido": ["Tema 1", "Tema 2", "Tema 3"]
    },
    {
        "tipo": "text_image",
        "titulo": "Desarrollo del Tema",
        "contenido": "Contenido explicativo...",
        "imagen": "./imagen.png"
    },
    {
        "tipo": "image_only",
        "titulo": "Esquema Visual",
        "contenido": "Descripción",
        "imagen": "./esquema.png"
    }
]

generator = MarpPresentationGenerator()

for slide in slides_data:
    if slide["tipo"] == "index":
        generator.add_index_slide(slide["titulo"], slide["contenido"])
    elif slide["tipo"] == "text_image":
        generator.add_text_image_slide(
            slide["titulo"], 
            slide["contenido"], 
            slide.get("imagen")
        )
    elif slide["tipo"] == "image_only":
        generator.add_image_slide(
            slide["titulo"], 
            slide["imagen"], 
            slide.get("contenido", "")
        )

# Generar presentación
result = generator.generate_complete_presentation("./output", "presentacion")
```

## Estructura de Archivos Generados

```
output/
├── presentacion.md      # Archivo Markdown de MARP
├── presentacion.pdf     # PDF generado
└── images/              # Imágenes individuales
    ├── slide-00.png
    ├── slide-01.png
    └── slide-02.png
```

## API de la Clase MarpPresentationGenerator

### Constructor
```python
MarpPresentationGenerator(theme="default", paginate=True)
```
- `theme`: Tema de MARP (default, gaia, uncover)
- `paginate`: Si incluir numeración de páginas

### Métodos Principales

#### `add_index_slide(title, items)`
Agrega una diapositiva de índice.
- `title`: Título de la diapositiva
- `items`: Lista de elementos para mostrar

#### `add_text_image_slide(title, text, image_path=None)`
Agrega una diapositiva con texto e imagen opcional.
- `title`: Título de la diapositiva
- `text`: Contenido de texto (puede incluir Markdown)
- `image_path`: Ruta a la imagen (opcional)

#### `add_image_slide(title, image_path, description="")`
Agrega una diapositiva centrada en imagen.
- `title`: Título de la diapositiva
- `image_path`: Ruta a la imagen
- `description`: Descripción opcional

#### `generate_complete_presentation(output_dir, presentation_name)`
Genera la presentación completa (markdown, PDF e imágenes).
- `output_dir`: Directorio de salida
- `presentation_name`: Nombre base para los archivos

Retorna un diccionario con:
```python
{
    "markdown_path": "ruta/al/archivo.md",
    "pdf_path": "ruta/al/archivo.pdf", 
    "images_dir": "ruta/al/directorio/imagenes",
    "image_files": ["lista", "de", "archivos.png"],
    "success": True/False
}
```

## Ejemplos

### 🎯 Ejemplo Rápido
```bash
python3 ejemplo_completo.py
```

### 📚 Ejemplos Disponibles
- `ejemplo_completo.py` - Presentación educativa completa
- Ejemplos en el código - Ver sección "Uso Básico" arriba
- Tests en `test_output/` - Resultados de pruebas del sistema

## 🚀 Compartir Tu Proyecto

### Para Otros Desarrolladores:
1. **Con Docker** (Recomendado):
   - Incluye `Dockerfile` y `docker-compose.yml`
   - Solo necesitan: `docker-compose up -d`

2. **Con Script de Instalación**:
   - Incluye `install_dependencies.sh`
   - Solo necesitan: `./install_dependencies.sh`

3. **Manual**: 
   - Proporciona `INSTALACION.md` con guía completa

### Para Usuarios Finales:
- Usa Docker para máxima compatibilidad
- Proporciona ejecutables o instaladores
- Incluye documentación clara

## Verificación de Dependencias

El programa incluye una función para verificar que las dependencias estén instaladas:

```python
from marp_generator import check_dependencies

deps = check_dependencies()
print(f"MARP CLI: {'✓' if deps['marp'] else '✗'}")
print(f"ImageMagick: {'✓' if deps['imagemagick'] else '✗'}")
```

## Temas Disponibles

MARP incluye varios temas predefinidos:
- `default`: Tema estándar limpio
- `gaia`: Tema moderno con colores vibrantes
- `uncover`: Tema minimalista para presentaciones profesionales

## Integración con Sistemas Externos

Este generador está diseñado para ser usado por sistemas más amplios. El flujo típico sería:

1. Tu sistema externo prepara los datos de las diapositivas
2. Llama a los métodos `add_*_slide()` según el tipo
3. Ejecuta `generate_complete_presentation()`
4. Obtiene las rutas de los archivos generados para uso posterior

## Solución de Problemas

### Error: "marp-cli no está instalado"
```bash
npm install -g @marp-team/marp-cli
```

### Error: "ImageMagick no está instalado"
- macOS: `brew install imagemagick`
- Linux: `sudo apt-get install imagemagick`

### Las imágenes no se muestran correctamente
- Verifica que las rutas de las imágenes sean correctas
- Usa rutas absolutas o relativas al archivo markdown generado
- Asegúrate de que los formatos de imagen sean compatibles (PNG, JPG, SVG)

## Contribuciones

Este es un proyecto base que puede extenderse según las necesidades específicas de tu sistema más amplio.

