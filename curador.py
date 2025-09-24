#!/usr/bin/env python3
"""
Curador de Contenido Educativo - Versión One-Step Optimizada
============================================================

Este módulo proporciona funcionalidades optimizadas para limpiar, categorizar y 
estructurar contenido educativo usando GPT-5 (mini/nano) a través de Azure OpenAI
en modo one-step únicamente.

Funciones principales:
- Limpieza de transcripciones y documentos
- Categorización temática de contenido
- Estructuración jerárquica en markdown
- Procesamiento optimizado en una sola llamada
"""

import os
import json
import time
import logging
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from pathlib import Path
import yaml
from openai import AzureOpenAI
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


@dataclass
class CuradorConfig:
    """Configuración para el curador de contenido"""
    model_type: str = 'mini'  # 'mini' o 'nano'
    input_file: str = "input_text.txt"
    output_dir: str = "results"
    cache_enabled: bool = True


@dataclass
class ProcessingResult:
    """Resultado del procesamiento de curación"""
    success: bool
    content: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    processing_time: float = 0.0
    error_message: Optional[str] = None
    usage_info: Optional[Dict[str, Any]] = None


class ContentCurator:
    """
    Curador principal de contenido educativo
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Inicializa el curador de contenido
        
        Args:
            config_path: Ruta al archivo de configuración
        """
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        self.cache_dir = Path("cache")
        self.cache_dir.mkdir(exist_ok=True)
        
        # Verificar variables de entorno requeridas
        self._validate_environment()
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Carga la configuración desde archivo YAML"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                config = yaml.safe_load(file)
                return config.get('curador', self._get_default_config())
        except FileNotFoundError:
            self.logger.warning(f"Archivo de configuración {config_path} no encontrado, usando configuración por defecto")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Configuración por defecto"""
        return {
            "azure_openai": {
                "api_version": "2024-02-15-preview",
                "max_tokens": {
                    "mini": 8000,
                    "nano": 20000
                }
            },
            "prompts": {
                "categories": [
                    "Concepto principal",
                    "Definición", 
                    "Ejemplo / Caso práctico",
                    "Pregunta de estudiante",
                    "Estadística / Dato llamativo",
                    "Explicación / Desarrollo",
                    "Cierre o conclusión"
                ]
            },
            "processing": {
                "fragment_size": {
                    "min": 80,
                    "max": 180
                }
            }
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Configura el sistema de logging"""
        logger = logging.getLogger("ContentCurator")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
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
    
    def _create_client(self, model_type: str = 'mini') -> AzureOpenAI:
        """Crea cliente de Azure OpenAI según el modelo"""
        deployment = (
            os.getenv('AZURE_OPENAI_DEPLOYMENT_5_NANO') if model_type == 'nano'
            else os.getenv('AZURE_OPENAI_DEPLOYMENT_5_MINI')
        )
        
        if not deployment:
            raise ValueError(f"Deployment no configurado para modelo {model_type}")
        
        return AzureOpenAI(
            api_key=os.getenv('AZURE_OPENAI_API_KEY_5'),
            api_version=os.getenv('AZURE_OPENAI_API_VERSION_5'),
            azure_endpoint=os.getenv('AZURE_OPENAI_ENDPOINT_5'),
            azure_deployment=deployment
        )
    
    def _get_cache_key(self, text: str, model_type: str) -> str:
        """Genera clave única para caché"""
        content = f"{text}_one-step_{model_type}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _is_cached(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Verifica si el resultado está en caché"""
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached_data = json.load(f)
                    # Verificar TTL (24 horas por defecto)
                    if time.time() - cached_data.get('timestamp', 0) < 24 * 3600:
                        return cached_data
            except Exception as e:
                self.logger.warning(f"Error leyendo caché: {e}")
        return None
    
    def _save_to_cache(self, cache_key: str, result: Dict[str, Any]):
        """Guarda resultado en caché"""
        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            cached_data = {
                **result,
                'timestamp': time.time()
            }
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cached_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.warning(f"Error guardando en caché: {e}")
    
    def _build_one_step_prompt(self, input_text: str) -> List[Dict[str, str]]:
        """Construye prompt para modo one-step"""
        system_prompt = """Eres un editor senior de contenido educativo. Tu meta es LIMPIAR, ETIQUETAR y ESTRUCTURAR el texto sin resumir ni omitir NINGÚN contenido significativo. Prioriza: (1) preservación total, (2) claridad estructural, (3) consistencia en etiquetas.

Reglas:
- Conserva todos los ejemplos, anécdotas, preguntas, cifras y fórmulas.
- Corrige ortografía/muletillas sin recortar información.
- Español claro y neutro;

Si alguna instrucción entra en conflicto, gana "no resumir/omitir".

1) Limpia errores de transcripción y muletillas SIN recortar contenido.
2) Segmenta en fragmentos coherentes (aprox. 80–180 palabras o una idea completa).
3) Etiqueta cada fragmento con UNA categoría principal y opcionalmente una secundaria.
4) Estructura el contenido en niveles: Tema > Subtema > Fragmentos, entregando Markdown final."""

        # Procesar el texto antes del f-string para evitar problemas con backslashes
        processed_text = input_text.replace('\\n', ' ')
        
        user_prompt = f"""Tarea.
1) Limpia errores de transcripción y muletillas, asegurandote de mantener las preguntas y respuestas de los estudiantes.
2) Segmenta en fragmentos coherentes, para que se entienda bien cada idea (aprox. 200 palabras o una idea completa).
3) Etiqueta cada fragmento con UNA categoría principal y opcionalmente una secundaria.
4) Estructura el contenido en niveles: Tema > Subtema > Fragmentos, entregando Markdown final.

Categorías válidas (usa exactamente estas):
- Concepto principal
- Definición
- Ejemplo / Caso práctico
- Pregunta de estudiante
- Estadística / Dato llamativo
- Explicación / Desarrollo
- Cierre o conclusión

Formato de salida (Markdown):
# Tema 1
## Subtema 1.1
[Categoría principal] Texto del fragmento completo
[Definición] ...
[Ejemplo / Caso práctico] ...
## Subtema 1.2
...

# Tema 2
...

Criterios:
- Mantén el 100% del contenido significativo del texto.
- No resumas; no elimines ejemplos ni matices.
- Mantén coherencia semántica: cada fragmento expresa una idea completa.
- Si un fragmento encaja en varias categorías, elige la principal y añade la secundaria entre corchetes como [secundaria].
- Normaliza términos y nombres propios, pero conserva su presencia.
- Si encuentras partes ininteligibles, márcalas como [inaudible] sin inventar.


TEXTO A PROCESAR:
{processed_text}"""

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    
    
    
    def _call_openai_sync(self, messages: List[Dict[str, str]], model_type: str = 'mini') -> Tuple[str, Dict[str, Any]]:
        """Versión síncrona de llamada a OpenAI"""
        client = self._create_client(model_type)
        max_tokens = self.config["azure_openai"]["max_tokens"][model_type]
        
        try:
            response = client.chat.completions.create(
                model=model_type,
                messages=messages,
                max_completion_tokens=max_tokens
            )
            
            content = response.choices[0].message.content
            usage = response.usage.model_dump() if response.usage else {}
            
            # Debug logging
            self.logger.info(f"Respuesta de OpenAI - longitud: {len(content) if content else 0}")
            if not content:
                self.logger.warning("⚠️  OpenAI devolvió contenido vacío!")
                self.logger.warning(f"Response choices: {len(response.choices)}")
                self.logger.warning(f"Finish reason: {response.choices[0].finish_reason}")
            
            return content, usage
            
        except Exception as e:
            self.logger.error(f"Error en llamada a OpenAI: {e}")
            raise
    
    def process_one_step(self, text: str, model_type: str = 'mini') -> ProcessingResult:
        """Procesa contenido en modo one-step"""
        start_time = time.time()
        
        try:
            self.logger.info(f"Iniciando procesamiento one-step con {model_type}")
            
            # Verificar caché
            cache_key = self._get_cache_key(text, model_type)
            cached_result = self._is_cached(cache_key)
            if cached_result:
                self.logger.info("Usando resultado del caché")
                return ProcessingResult(
                    success=True,
                    content=cached_result.get('content'),
                    processing_time=time.time() - start_time,
                    usage_info=cached_result.get('usage_info')
                )
            
            # Construir prompt y realizar llamada
            messages = self._build_one_step_prompt(text)
            content, usage = self._call_openai_sync(messages, model_type)
            
            processing_time = time.time() - start_time
            
            # Guardar en caché
            result_data = {
                'content': content,
                'usage_info': usage,
                'processing_time': processing_time
            }
            self._save_to_cache(cache_key, result_data)
            
            self.logger.info(f"Procesamiento one-step completado en {processing_time:.2f}s")
            
            return ProcessingResult(
                success=True,
                content=content,
                processing_time=processing_time,
                usage_info=usage
            )
            
        except Exception as e:
            error_msg = f"Error en procesamiento one-step: {str(e)}"
            self.logger.error(error_msg)
            return ProcessingResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
    
    
    def process_content(self, config: CuradorConfig) -> ProcessingResult:
        """
        Procesa contenido usando el modo one-step optimizado
        
        Args:
            config: Configuración del procesamiento
            
        Returns:
            Resultado del procesamiento
        """
        # Leer archivo de entrada
        try:
            with open(config.input_file, 'r', encoding='utf-8') as f:
                input_text = f.read()
        except FileNotFoundError:
            return ProcessingResult(
                success=False,
                error_message=f"Archivo de entrada no encontrado: {config.input_file}"
            )
        
        # Procesar usando one-step
        result = self.process_one_step(input_text, config.model_type)
        
        # Guardar resultado si fue exitoso
        if result.success:
            self._save_result(result, config)
        
        return result
    
    def _save_result(self, result: ProcessingResult, config: CuradorConfig):
        """Guarda el resultado en archivos"""
        output_dir = Path(config.output_dir)
        output_dir.mkdir(exist_ok=True)
        
        # Nombre de archivo optimizado para one-step
        filename = f"curated_content_one-step_{config.model_type}.md"
        
        # Guardar contenido principal
        output_file = output_dir / filename
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(result.content)
        
        # Guardar información de uso
        if result.usage_info:
            usage_file = output_dir / f"usage_one-step_{config.model_type}.json"
            usage_data = {
                'processing_time': result.processing_time,
                'usage_info': result.usage_info,
                'timestamp': time.time()
            }
            with open(usage_file, 'w', encoding='utf-8') as f:
                json.dump(usage_data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Resultado guardado en: {output_file}")


# Función de conveniencia para uso simple
def curar_contenido(
    input_file: str = "input_text.txt",
    model_type: str = "mini",
    output_dir: str = "results"
) -> Dict[str, Any]:
    """
    Función de conveniencia para curar contenido usando one-step
    
    Args:
        input_file: Archivo de texto a procesar
        model_type: Tipo de modelo ('mini', 'nano')
        output_dir: Directorio de salida
        
    Returns:
        Diccionario con resultado del procesamiento
    """
    try:
        curator = ContentCurator()
        config = CuradorConfig(
            model_type=model_type,
            input_file=input_file,
            output_dir=output_dir
        )
        
        result = curator.process_content(config)
        
        return {
            "exito": result.success,
            "contenido": result.content,
            "tiempo_procesamiento": result.processing_time,
            "uso_tokens": result.usage_info,
            "error": result.error_message
        }
        
    except Exception as e:
        return {
            "exito": False,
            "contenido": None,
            "tiempo_procesamiento": 0.0,
            "uso_tokens": None,
            "error": str(e)
        }


def test_connection(model_type: str = 'mini') -> bool:
    """
    Prueba la conexión con Azure OpenAI
    
    Args:
        model_type: Tipo de modelo a probar
        
    Returns:
        True si la conexión es exitosa
    """
    try:
        curator = ContentCurator()
        client = curator._create_client(model_type)
        
        response = client.chat.completions.create(
            model=model_type,
            messages=[{"role": "user", "content": "Hola, ¿estás funcional?"}],
            max_completion_tokens=100
        )
        
        print(f"✅ Conexión exitosa con GPT-5-{model_type}")
        print(f"🤖 Respuesta: {response.choices[0].message.content}")
        return True
        
    except Exception as e:
        print(f"❌ Error de conexión con GPT-5-{model_type}: {e}")
        return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Curador de Contenido Educativo - One-Step Optimizado",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--input", default="input_text.txt", help="Archivo de entrada")
    parser.add_argument("--model", choices=["mini", "nano"], 
                       default="mini", help="Tipo de modelo GPT-5")
    parser.add_argument("--output", default="results", help="Directorio de salida")
    parser.add_argument("--test", action="store_true", help="Probar conexión")
    
    args = parser.parse_args()
    
    if args.test:
        test_connection(args.model)
    else:
        print(f"🚀 Iniciando curación de contenido (One-Step)...")
        print(f"📁 Archivo: {args.input}")
        print(f"🤖 Modelo: GPT-5-{args.model}")
        
        resultado = curar_contenido(
            input_file=args.input,
            model_type=args.model,
            output_dir=args.output
        )
        
        if resultado["exito"]:
            print("✅ Curación completada exitosamente!")
            print(f"⏱️  Tiempo: {resultado['tiempo_procesamiento']:.2f}s")
            if resultado["uso_tokens"]:
                print(f"🔢 Tokens: {resultado['uso_tokens'].get('total_tokens', 'N/A')}")
        else:
            print(f"❌ Error: {resultado['error']}")
