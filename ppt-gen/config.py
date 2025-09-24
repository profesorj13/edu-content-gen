#!/usr/bin/env python3
"""
Configuración para el generador de presentaciones MARP
Personaliza los ajustes predeterminados del generador
"""

# Configuración de temas MARP
MARP_THEMES = {
    "default": {
        "name": "default",
        "description": "Tema estándar limpio y profesional"
    },
    "gaia": {
        "name": "gaia", 
        "description": "Tema moderno con colores vibrantes"
    },
    "uncover": {
        "name": "uncover",
        "description": "Tema minimalista para presentaciones profesionales"
    }
}

# Configuración predeterminada del generador
DEFAULT_CONFIG = {
    "theme": "default",
    "paginate": True,
    "image_density": 150,  # DPI para conversión PDF a imágenes
    "output_format": "png",  # Formato de imágenes de salida
}

# Plantillas de diapositivas personalizadas
SLIDE_TEMPLATES = {
    "index": {
        "header": "# {title}\n\n",
        "item_format": "- {item}",
        "footer": ""
    },
    "text_image": {
        "header": "# {title}\n\n",
        "with_image": "<!-- _class: lead -->\n\n![bg right:40%]({image_path})\n\n{content}",
        "without_image": "{content}",
        "footer": ""
    },
    "image_only": {
        "header": "# {title}\n\n",
        "with_image": "![bg fit]({image_path})\n\n<!-- {description} -->",
        "without_image": "{content}",
        "footer": ""
    }
}

# Configuración de exportación
EXPORT_CONFIG = {
    "pdf": {
        "enabled": True,
        "options": ["--pdf"]
    },
    "images": {
        "enabled": True,
        "format": "png",
        "density": 150,
        "quality": 90
    },
    "html": {
        "enabled": False,  # Para futuras extensiones
        "options": ["--html"]
    }
}

# Configuración de directorios
DIRECTORY_CONFIG = {
    "output_base": "./output",
    "images_subdir": "images",
    "temp_dir": "./temp"
}

# Mensajes de la aplicación en español
MESSAGES = {
    "generating_markdown": "Generando archivo markdown...",
    "converting_pdf": "Convirtiendo a PDF...",
    "extracting_images": "Extrayendo imágenes...",
    "success": "Presentación generada exitosamente",
    "error_marp_missing": "Error: marp-cli no está instalado. Instálalo con: npm install -g @marp-team/marp-cli",
    "error_imagemagick_missing": "Error: ImageMagick no está instalado. Instálalo según tu sistema operativo.",
    "error_pdf_conversion": "Error al generar PDF",
    "error_image_extraction": "Error al extraer imágenes",
    "dependencies_check": "Estado de dependencias:",
    "marp_installed": "MARP CLI",
    "imagemagick_installed": "ImageMagick"
}

# Validación de tipos de diapositiva
VALID_SLIDE_TYPES = ["index", "text_image", "image_only"]

# Extensiones de archivo soportadas para imágenes
SUPPORTED_IMAGE_FORMATS = [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"]

# Configuración de logging (para futuras extensiones)
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": None  # None para output a consola, o ruta de archivo para log a archivo
}


def get_theme_config(theme_name: str) -> dict:
    """
    Obtiene la configuración de un tema específico
    
    Args:
        theme_name: Nombre del tema
        
    Returns:
        Diccionario con configuración del tema
    """
    return MARP_THEMES.get(theme_name, MARP_THEMES["default"])


def get_slide_template(slide_type: str) -> dict:
    """
    Obtiene la plantilla para un tipo de diapositiva
    
    Args:
        slide_type: Tipo de diapositiva
        
    Returns:
        Diccionario con plantilla de la diapositiva
    """
    return SLIDE_TEMPLATES.get(slide_type, SLIDE_TEMPLATES["text_image"])


def validate_slide_type(slide_type: str) -> bool:
    """
    Valida si un tipo de diapositiva es válido
    
    Args:
        slide_type: Tipo de diapositiva a validar
        
    Returns:
        True si es válido, False en caso contrario
    """
    return slide_type in VALID_SLIDE_TYPES


def is_supported_image_format(file_path: str) -> bool:
    """
    Verifica si un formato de imagen está soportado
    
    Args:
        file_path: Ruta del archivo de imagen
        
    Returns:
        True si el formato está soportado, False en caso contrario
    """
    if not file_path:
        return False
        
    from pathlib import Path
    suffix = Path(file_path).suffix.lower()
    return suffix in SUPPORTED_IMAGE_FORMATS


# Configuración personalizada para diferentes casos de uso
PRESET_CONFIGS = {
    "educational": {
        "theme": "default",
        "paginate": True,
        "image_density": 200,
        "description": "Configuración optimizada para contenido educativo"
    },
    "business": {
        "theme": "uncover", 
        "paginate": True,
        "image_density": 150,
        "description": "Configuración para presentaciones de negocios"
    },
    "creative": {
        "theme": "gaia",
        "paginate": False,
        "image_density": 200,
        "description": "Configuración para presentaciones creativas"
    }
}


def get_preset_config(preset_name: str) -> dict:
    """
    Obtiene una configuración predefinida
    
    Args:
        preset_name: Nombre del preset
        
    Returns:
        Diccionario con configuración del preset
    """
    return PRESET_CONFIGS.get(preset_name, DEFAULT_CONFIG)

