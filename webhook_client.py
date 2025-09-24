#!/usr/bin/env python3
"""
Cliente de Prueba para Webhook de Contenido Educativo
====================================================

Este script permite probar el webhook enviando solicitudes de ejemplo
y monitoreando el progreso del procesamiento.
"""

import asyncio
import json
import time
from typing import Dict, Any
import requests
import argparse


class WebhookClient:
    """Cliente para interactuar con el webhook de contenido educativo"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
    
    def send_request(self, content_sections: Dict[str, str], config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Envía una solicitud de procesamiento al webhook
        
        Args:
            content_sections: Diccionario con section1, section2, section3
            config: Configuración opcional para el procesamiento
            
        Returns:
            Respuesta del servidor con request_id y estado inicial
        """
        if config is None:
            config = {
                "video_quality": "high",
                "presentation_theme": "simple",
                "use_custom_avatar": False,  # Usar avatar por defecto
                "use_custom_voice": False    # Usar voz por defecto
            }
        
        payload = {
            "content": content_sections,
            "config": config
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/webhook/process",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            return {"error": f"Error enviando solicitud: {str(e)}"}
    
    def get_status(self, request_id: str) -> Dict[str, Any]:
        """
        Obtiene el estado de procesamiento de una solicitud
        
        Args:
            request_id: ID de la solicitud a consultar
            
        Returns:
            Estado actual del procesamiento
        """
        try:
            response = requests.get(
                f"{self.base_url}/webhook/status/{request_id}",
                timeout=10
            )
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            return {"error": f"Error obteniendo estado: {str(e)}"}
    
    def monitor_processing(self, request_id: str, max_wait_time: int = 300) -> Dict[str, Any]:
        """
        Monitorea el procesamiento de una solicitud hasta completarse
        
        Args:
            request_id: ID de la solicitud a monitorear
            max_wait_time: Tiempo máximo de espera en segundos
            
        Returns:
            Estado final del procesamiento
        """
        start_time = time.time()
        
        print(f"🔍 Monitoreando solicitud: {request_id}")
        print(f"⏰ Tiempo máximo de espera: {max_wait_time}s")
        print("=" * 50)
        
        while time.time() - start_time < max_wait_time:
            status = self.get_status(request_id)
            
            if "error" in status:
                print(f"❌ Error: {status['error']}")
                return status
            
            current_status = status.get("status", "unknown")
            progress = status.get("progress", {})
            
            # Mostrar progreso
            elapsed = time.time() - start_time
            print(f"⏱️  {elapsed:.1f}s - Estado: {current_status}")
            
            for process, state in progress.items():
                emoji = "✅" if state == "completed" else "❌" if state == "failed" else "🔄"
                print(f"   {emoji} {process}: {state}")
            
            # Verificar si terminó
            if current_status in ["completed", "failed"]:
                print("\n" + "=" * 50)
                if current_status == "completed":
                    print("🎉 ¡Procesamiento completado exitosamente!")
                else:
                    print("❌ Procesamiento falló")
                    if "error_message" in status:
                        print(f"Error: {status['error_message']}")
                
                return status
            
            print()  # Línea en blanco
            time.sleep(5)  # Esperar 5 segundos antes de la siguiente consulta
        
        print(f"⏰ Tiempo de espera agotado ({max_wait_time}s)")
        return self.get_status(request_id)
    
    def health_check(self) -> bool:
        """
        Verifica si el webhook está funcionando
        
        Returns:
            True si el webhook responde correctamente
        """
        try:
            response = requests.get(f"{self.base_url}/webhook/health", timeout=5)
            response.raise_for_status()
            return True
        except:
            return False


def ejemplo_contenido_ia():
    """Contenido de ejemplo sobre inteligencia artificial"""
    return {
        "section1": """
        Bienvenidos estudiantes a esta fascinante introducción a la inteligencia artificial.
        La inteligencia artificial, comúnmente conocida como IA, representa uno de los avances
        tecnológicos más revolucionarios de nuestro tiempo. En esta lección exploraremos
        qué es exactamente la IA, cómo funciona y por qué está transformando prácticamente
        todos los aspectos de nuestra sociedad moderna.
        
        La IA no es solo ciencia ficción; es una realidad tangible que ya está presente
        en nuestras vidas diarias. Desde los asistentes virtuales en nuestros teléfonos
        hasta los algoritmos que recomiendan contenido en las redes sociales, la inteligencia
        artificial está trabajando constantemente para mejorar nuestras experiencias digitales.
        
        En los próximos minutos, desentrañaremos los misterios de esta tecnología fascinante
        y comprenderemos cómo puede ser aplicada para resolver problemas complejos en
        diversos campos como la medicina, la educación, el transporte y muchos más.
        """,
        
        "section2": """
        Profundicemos en los fundamentos técnicos de la inteligencia artificial.
        La IA se basa en algoritmos complejos que permiten a las máquinas procesar
        información, aprender de los datos y tomar decisiones de manera similar
        a como lo haría un ser humano, pero con la capacidad de procesar volúmenes
        masivos de información a velocidades extraordinarias.
        
        Existen varios tipos de inteligencia artificial. El machine learning o aprendizaje
        automático permite a los sistemas mejorar su rendimiento mediante la experiencia,
        sin ser programados explícitamente para cada tarea específica. El deep learning
        utiliza redes neuronales artificiales inspiradas en el funcionamiento del cerebro
        humano para reconocer patrones complejos en los datos.
        
        Las aplicaciones prácticas son infinitas: diagnóstico médico asistido por IA
        que puede detectar enfermedades en etapas tempranas, vehículos autónomos que
        navegan de forma segura por las calles, sistemas de traducción instantánea
        que rompen las barreras del idioma, y algoritmos de optimización que mejoran
        la eficiencia en la industria y la logística.
        
        La IA también está revolucionando la educación personalizada, adaptando
        el contenido y el ritmo de aprendizaje a las necesidades individuales
        de cada estudiante, creando experiencias educativas más efectivas y atractivas.
        """,
        
        "section3": """
        Para concluir nuestra exploración de la inteligencia artificial, es importante
        reflexionar sobre las implicaciones futuras y los desafíos éticos que presenta
        esta tecnología transformadora.
        
        El futuro de la IA promete avances aún más extraordinarios: asistentes virtuales
        más sofisticados que comprenderán el contexto y las emociones humanas,
        sistemas de IA que colaborarán creativamente con artistas y científicos,
        y tecnologías que nos ayudarán a abordar desafíos globales como el cambio
        climático y la sostenibilidad.
        
        Sin embargo, también debemos considerar responsablemente las cuestiones éticas:
        la privacidad de los datos, la transparencia en los algoritmos de decisión,
        el impacto en el empleo y la necesidad de garantizar que los beneficios
        de la IA se distribuyan equitativamente en la sociedad.
        
        Como futuros profesionales y ciudadanos digitales, es crucial que desarrollemos
        una comprensión sólida de estas tecnologías para poder participar activamente
        en las decisiones que darán forma a nuestro futuro digital.
        
        La inteligencia artificial no es solo una herramienta tecnológica; es una
        oportunidad para amplificar la inteligencia humana y crear un mundo más
        inteligente, eficiente y conectado. El viaje apenas comienza, y todos
        tenemos un papel que desempeñar en esta emocionante revolución tecnológica.
        """
    }


def ejemplo_contenido_matematicas():
    """Contenido de ejemplo sobre matemáticas"""
    return {
        "section1": """
        ¡Hola estudiantes! Hoy vamos a embarcarnos en un viaje fascinante a través
        del mundo de las ecuaciones cuadráticas. Las matemáticas pueden parecer
        abstractas a primera vista, pero las ecuaciones cuadráticas están presentes
        en muchísimos aspectos de nuestra vida cotidiana de maneras que quizás
        nunca habían imaginado.
        
        Una ecuación cuadrática es una ecuación polinómica de segundo grado que
        tiene la forma general ax² + bx + c = 0, donde a, b y c son coeficientes
        y a no puede ser cero. Esta simple expresión matemática describe una
        increíble variedad de fenómenos naturales y aplicaciones prácticas.
        
        Desde la trayectoria de un balón de fútbol en el aire hasta la forma
        de los arcos arquitectónicos, desde el diseño de antenas parabólicas
        hasta la optimización de ganancias en los negocios, las ecuaciones
        cuadráticas son herramientas fundamentales para modelar y resolver
        problemas del mundo real.
        """,
        
        "section2": """
        Exploremos los métodos para resolver ecuaciones cuadráticas y sus
        aplicaciones prácticas. Existen varios enfoques para encontrar las
        soluciones de una ecuación cuadrática, cada uno con sus propias
        ventajas según el contexto del problema.
        
        El método de factorización es útil cuando la ecuación se puede
        descomponer fácilmente en factores. Completar el cuadrado nos
        ayuda a comprender la estructura geométrica de la parábola asociada.
        La fórmula cuadrática, x = (-b ± √(b²-4ac))/2a, es el método más
        general y siempre funciona para cualquier ecuación cuadrática.
        
        El discriminante b²-4ac nos proporciona información valiosa sobre
        la naturaleza de las soluciones: si es positivo, tenemos dos
        soluciones reales distintas; si es cero, una solución real doble;
        y si es negativo, dos soluciones complejas conjugadas.
        
        En aplicaciones reales, las ecuaciones cuadráticas modelan situaciones
        como el movimiento projectil en física, la optimización de áreas
        y volúmenes en geometría, y los análisis de costo-beneficio en economía.
        Por ejemplo, una empresa puede usar ecuaciones cuadráticas para
        determinar el precio óptimo que maximiza sus ganancias.
        """,
        
        "section3": """
        Para finalizar nuestra exploración de las ecuaciones cuadráticas,
        reflexionemos sobre su importancia en el desarrollo del pensamiento
        matemático y su conexión con conceptos más avanzados.
        
        Las ecuaciones cuadráticas son una puerta de entrada al álgebra
        avanzada y al cálculo. Nos enseñan a pensar de manera sistemática
        sobre problemas complejos, a visualizar relaciones matemáticas
        a través de gráficas parabólicas, y a desarrollar habilidades
        de resolución de problemas que trascienden las matemáticas.
        
        La belleza de las matemáticas radica en cómo conceptos aparentemente
        abstractos como las ecuaciones cuadráticas se conectan con la
        realidad física y práctica. Cada vez que observen el arco gracioso
        de una fuente de agua o la curva elegante de un puente colgante,
        estarán viendo ecuaciones cuadráticas en acción.
        
        Continúen explorando, cuestionando y aplicando estos conceptos.
        Las matemáticas no son solo números y símbolos; son el lenguaje
        universal que nos permite describir, entender y transformar
        el mundo que nos rodea. ¡El viaje matemático apenas comienza!
        """
    }


def main():
    """Función principal para ejecutar el cliente de prueba"""
    parser = argparse.ArgumentParser(
        description="Cliente de prueba para Webhook de Contenido Educativo",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--url", default="http://localhost:8000", 
                       help="URL base del webhook")
    parser.add_argument("--ejemplo", choices=["ia", "matematicas"], 
                       default="ia", help="Contenido de ejemplo a enviar")
    parser.add_argument("--voz", help="ID de voz de ElevenLabs (ej: EXAVITQu4vr4xnSDxMaL)")
    parser.add_argument("--avatar", help="URL de imagen del avatar personalizado")
    parser.add_argument("--calidad", choices=["high", "medium", "low"], 
                       default="high", help="Calidad de video")
    parser.add_argument("--tema", default="simple", help="Tema de presentación")
    parser.add_argument("--solo-estado", help="Solo consultar estado de un request_id existente")
    parser.add_argument("--health", action="store_true", 
                       help="Solo verificar salud del servicio")
    
    args = parser.parse_args()
    
    client = WebhookClient(args.url)
    
    # Verificar salud del servicio
    if args.health:
        if client.health_check():
            print("✅ Webhook está funcionando correctamente")
        else:
            print("❌ Webhook no está disponible")
        return
    
    # Solo consultar estado
    if args.solo_estado:
        print(f"Consultando estado de: {args.solo_estado}")
        status = client.get_status(args.solo_estado)
        print(json.dumps(status, indent=2, ensure_ascii=False))
        return
    
    # Verificar que el webhook esté disponible
    if not client.health_check():
        print("❌ Error: El webhook no está disponible")
        print("   Asegúrate de que el servidor esté ejecutándose:")
        print("   python webhook_server.py")
        return
    
    # Seleccionar contenido de ejemplo
    if args.ejemplo == "ia":
        content = ejemplo_contenido_ia()
        print("📚 Enviando contenido de ejemplo: Inteligencia Artificial")
    else:
        content = ejemplo_contenido_matematicas()
        print("📚 Enviando contenido de ejemplo: Ecuaciones Cuadráticas")
    
    # Configuración
    config = {
        "video_quality": args.calidad,
        "presentation_theme": args.tema,
        "use_custom_avatar": bool(args.avatar),
        "use_custom_voice": bool(args.voz)
    }
    
    # Agregar configuraciones personalizadas si se proporcionan
    if args.avatar:
        config["avatar_image_url"] = args.avatar
    
    if args.voz:
        config["voice_id"] = args.voz
    
    print(f"⚙️  Configuración:")
    print(f"   📹 Calidad: {args.calidad}")
    print(f"   🎨 Tema: {args.tema}")
    if args.avatar:
        print(f"   🎭 Avatar personalizado: {args.avatar}")
    else:
        print(f"   🎭 Avatar: por defecto")
    if args.voz:
        print(f"   🎤 Voz personalizada: {args.voz}")
    else:
        print(f"   🎤 Voz: por defecto")
    print("=" * 60)
    
    # Enviar solicitud
    print("📤 Enviando solicitud al webhook...")
    response = client.send_request(content, config)
    
    if "error" in response:
        print(f"❌ Error: {response['error']}")
        return
    
    request_id = response.get("request_id")
    print(f"✅ Solicitud enviada exitosamente")
    print(f"🆔 Request ID: {request_id}")
    print(f"🔗 URL de estado: {args.url}/webhook/status/{request_id}")
    print()
    
    # Monitorear progreso
    final_status = client.monitor_processing(request_id)
    
    # Mostrar resultados finales
    if "results" in final_status:
        print("\n📊 RESULTADOS FINALES:")
        print("=" * 50)
        
        results = final_status["results"]
        
        # Resultados de videos
        if "video_generation" in results:
            video_result = results["video_generation"]
            if video_result.get("success"):
                videos = video_result.get("videos", [])
                print(f"🎬 Videos generados: {len(videos)}")
                for i, video in enumerate(videos, 1):
                    print(f"   {i}. {video['type']}: {video['video_url']}")
            else:
                print(f"❌ Error en videos: {video_result.get('error_message', 'Error desconocido')}")
        
        # Resultados de audio
        if "audio_summary" in results:
            audio_result = results["audio_summary"]
            if audio_result.get("success"):
                print(f"🎵 Audio resumen: {audio_result.get('local_path', 'Generado')}")
            else:
                print(f"❌ Error en audio: {audio_result.get('error_message', 'Error desconocido')}")
        
        # Resultados de actividades
        if "activities_generation" in results:
            activities_result = results["activities_generation"]
            if activities_result.get("success"):
                activities = activities_result.get("activities", [])
                print(f"📝 Actividades generadas: {len(activities)}")
                for i, activity in enumerate(activities, 1):
                    print(f"   {i}. {activity['type']}: {activity['question'][:50]}...")
            else:
                print(f"❌ Error en actividades: {activities_result.get('error_message', 'Error desconocido')}")


if __name__ == "__main__":
    main()
