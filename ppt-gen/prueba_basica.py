#!/usr/bin/env python3
"""
Prueba básica del generador de presentaciones MARP
"""

from marp_generator import MarpPresentationGenerator

def prueba_basica():
    print("🎬 Generando presentación básica de prueba...")
    
    # Crear el generador
    generator = MarpPresentationGenerator(theme="gaia", paginate=True)
    
    # Diapositiva 1: Índice
    generator.add_index_slide(
        "Prueba Básica MARP",
        [
            "Primera diapositiva",
            "Segunda diapositiva", 
            "Tercera diapositiva"
        ]
    )
    
    # Diapositiva 2: Contenido
    generator.add_text_image_slide(
        "Contenido de Prueba",
        """## Esta es una prueba

✅ **Funciona correctamente**
- El generador está operativo
- MARP CLI está instalado
- PDF se genera sin problemas

🚀 **Características:**
- Formato 16:9
- Tema Gaia
- Paginación activada"""
    )
    
    # Diapositiva 3: Final
    generator.add_text_image_slide(
        "¡Éxito!",
        """# 🎉 Prueba Completada

La presentación se generó correctamente.

**Archivos creados:**
- Markdown (.md)
- PDF (.pdf) 
- Imágenes (si ImageMagick está disponible)

---

*Generador MARP funcionando* ✨"""
    )
    
    # Generar la presentación
    result = generator.generate_complete_presentation(
        output_dir="./output/prueba_basica",
        presentation_name="test"
    )
    
    return result

if __name__ == "__main__":
    result = prueba_basica()
    
    if result["success"]:
        print("✅ ¡Prueba básica exitosa!")
        print(f"📁 Archivos en: ./output/prueba_basica/")
        print(f"📄 Markdown: {result['markdown_path']}")
        print(f"📊 PDF: {result['pdf_path']}")
    else:
        print("❌ Error en la prueba básica")
