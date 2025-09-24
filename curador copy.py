#!/usr/bin/env python3
"""
Curador de Contenido Educativo - Versión Python
===============================================

Este módulo proporciona funcionalidades para limpiar, categorizar y estructurar
contenido educativo usando GPT-5 (mini/nano) a través de Azure OpenAI.

Funciones principales:
- Limpieza de transcripciones y documentos
- Categorización temática de contenido
- Estructuración jerárquica en markdown
- Procesamiento en diferentes modos (one-step, two-meta, baseline)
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
    mode: str = 'baseline'    # 'baseline', 'one-step', 'two-meta'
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
    
    def _get_cache_key(self, text: str, mode: str, model_type: str) -> str:
        """Genera clave única para caché"""
        content = f"{text}_{mode}_{model_type}"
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
- No inventes contenido; no completes huecos.
- Conserva todos los ejemplos, anécdotas, preguntas, cifras y fórmulas.
- Corrige ortografía/muletillas sin recortar información.
- Español claro y neutro; tono docente.

Si alguna instrucción entra en conflicto, gana "no resumir/omitir"."""

        # Procesar el texto antes del f-string para evitar problemas con backslashes
        processed_text = input_text.replace('\\n', ' ')
        
        user_prompt = f"""Tarea en un solo paso:
1) Limpia errores de transcripción y muletillas SIN recortar contenido.
2) Segmenta en fragmentos coherentes (aprox. 80–180 palabras o una idea completa).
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

Checklist final (no expliques, solo marca al final del documento):
[ ] Sin resumen u omisiones
[ ] Categorías válidas aplicadas
[ ] Estructura Tema/Subtema correcta
[ ] Contenido íntegro preservado

TEXTO A PROCESAR:
{processed_text}"""

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    
    def _build_baseline_prompts(self) -> Dict[str, str]:
        """Construye prompts para modo baseline (3 pasos)"""
        return {
            "step1": """Tienes un texto transcrito de una clase + documentos complementarios.
Tu tarea es limpiarlo y organizarlo sin perder información importante.

Instrucciones:
1. Elimina repeticiones innecesarias, muletillas y errores de transcripción.
2. Corrige errores de formato y ortografía.
3. Respeta la extensión original: no resumas, conserva todo el contenido.
4. Organiza el texto en secciones temáticas preliminares si detectas cortes naturales.
5. Mantén ejemplos, anécdotas y casos prácticos intactos.

Output esperado:
Un texto limpio y bien estructurado, dividido en párrafos/segmentos claros.""",

            "step2": """Tienes un texto largo, limpio y organizado en párrafos.
Tu tarea es enriquecerlo con categorías temáticas y devolverlo como un texto completo.

Categorías posibles:
- Concepto principal
- Definición
- Ejemplo / Caso práctico
- Pregunta de estudiante
- Estadística / Dato llamativo
- Explicación / Desarrollo
- Cierre o conclusión

Instrucciones:
1. Lee todo el texto párrafo por párrafo.
2. Asegúrate de procesar y devolver la totalidad del texto (no resumas ni omitas contenido).
3. Antes de cada fragmento, agrega una etiqueta clara con la categoría que mejor describe ese fragmento.
4. Si un fragmento encaja en más de una categoría, coloca la principal y luego la secundaria entre corchetes.
5. El resultado final debe ser un texto largo, completo y totalmente etiquetado, listo para posteriores usos.

Formato de salida esperado:
[Categoría] Texto del fragmento, sin resumir""",

            "step3": """Tienes un texto limpio y etiquetado en categorías.
Tu tarea es estructurarlo en una jerarquía lógica de temas y subtemas.

Instrucciones:
1. Identifica los grandes temas principales de la clase.
2. Crea subtemas dentro de cada tema.
3. Agrupa los fragmentos de texto (conservando su etiqueta) dentro del tema correspondiente.
4. No resumas: conserva todo el contenido original.
5. Usa una estructura clara en niveles (ej. Tema > Subtema > Fragmentos).

Formato de salida sugerido (Markdown):
# Tema 1
## Subtema 1.1
[Concepto principal] ...
[Ejemplo] ...
## Subtema 1.2
...
# Tema 2
..."""
        }
    
    def _build_two_meta_step1_prompt(self, input_text: str) -> str:
        """Construye prompt para two-meta paso 1"""
        return f"""Objetivo: limpia y segmenta el texto SIN resumir. Para cada fragmento genera:
- id: "f001", "f002", ...
- titulo_corto: 3-8 palabras
- categorias: ["Definición"], puede incluir secundaria exacta de la lista cerrada
- texto: el fragmento completo, limpio

Categorías válidas (usa exactamente estas):
- Concepto principal
- Definición
- Ejemplo / Caso práctico
- Pregunta de estudiante
- Estadística / Dato llamativo
- Explicación / Desarrollo
- Cierre o conclusión

Devuelve EXCLUSIVAMENTE un objeto JSON válido con:
{{
  "frags": [
    {{ "id": "f001", "titulo_corto": "...", "categorias": ["..."], "texto": "..." }}
  ]
}}

Sin comentarios ni texto adicional fuera del JSON.

Texto (entre delimitadores):
<<<INICIO_TEXTO>>>
{input_text}
<<<FIN_TEXTO>>>"""
    
    def _build_two_meta_step2_prompt(self, meta_list: List[Dict[str, Any]]) -> str:
        """Construye prompt para two-meta paso 2"""
        meta_json = json.dumps({"meta": meta_list}, ensure_ascii=False, indent=2)
        return f"""Objetivo: crear la jerarquía (Tema > Subtema > ids) solo con metadatos (NO recibes el texto completo).

Entrada:
{meta_json}

Devuelve EXCLUSIVAMENTE un JSON válido con la forma:
{{
  "temas": [
    {{
      "titulo": "Tema ...",
      "subtemas": [
        {{ "titulo": "Subtema ...", "fragmentos": ["f001", "f007"] }}
      ]
    }}
  ]
}}"""
    
    async def _call_openai(self, messages: List[Dict[str, str]], model_type: str = 'mini') -> Tuple[str, Dict[str, Any]]:
        """Realiza llamada a OpenAI API"""
        client = self._create_client(model_type)
        max_tokens = self.config["azure_openai"]["max_tokens"][model_type]
        
        try:
            response = client.chat.completions.create(
                model=model_type,  # Esto será ignorado por Azure OpenAI, usa el deployment
                messages=messages,
                max_completion_tokens=max_tokens
            )
            
            content = response.choices[0].message.content
            usage = response.usage.model_dump() if response.usage else {}
            
            return content, usage
            
        except Exception as e:
            self.logger.error(f"Error en llamada a OpenAI: {e}")
            raise
    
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
            cache_key = self._get_cache_key(text, 'one-step', model_type)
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
    
    def process_baseline(self, text: str, model_type: str = 'mini') -> ProcessingResult:
        """Procesa contenido en modo baseline (3 pasos)"""
        start_time = time.time()
        
        try:
            self.logger.info(f"Iniciando procesamiento baseline con {model_type}")
            
            prompts = self._build_baseline_prompts()
            current_text = text
            
            # Paso 1: Limpieza
            self.logger.info("Paso 1: Limpiando contenido...")
            messages = [{"role": "user", "content": f"{prompts['step1']}\n\nTexto:\n{current_text}"}]
            current_text, usage1 = self._call_openai_sync(messages, model_type)
            
            # Paso 2: Categorización
            self.logger.info("Paso 2: Categorizando contenido...")
            messages = [{"role": "user", "content": f"{prompts['step2']}\n\nTexto:\n{current_text}"}]
            current_text, usage2 = self._call_openai_sync(messages, model_type)
            
            # Paso 3: Estructuración
            self.logger.info("Paso 3: Estructurando contenido...")
            messages = [{"role": "user", "content": f"{prompts['step3']}\n\nTexto:\n{current_text}"}]
            final_content, usage3 = self._call_openai_sync(messages, model_type)
            
            processing_time = time.time() - start_time
            
            # Combinar información de uso
            combined_usage = {
                'total_tokens': sum([usage1.get('total_tokens', 0), usage2.get('total_tokens', 0), usage3.get('total_tokens', 0)]),
                'prompt_tokens': sum([usage1.get('prompt_tokens', 0), usage2.get('prompt_tokens', 0), usage3.get('prompt_tokens', 0)]),
                'completion_tokens': sum([usage1.get('completion_tokens', 0), usage2.get('completion_tokens', 0), usage3.get('completion_tokens', 0)]),
                'steps': [usage1, usage2, usage3]
            }
            
            self.logger.info(f"Procesamiento baseline completado en {processing_time:.2f}s")
            
            return ProcessingResult(
                success=True,
                content=final_content,
                processing_time=processing_time,
                usage_info=combined_usage
            )
            
        except Exception as e:
            error_msg = f"Error en procesamiento baseline: {str(e)}"
            self.logger.error(error_msg)
            return ProcessingResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
    
    def process_two_meta(self, text: str, model_type: str = 'mini') -> ProcessingResult:
        """Procesa contenido en modo two-meta"""
        start_time = time.time()
        
        try:
            self.logger.info(f"Iniciando procesamiento two-meta con {model_type}")
            
            # Paso 1: Generar fragmentos JSON
            self.logger.info("Paso 1: Generando fragmentos...")
            step1_prompt = self._build_two_meta_step1_prompt(text)
            messages = [{"role": "user", "content": step1_prompt}]
            step1_raw, usage1 = self._call_openai_sync(messages, model_type)
            
            # Parsear JSON del paso 1
            try:
                step1_json = json.loads(step1_raw)
            except json.JSONDecodeError:
                # Intentar reparación simple
                start = step1_raw.find('{')
                end = step1_raw.rfind('}')
                if start >= 0 and end > start:
                    step1_json = json.loads(step1_raw[start:end + 1])
                else:
                    raise ValueError("No se pudo parsear JSON del paso 1")
            
            # Paso 2: Generar estructura
            self.logger.info("Paso 2: Generando estructura...")
            meta_list = [
                {
                    "id": f.get("id", ""),
                    "titulo_corto": f.get("titulo_corto", ""),
                    "categorias": f.get("categorias", [])
                }
                for f in step1_json.get("frags", [])
            ]
            
            step2_prompt = self._build_two_meta_step2_prompt(meta_list)
            messages = [{"role": "user", "content": step2_prompt}]
            step2_raw, usage2 = self._call_openai_sync(messages, model_type)
            
            # Parsear JSON del paso 2
            try:
                estructura = json.loads(step2_raw)
            except json.JSONDecodeError:
                start = step2_raw.find('{')
                end = step2_raw.rfind('}')
                if start >= 0 and end > start:
                    estructura = json.loads(step2_raw[start:end + 1])
                else:
                    raise ValueError("No se pudo parsear JSON del paso 2")
            
            # Ensamblar Markdown final
            self.logger.info("Ensamblando resultado final...")
            by_id = {f["id"]: f for f in step1_json.get("frags", [])}
            md_lines = []
            
            for tema in estructura.get("temas", []):
                md_lines.append(f"# {tema['titulo']}")
                for subtema in tema.get("subtemas", []):
                    md_lines.append(f"## {subtema['titulo']}")
                    for fid in subtema.get("fragmentos", []):
                        frag = by_id.get(fid)
                        if frag:
                            categorias = frag.get("categorias", [])
                            cat_principal = categorias[0] if categorias else "Explicación / Desarrollo"
                            cat_secundaria = f" [{categorias[1]}]" if len(categorias) > 1 else ""
                            md_lines.append(f"[{cat_principal}{cat_secundaria}] {frag['texto']}")
            
            final_content = "\n".join(md_lines)
            processing_time = time.time() - start_time
            
            # Combinar información de uso
            combined_usage = {
                'total_tokens': usage1.get('total_tokens', 0) + usage2.get('total_tokens', 0),
                'prompt_tokens': usage1.get('prompt_tokens', 0) + usage2.get('prompt_tokens', 0),
                'completion_tokens': usage1.get('completion_tokens', 0) + usage2.get('completion_tokens', 0),
                'steps': [usage1, usage2]
            }
            
            metadata = {
                'fragments_count': len(step1_json.get("frags", [])),
                'themes_count': len(estructura.get("temas", [])),
                'structure': estructura,
                'fragments': step1_json
            }
            
            self.logger.info(f"Procesamiento two-meta completado en {processing_time:.2f}s")
            
            return ProcessingResult(
                success=True,
                content=final_content,
                metadata=metadata,
                processing_time=processing_time,
                usage_info=combined_usage
            )
            
        except Exception as e:
            error_msg = f"Error en procesamiento two-meta: {str(e)}"
            self.logger.error(error_msg)
            return ProcessingResult(
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )
    
    def process_content(self, config: CuradorConfig) -> ProcessingResult:
        """
        Procesa contenido según la configuración especificada
        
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
        
        # Procesar según el modo
        if config.mode == 'one-step':
            result = self.process_one_step(input_text, config.model_type)
        elif config.mode == 'two-meta':
            result = self.process_two_meta(input_text, config.model_type)
        else:  # baseline
            result = self.process_baseline(input_text, config.model_type)
        
        # Guardar resultado si fue exitoso
        if result.success:
            self._save_result(result, config)
        
        return result
    
    def _save_result(self, result: ProcessingResult, config: CuradorConfig):
        """Guarda el resultado en archivos"""
        output_dir = Path(config.output_dir)
        output_dir.mkdir(exist_ok=True)
        
        # Determinar nombre de archivo
        if config.mode == 'baseline':
            filename = f"curated_content_{config.model_type}.md"
        else:
            filename = f"curated_content_{config.mode}_{config.model_type}.md"
        
        # Guardar contenido principal
        output_file = output_dir / filename
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(result.content)
        
        # Guardar metadata si existe
        if result.metadata:
            metadata_file = output_dir / f"metadata_{config.mode}_{config.model_type}.json"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(result.metadata, f, ensure_ascii=False, indent=2)
        
        # Guardar información de uso
        if result.usage_info:
            usage_file = output_dir / f"usage_{config.mode}_{config.model_type}.json"
            usage_data = {
                'processing_time': result.processing_time,
                'usage_info': result.usage_info,
                'timestamp': time.time()
            }
            with open(usage_file, 'w', encoding='utf-8') as f:
                json.dump(usage_data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Resultado guardado en: {output_file}")


# Funciones de conveniencia para uso simple
def curar_contenido(
    input_file: str = "input_text.txt",
    mode: str = "one-step",
    model_type: str = "mini",
    output_dir: str = "results"
) -> Dict[str, Any]:
    """
    Función de conveniencia para curar contenido
    
    Args:
        input_file: Archivo de texto a procesar
        mode: Modo de procesamiento ('baseline', 'one-step', 'two-meta')
        model_type: Tipo de modelo ('mini', 'nano')
        output_dir: Directorio de salida
        
    Returns:
        Diccionario con resultado del procesamiento
    """
    try:
        curator = ContentCurator()
        config = CuradorConfig(
            model_type=model_type,
            mode=mode,
            input_file=input_file,
            output_dir=output_dir
        )
        
        result = curator.process_content(config)
        
        return {
            "exito": result.success,
            "contenido": result.content,
            "metadata": result.metadata,
            "tiempo_procesamiento": result.processing_time,
            "uso_tokens": result.usage_info,
            "error": result.error_message
        }
        
    except Exception as e:
        return {
            "exito": False,
            "contenido": None,
            "metadata": None,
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
        description="Curador de Contenido Educativo",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--input", default="input_text.txt", help="Archivo de entrada")
    parser.add_argument("--mode", choices=["baseline", "one-step", "two-meta"], 
                       default="one-step", help="Modo de procesamiento")
    parser.add_argument("--model", choices=["mini", "nano"], 
                       default="mini", help="Tipo de modelo GPT-5")
    parser.add_argument("--output", default="results", help="Directorio de salida")
    parser.add_argument("--test", action="store_true", help="Probar conexión")
    
    args = parser.parse_args()
    
    if args.test:
        test_connection(args.model)
    else:
        print(f"🚀 Iniciando curación de contenido...")
        print(f"📁 Archivo: {args.input}")
        print(f"🔧 Modo: {args.mode}")
        print(f"🤖 Modelo: GPT-5-{args.model}")
        
        resultado = curar_contenido(
            input_file=args.input,
            mode=args.mode,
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
