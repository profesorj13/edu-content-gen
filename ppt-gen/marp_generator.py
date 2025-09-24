#!/usr/bin/env python3
"""
Generador de presentaciones usando MARP
Soporta 3 tipos de diapositivas: índice, texto+imagen, y solo imagen/esquema
"""

import os
import subprocess
import tempfile
from typing import List, Dict, Optional, Literal
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SlideContent:
    """Estructura para el contenido de una diapositiva"""
    slide_type: Literal["index", "text_image", "image_only"]
    title: str
    content: str
    image_path: Optional[str] = None
    
    
class MarpPresentationGenerator:
    """Generador de presentaciones usando MARP"""
    
    def __init__(self, theme: str = "default", paginate: bool = True, format_type: str = "16:9"):
        """
        Inicializa el generador de presentaciones
        
        Args:
            theme: Tema de MARP a usar (default, gaia, uncover, mobile)
            paginate: Si incluir numeración de páginas
            format_type: Formato de la presentación ("16:9", "4:3", "mobile")
        """
        self.theme = theme
        self.paginate = paginate
        self.format_type = format_type
        self.slides: List[SlideContent] = []
        
    def add_slide(self, slide: SlideContent) -> None:
        """Agrega una diapositiva a la presentación"""
        self.slides.append(slide)
        
    def add_index_slide(self, title: str, items: List[str]) -> None:
        """
        Agrega una diapositiva de índice
        
        Args:
            title: Título de la diapositiva
            items: Lista de elementos del índice
        """
        content = "\n".join([f"- {item}" for item in items])
        slide = SlideContent(
            slide_type="index",
            title=title,
            content=content
        )
        self.add_slide(slide)
        
    def add_text_image_slide(self, title: str, text: str, image_path: Optional[str] = None) -> None:
        """
        Agrega una diapositiva con texto e imagen
        
        Args:
            title: Título de la diapositiva
            text: Contenido de texto
            image_path: Ruta a la imagen (opcional)
        """
        slide = SlideContent(
            slide_type="text_image",
            title=title,
            content=text,
            image_path=image_path
        )
        self.add_slide(slide)
        
    def add_image_slide(self, title: str, image_path: str, description: str = "") -> None:
        """
        Agrega una diapositiva solo con imagen/esquema
        
        Args:
            title: Título de la diapositiva
            image_path: Ruta a la imagen
            description: Descripción opcional de la imagen
        """
        slide = SlideContent(
            slide_type="image_only",
            title=title,
            content=description,
            image_path=image_path
        )
        self.add_slide(slide)
        
    def _generate_slide_markdown(self, slide: SlideContent) -> str:
        """Genera el markdown para una diapositiva específica"""
        markdown = f"# {slide.title}\n\n"
        
        if slide.slide_type == "index":
            # Diapositiva de índice
            markdown += slide.content
            
        elif slide.slide_type == "text_image":
            # Diapositiva con texto e imagen
            if slide.image_path:
                # Layout de dos columnas
                markdown += "<!-- _class: lead -->\n\n"
                markdown += f"![bg right:40%]({slide.image_path})\n\n"
                markdown += slide.content
            else:
                # Solo texto
                markdown += slide.content
                
        elif slide.slide_type == "image_only":
            # Diapositiva solo con imagen
            if slide.image_path:
                markdown += f"![bg fit]({slide.image_path})\n\n"
                if slide.content:
                    markdown += f"<!-- {slide.content} -->\n"
            else:
                markdown += slide.content
                
        return markdown
        
    def generate_markdown(self) -> str:
        """Genera el contenido markdown completo de la presentación"""
        # Encabezado MARP
        if self.format_type == "mobile":
            # Para formato mobile usamos tema personalizado sin size
            header = f"""---
marp: true
theme: {self.theme}
paginate: {str(self.paginate).lower()}
---

"""
        else:
            # Para otros formatos usamos size estándar
            header = f"""---
marp: true
theme: {self.theme}
paginate: {str(self.paginate).lower()}
size: {self.format_type}
---

"""
        
        # Generar diapositivas
        slide_markdowns = []
        for slide in self.slides:
            slide_markdowns.append(self._generate_slide_markdown(slide))
            
        return header + "\n---\n\n".join(slide_markdowns)
        
    def save_markdown(self, output_path: str) -> None:
        """Guarda el markdown generado en un archivo"""
        markdown_content = self.generate_markdown()
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
            
    def generate_pdf(self, markdown_path: str, pdf_path: str) -> bool:
        """
        Convierte el archivo markdown a PDF usando marp-cli
        
        Args:
            markdown_path: Ruta del archivo markdown
            pdf_path: Ruta de salida del PDF
            
        Returns:
            True si la conversión fue exitosa, False en caso contrario
        """
        try:
            cmd = ["marp", markdown_path, "--pdf", "--output", pdf_path]
            
            # Si es formato mobile, agregar el tema personalizado
            if self.format_type == "mobile" and self.theme == "mobile":
                theme_path = os.path.join(os.path.dirname(markdown_path), "..", "..", "themes", "mobile.css")
                if os.path.exists(theme_path):
                    cmd.extend(["--theme-set", theme_path])
                else:
                    # Buscar tema en directorio actual
                    current_theme_path = os.path.join(os.path.dirname(markdown_path), "mobile.css")
                    if os.path.exists(current_theme_path):
                        cmd.extend(["--theme-set", current_theme_path])
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error al generar PDF: {e}")
            print(f"Salida de error: {e.stderr}")
            return False
        except FileNotFoundError:
            print("Error: marp-cli no está instalado. Instálalo con: npm install -g @marp-team/marp-cli")
            return False
            
    def extract_images(self, pdf_path: str, output_dir: str, density: int = 150) -> List[str]:
        """
        Extrae imágenes del PDF usando ImageMagick
        
        Args:
            pdf_path: Ruta del archivo PDF
            output_dir: Directorio de salida para las imágenes
            density: Densidad de las imágenes (DPI)
            
        Returns:
            Lista de rutas de las imágenes generadas
        """
        try:
            # Crear directorio de salida si no existe
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            
            # Patrón de nombre para las imágenes
            output_pattern = os.path.join(output_dir, "slide-%02d.png")
            
            cmd = [
                "convert",
                "-density", str(density),
                pdf_path,
                output_pattern
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            # Encontrar archivos generados
            generated_files = []
            i = 0
            while True:
                filename = os.path.join(output_dir, f"slide-{i:02d}.png")
                if os.path.exists(filename):
                    generated_files.append(filename)
                    i += 1
                else:
                    break
                    
            return generated_files
            
        except subprocess.CalledProcessError as e:
            print(f"Error al extraer imágenes: {e}")
            print(f"Salida de error: {e.stderr}")
            return []
        except FileNotFoundError:
            print("Error: ImageMagick no está instalado. Instálalo según tu sistema operativo.")
            return []
            
    def generate_complete_presentation(self, output_dir: str, presentation_name: str = "presentation") -> Dict[str, any]:
        """
        Genera la presentación completa: markdown, PDF e imágenes
        
        Args:
            output_dir: Directorio de salida
            presentation_name: Nombre base para los archivos
            
        Returns:
            Diccionario con las rutas de los archivos generados
        """
        # Crear directorio de salida
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Rutas de archivos
        markdown_path = os.path.join(output_dir, f"{presentation_name}.md")
        pdf_path = os.path.join(output_dir, f"{presentation_name}.pdf")
        images_dir = os.path.join(output_dir, "images")
        
        results = {
            "markdown_path": markdown_path,
            "pdf_path": pdf_path,
            "images_dir": images_dir,
            "image_files": [],
            "success": False
        }
        
        try:
            # 1. Generar markdown
            print("Generando archivo markdown...")
            self.save_markdown(markdown_path)
            
            # 2. Generar PDF
            print("Convirtiendo a PDF...")
            if not self.generate_pdf(markdown_path, pdf_path):
                return results
                
            # 3. Extraer imágenes
            print("Extrayendo imágenes...")
            image_files = self.extract_images(pdf_path, images_dir)
            
            results["image_files"] = image_files
            results["success"] = True
            
            print(f"Presentación generada exitosamente en: {output_dir}")
            print(f"- Markdown: {markdown_path}")
            print(f"- PDF: {pdf_path}")
            print(f"- Imágenes: {len(image_files)} archivos en {images_dir}")
            
            return results
            
        except Exception as e:
            print(f"Error durante la generación: {e}")
            return results


def check_dependencies() -> Dict[str, bool]:
    """Verifica que las dependencias necesarias estén instaladas"""
    deps = {
        "marp": False,
        "imagemagick": False
    }
    
    # Verificar marp-cli
    try:
        subprocess.run(["marp", "--version"], capture_output=True, check=True)
        deps["marp"] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
        
    # Verificar ImageMagick
    try:
        subprocess.run(["convert", "-version"], capture_output=True, check=True)
        deps["imagemagick"] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
        
    return deps


if __name__ == "__main__":
    # Verificar dependencias
    deps = check_dependencies()
    print("Estado de dependencias:")
    print(f"- MARP CLI: {'✓' if deps['marp'] else '✗'}")
    print(f"- ImageMagick: {'✓' if deps['imagemagick'] else '✗'}")
    
    if not all(deps.values()):
        print("\nPor favor instala las dependencias faltantes:")
        if not deps['marp']:
            print("- MARP CLI: npm install -g @marp-team/marp-cli")
        if not deps['imagemagick']:
            print("- ImageMagick: brew install imagemagick (macOS) o apt-get install imagemagick (Linux)")
        exit(1)
        
    # Ejemplo de uso
    generator = MarpPresentationGenerator()
    
    # Agregar diapositivas de ejemplo
    generator.add_index_slide(
        "Seguridad de contraseñas", 
        ["Usar gestores de contraseñas", "No repetir claves", "Activar 2FA"]
    )
    
    generator.add_text_image_slide(
        "Buenas prácticas",
        "- Actualizar software\n- No compartir credenciales\n- Revisar permisos de apps"
    )
    
    # Generar presentación
    result = generator.generate_complete_presentation("./output", "ejemplo")
    
    if result["success"]:
        print("\n¡Presentación generada exitosamente!")
    else:
        print("\nError al generar la presentación.")
