#!/usr/bin/env python3
"""
Generador de Guión Simple - Una sola llamada a LLM
==================================================

Función simplificada que toma transcripción directa y genera un array 
de escenas educativas estructuradas con una sola llamada a Azure OpenAI.

Autor: Asistente IA
Fecha: 2025-09-23
"""

import json
import os
import time
from typing import List, Dict, Any, Optional
from openai import AzureOpenAI
import yaml
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


class GeneradorGuionSimple:
    """
    Generador simplificado de guiones educativos usando Azure OpenAI.
    
    Características:
    - Una sola llamada a LLM
    - Sin límite de escenas
    - Estructura simple: Array de objetos {script, type}
    - Procesamiento directo de transcripción
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """Inicializar el generador con configuración."""
        self._validate_environment()
        self.config = self._load_config(config_path)
        self.client = self._setup_azure_client()
    
    def _validate_environment(self):
        """Valida que las variables de entorno estén configuradas"""
        required_vars = [
            'AZURE_OPENAI_API_KEY_5',
            'AZURE_OPENAI_ENDPOINT_5',
            'AZURE_OPENAI_API_VERSION_5',
            'AZURE_OPENAI_DEPLOYMENT_5_MINI'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Variables de entorno faltantes: {', '.join(missing_vars)}")
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Cargar configuración desde archivo YAML."""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            # Configuración por defecto si no existe el archivo
            return {
                'azure_openai': {
                    'endpoint': os.getenv('AZURE_OPENAI_ENDPOINT_5'),
                    'api_key': os.getenv('AZURE_OPENAI_API_KEY_5'),
                    'api_version': os.getenv('AZURE_OPENAI_API_VERSION_5', '2024-12-01-preview'),
                    'model_name': os.getenv('AZURE_OPENAI_DEPLOYMENT_5_MINI', 'gpt-5-mini')
                }
            }
    
    def _setup_azure_client(self) -> AzureOpenAI:
        """Configurar cliente de Azure OpenAI."""
        return AzureOpenAI(
            api_key=os.getenv('AZURE_OPENAI_API_KEY_5'),
            api_version=os.getenv('AZURE_OPENAI_API_VERSION_5'),
            azure_endpoint=os.getenv('AZURE_OPENAI_ENDPOINT_5')
        )
    
    def _create_master_prompt(self) -> str:
        """
        Crear el prompt maestro optimizado para generar guión completo.
        
        Este prompt está diseñado para:
        1. Procesar transcripción con muletillas y repeticiones
        2. Generar estructura educativa completa
        3. Crear escenas de 15-30 segundos cada una
        4. Incluir prompts para imágenes cuando sea necesario
        """
        return """Eres un experto en diseño instruccional y creación de contenido educativo audiovisual. Tu tarea es transformar una transcripción de conferencia académica en un guión estructurado para video educativo.

## CONTEXTO TÉCNICO
- Input: Transcripción directa con muletillas, repeticiones y lenguaje informal
- Output: Array JSON de escenas educativas
- Duración objetivo: 15-30 segundos de narración por escena
- Pipeline posterior: script → ElevenLabs TTS → audio → video

## TIPOS DE ESCENA DISPONIBLES
1. **intro**: Gancho inicial atrapante que genere curiosidad
2. **indice**: Presentación clara del contenido que se verá
3. **desarrollo**: Explicación de conceptos principales (múltiples escenas)
4. **imagen**: Escenas que requieren apoyo visual específico
5. **cierre**: Conclusión con call-to-action "realizar las actividades de comprobación"

## ESTRUCTURA OBJETIVO
```json
[
  {"script": "texto_narración", "type": "intro"},
  {"script": "texto_narración", "type": "indice"},
  {"script": "texto_narración", "type": "desarrollo"},
  {"script": "texto_narración", "type": "imagen", "image_prompt": "descripción_imagen"},
  {"script": "texto_narración", "type": "desarrollo"},
  {"script": "texto_narración", "type": "cierre"}
]
```

## INSTRUCCIONES ESPECÍFICAS

### 1. PROCESAMIENTO DE TRANSCRIPCIÓN
- Elimina muletillas ("eh", "este", "digamos", repeticiones)
- Convierte lenguaje oral informal en narración educativa fluida
- Mantén la esencia y conceptos clave del contenido original
- Corrige errores gramaticales y mejora claridad

### 2. CREACIÓN DE ESCENAS
- **Intro**: Crea un gancho que despierte curiosidad sobre el tema principal
- **Índice**: Lista clara de 3-5 puntos principales que se abordarán
- **Desarrollo**: Divide el contenido en escenas lógicas y progresivas
  - Una idea principal por escena
  - Lenguaje claro y educativo
  - Transiciones naturales entre conceptos
- **Imagen**: Identifica momentos donde apoyo visual es crucial
  - Incluye "image_prompt" con descripción detallada para fal-ai
  - Ejemplo: "image_prompt": "Retrato histórico de Jorge Luis Borges, escritor argentino, en su biblioteca, estilo fotográfico clásico"
- **Cierre**: Resumen + call-to-action específico

### 3. OPTIMIZACIÓN PARA TTS
- Frases de longitud natural para narración (15-30 segundos)
- Evita palabras difíciles de pronunciar
- Incluye pausas naturales con puntuación
- Lenguaje conversacional pero profesional

### 4. CRITERIOS DE CALIDAD
- Coherencia narrativa completa
- Progresión lógica de conceptos
- Equilibrio entre información y engagement
- Claridad para audiencia educativa

## EJEMPLO DE SALIDA ESPERADA
```json
[
  {
    "script": "¿Sabías que existe un escritor que logró inventar un género literario completamente nuevo y que cambió para siempre la forma de entender la literatura?",
    "type": "intro"
  },
  {
    "script": "En esta clase descubriremos quién fue Jorge Luis Borges, analizaremos su genio literario, exploraremos sus obras fundamentales y comprenderemos por qué es considerado uno de los escritores más importantes del siglo XX.",
    "type": "indice"
  },
  {
    "script": "Jorge Luis Borges no solo fue un gran escritor, sino que logró algo extraordinario: inventó lo que él llamó literatura fantástica, pero que en realidad es algo completamente diferente a los cuentos de fantasmas tradicionales.",
    "type": "desarrollo"
  },
  {
    "script": "Borges creó un nuevo procedimiento narrativo que otros escritores pudieron usar. Es como haber inventado el soneto: una forma que trasciende a su creador.",
    "type": "imagen",
    "image_prompt": "Ilustración conceptual de Jorge Luis Borges rodeado de libros flotantes y laberintos, representando su universo literario, estilo artístico moderno"
  },
  {
    "script": "Hemos visto cómo Borges revolucionó la literatura creando nuevas formas narrativas que siguen influyendo en escritores de todo el mundo. Ahora realiza las actividades de comprobación para profundizar en estos conceptos.",
    "type": "cierre"
  }
]
```

## INSTRUCCIÓN FINAL
Analiza la transcripción proporcionada y genera un array JSON completo de escenas educativas siguiendo exactamente esta estructura. No hay límite en el número de escenas - crea las que sean necesarias para cubrir todo el contenido de manera educativa y engaging. Responde ÚNICAMENTE con el JSON válido, sin texto adicional."""

    def generar_guion(self, input_file: str = "input_text.txt") -> List[Dict[str, Any]]:
        """
        Generar guión completo desde archivo de transcripción.
        
        Args:
            input_file: Ruta al archivo de transcripción
            
        Returns:
            Lista de escenas con estructura {script, type, [image_prompt]}
        """
        # Leer transcripción
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                transcripcion = f.read().strip()
        except FileNotFoundError:
            raise FileNotFoundError(f"No se encontró el archivo {input_file}")
        
        if not transcripcion:
            raise ValueError("El archivo de transcripción está vacío")
        
        # Crear prompt completo
        prompt_sistema = self._create_master_prompt()
        prompt_usuario = f"TRANSCRIPCIÓN A PROCESAR:\n\n{transcripcion}"
        
        print("🎬 Generando guión educativo...")
        print(f"📄 Procesando {len(transcripcion)} caracteres de transcripción")
        
        start_time = time.time()
        
        try:
            # Llamada única a Azure OpenAI
            response = self.client.chat.completions.create(
                model=os.getenv('AZURE_OPENAI_DEPLOYMENT_5_MINI'),
                messages=[
                    {"role": "system", "content": prompt_sistema},
                    {"role": "user", "content": prompt_usuario}
                ],
                temperature=1,
                response_format={"type": "json_object"}
            )
            
            # Extraer y parsear respuesta
            response_text = response.choices[0].message.content
            print(f"🔍 Respuesta recibida (primeros 500 chars): {response_text[:500]}...")
            
            # Intentar parsear como JSON directo o extraer array
            try:
                guion_data = json.loads(response_text)
                print(f"✅ JSON parseado correctamente. Tipo: {type(guion_data)}")
                
                # Si viene envuelto en un objeto, extraer el array
                if isinstance(guion_data, dict):
                    print(f"📋 Claves disponibles: {list(guion_data.keys())}")
                    if 'escenas' in guion_data:
                        guion = guion_data['escenas']
                        print("✅ Array extraído desde 'escenas'")
                    elif 'guion' in guion_data:
                        guion = guion_data['guion']
                        print("✅ Array extraído desde 'guion'")
                    elif 'scenes' in guion_data:
                        guion = guion_data['scenes']
                        print("✅ Array extraído desde 'scenes'")
                    elif 'script' in guion_data:
                        guion = guion_data['script']
                        print("✅ Array extraído desde 'script'")
                    else:
                        # Buscar el primer array en el objeto
                        array_found = False
                        for key, value in guion_data.items():
                            if isinstance(value, list):
                                guion = value
                                print(f"✅ Array extraído desde '{key}'")
                                array_found = True
                                break
                        
                        if not array_found:
                            # Verificar si es un objeto con claves numéricas (formato de GPT-5)
                            numeric_keys = [k for k in guion_data.keys() if k.isdigit()]
                            if numeric_keys:
                                # Convertir objeto con claves numéricas a array
                                sorted_keys = sorted(numeric_keys, key=int)
                                guion = [guion_data[k] for k in sorted_keys]
                                print(f"✅ Array creado desde claves numéricas: {len(guion)} escenas")
                            else:
                                print(f"❌ No se encontró array. Estructura: {guion_data}")
                                raise ValueError("No se encontró array de escenas en la respuesta")
                else:
                    guion = guion_data
                    print("✅ Respuesta es directamente un array")
                    
            except json.JSONDecodeError as e:
                print(f"❌ Error parseando JSON: {e}")
                # Si falla el parsing, intentar extraer JSON del texto
                import re
                json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
                if json_match:
                    guion = json.loads(json_match.group())
                    print("✅ Array extraído con regex")
                else:
                    print(f"❌ No se pudo extraer JSON. Texto completo: {response_text}")
                    raise ValueError("No se pudo extraer JSON válido de la respuesta")
            
            # Validar estructura
            self._validate_guion(guion)
            
            elapsed_time = time.time() - start_time
            print(f"✅ Guión generado exitosamente en {elapsed_time:.1f}s")
            print(f"📊 {len(guion)} escenas creadas")
            
            # Mostrar resumen
            tipos_escenas = {}
            for escena in guion:
                tipo = escena.get('type', 'unknown')
                tipos_escenas[tipo] = tipos_escenas.get(tipo, 0) + 1
            
            print("📋 Distribución de escenas:")
            for tipo, count in tipos_escenas.items():
                print(f"   • {tipo}: {count}")
            
            return guion
            
        except Exception as e:
            print(f"❌ Error generando guión: {str(e)}")
            raise
    
    def _validate_guion(self, guion: List[Dict[str, Any]]) -> None:
        """Validar estructura del guión generado."""
        if not isinstance(guion, list):
            raise ValueError("El guión debe ser una lista de escenas")
        
        if len(guion) == 0:
            raise ValueError("El guión no puede estar vacío")
        
        tipos_validos = {'intro', 'indice', 'desarrollo', 'imagen', 'cierre'}
        
        for i, escena in enumerate(guion):
            if not isinstance(escena, dict):
                raise ValueError(f"Escena {i} debe ser un diccionario")
            
            if 'script' not in escena:
                raise ValueError(f"Escena {i} debe tener campo 'script'")
            
            if 'type' not in escena:
                raise ValueError(f"Escena {i} debe tener campo 'type'")
            
            if escena['type'] not in tipos_validos:
                raise ValueError(f"Escena {i} tiene tipo inválido: {escena['type']}")
            
            if not isinstance(escena['script'], str) or len(escena['script'].strip()) == 0:
                raise ValueError(f"Escena {i} debe tener script no vacío")
        
        print("✅ Validación de estructura completada")
    
    def save_guion(self, guion: List[Dict[str, Any]], output_file: str) -> None:
        """Guardar guión en archivo JSON."""
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(guion, f, ensure_ascii=False, indent=2)
            print(f"💾 Guión guardado en: {output_file}")
        except Exception as e:
            print(f"❌ Error guardando archivo: {str(e)}")
            raise


def main():
    """Función principal para ejecutar el generador."""
    print("🎬 Generador de Guión Simple - Iniciando...")
    
    try:
        # Inicializar generador
        generador = GeneradorGuionSimple()
        
        # Generar guión
        guion = generador.generar_guion("input_text.txt")
        
        # Guardar resultado
        output_file = "guion_simple_result.json"
        generador.save_guion(guion, output_file)
        
        print(f"\n🎉 ¡Proceso completado exitosamente!")
        print(f"📁 Resultado guardado en: {output_file}")
        
        # Mostrar preview
        print(f"\n📖 Preview del guión generado:")
        for i, escena in enumerate(guion[:3]):  # Mostrar solo las primeras 3
            print(f"   {i+1}. [{escena['type']}] {escena['script'][:100]}...")
        
        if len(guion) > 3:
            print(f"   ... y {len(guion) - 3} escenas más")
            
    except Exception as e:
        print(f"❌ Error en el proceso: {str(e)}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
