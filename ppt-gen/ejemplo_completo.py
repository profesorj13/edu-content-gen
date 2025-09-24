#!/usr/bin/env python3
"""
Ejemplo completo del Generador de Presentaciones MARP
Demuestra todas las funcionalidades disponibles
"""

from marp_generator import MarpPresentationGenerator, check_dependencies
import os
import shutil

def main():
    print("🎓 Ejemplo Completo - Generador de Presentaciones MARP")
    print("=" * 55)
    
    # Verificar dependencias
    print("\n🔍 Verificando dependencias...")
    deps = check_dependencies()
    print(f"MARP CLI: {'✅' if deps['marp'] else '❌'}")
    print(f"ImageMagick: {'✅' if deps['imagemagick'] else '❌'}")
    
    if not all(deps.values()):
        print("\n❌ Faltan dependencias. Consulta INSTALACION.md")
        return
    
    print("✅ Todas las dependencias están instaladas")
    
    # Preparar directorio de salida
    output_dir = "./ejemplo_output"
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"\n📁 Generando presentación en: {output_dir}")
    
    # Crear generador con tema personalizado
    generator = MarpPresentationGenerator(
        theme="default",  # Opciones: default, gaia, uncover
        paginate=True
    )
    
    # 1. Diapositiva de título/índice
    print("📝 Agregando diapositiva de índice...")
    generator.add_index_slide(
        "Curso de Python Avanzado",
        [
            "1. Introducción a las Funciones",
            "2. Programación Orientada a Objetos", 
            "3. Manejo de Excepciones",
            "4. Módulos y Paquetes",
            "5. Proyecto Final"
        ]
    )
    
    # 2. Diapositiva con texto y conceptos
    print("📝 Agregando diapositiva de contenido...")
    generator.add_text_image_slide(
        "Funciones en Python",
        """## ¿Qué son las funciones?

Las funciones son bloques de código reutilizable que realizan una tarea específica.

### Ventajas:
- **Reutilización**: Escribir una vez, usar muchas veces
- **Organización**: Código más limpio y estructurado  
- **Mantenimiento**: Más fácil de debuggear y actualizar

### Sintaxis básica:
```python
def mi_funcion(parametro):
    # Código de la función
    return resultado
```"""
    )
    
    # 3. Diapositiva con ejemplo de código
    print("📝 Agregando diapositiva de ejemplo...")
    generator.add_text_image_slide(
        "Ejemplo Práctico",
        """## Función para calcular área

```python
def calcular_area_rectangulo(ancho, alto):
    \"\"\"
    Calcula el área de un rectángulo
    
    Args:
        ancho (float): Ancho del rectángulo
        alto (float): Alto del rectángulo
    
    Returns:
        float: Área del rectángulo
    \"\"\"
    area = ancho * alto
    return area

# Uso de la función
resultado = calcular_area_rectangulo(5, 3)
print(f"El área es: {resultado}")  # Output: El área es: 15
```"""
    )
    
    # 4. Diapositiva de conceptos avanzados
    print("📝 Agregando diapositiva de conceptos avanzados...")
    generator.add_text_image_slide(
        "Conceptos Avanzados",
        """## Argumentos y Parámetros

### Tipos de argumentos:
- **Posicionales**: `func(a, b, c)`
- **Por palabra clave**: `func(x=1, y=2)`
- **Args variables**: `func(*args, **kwargs)`

### Valores por defecto:
```python
def saludar(nombre, mensaje="Hola"):
    return f"{mensaje}, {nombre}!"

print(saludar("Ana"))           # "Hola, Ana!"
print(saludar("Carlos", "Hi"))  # "Hi, Carlos!"
```

### Funciones lambda:
```python
cuadrado = lambda x: x ** 2
numeros = [1, 2, 3, 4, 5]
cuadrados = list(map(cuadrado, numeros))
# Resultado: [1, 4, 9, 16, 25]
```"""
    )
    
    # 5. Diapositiva de ejercicio
    print("📝 Agregando diapositiva de ejercicio...")
    generator.add_text_image_slide(
        "Ejercicio Práctico",
        """## 🎯 Desafío: Calculadora de Notas

**Objetivo**: Crear una función que calcule el promedio y determine la calificación.

### Requisitos:
1. Función que reciba una lista de notas
2. Calcule el promedio
3. Determine la letra de calificación:
   - A: 90-100
   - B: 80-89  
   - C: 70-79
   - D: 60-69
   - F: < 60

### Estructura sugerida:
```python
def calcular_calificacion(notas):
    # Tu código aquí
    pass

# Ejemplo de uso
notas_estudiante = [85, 92, 78, 96, 88]
promedio, letra = calcular_calificacion(notas_estudiante)
print(f"Promedio: {promedio}, Calificación: {letra}")
```

**Tiempo**: 10 minutos"""
    )
    
    # 6. Diapositiva de cierre
    print("📝 Agregando diapositiva de cierre...")
    generator.add_index_slide(
        "Resumen y Próximos Pasos",
        [
            "✅ Aprendimos qué son las funciones",
            "✅ Vimos sintaxis y ejemplos prácticos", 
            "✅ Exploramos conceptos avanzados",
            "✅ Practicamos con ejercicios",
            "🚀 Siguiente: Programación Orientada a Objetos"
        ]
    )
    
    # Generar la presentación completa
    print("\n🚀 Generando presentación completa...")
    result = generator.generate_complete_presentation(
        output_dir, 
        "curso_python_funciones"
    )
    
    # Mostrar resultados
    if result["success"]:
        print("\n🎉 ¡Presentación generada exitosamente!")
        print(f"📄 Markdown: {result['markdown_path']}")
        print(f"📋 PDF: {result['pdf_path']}")
        print(f"🖼️  Imágenes: {len(result['image_files'])} archivos")
        print(f"📁 Directorio: {result['images_dir']}")
        
        print(f"\n📋 Archivos generados:")
        for img in result['image_files']:
            print(f"   - {img}")
            
        print(f"\n🎓 ¡Tu presentación educativa está lista!")
        print(f"   Abre el PDF: {result['pdf_path']}")
        
    else:
        print("\n❌ Error al generar la presentación")
        print("Verifica que todas las dependencias estén instaladas correctamente")

if __name__ == "__main__":
    main()
