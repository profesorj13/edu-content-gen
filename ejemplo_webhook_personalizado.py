#!/usr/bin/env python3
"""
Ejemplo de Uso del Webhook con Avatar y Voz Personalizados
=========================================================

Este script demuestra cómo usar el webhook con configuraciones
personalizadas de avatar e IDs de voz de ElevenLabs.
"""

import requests
import json
import time
from typing import Dict, Any


def enviar_solicitud_personalizada():
    """Ejemplo con avatar y voz completamente personalizados"""
    
    # Contenido educativo de ejemplo
    contenido = {
        "section1": """
        ¡Bienvenidos estudiantes a esta clase especial sobre robótica educativa!
        Mi nombre es Profesora Ana y hoy exploraremos cómo los robots están
        transformando la forma en que aprendemos. La robótica educativa no es
        solo sobre construir máquinas; es sobre desarrollar pensamiento crítico,
        creatividad y habilidades de resolución de problemas que serán esenciales
        en el futuro digital que nos espera.
        """,
        
        "section2": """
        La robótica educativa se basa en el aprendizaje práctico y experimental.
        Los estudiantes no solo aprenden teoría, sino que construyen, programan
        y prueban sus propias creaciones robóticas. Esto desarrolla competencias
        STEM (Ciencia, Tecnología, Ingeniería y Matemáticas) de manera integrada.
        
        Los robots educativos como LEGO Mindstorms, Arduino y Raspberry Pi
        permiten a los estudiantes experimentar con sensores, actuadores,
        algoritmos de programación y mecánica básica. Cada proyecto robótico
        es una oportunidad para aplicar conceptos matemáticos, principios
        físicos y lógica computacional en contextos reales y significativos.
        
        Además, la robótica fomenta el trabajo colaborativo, ya que los proyectos
        suelen requerir diferentes habilidades que se complementan cuando los
        estudiantes trabajan en equipo. La comunicación, la planificación
        y la distribución de tareas se vuelven elementos clave del proceso
        de aprendizaje.
        """,
        
        "section3": """
        Para concluir, la robótica educativa representa una metodología
        pedagógica innovadora que prepara a los estudiantes para los desafíos
        del siglo XXI. No se trata solo de tecnología, sino de desarrollar
        una mentalidad científica, curiosidad investigativa y capacidad
        de adaptación a un mundo en constante cambio tecnológico.
        
        Los invito a explorar este fascinante campo donde la creatividad
        se encuentra con la ingeniería, donde los errores se convierten
        en oportunidades de aprendizaje, y donde cada estudiante puede
        convertirse en un innovador del futuro. ¡El futuro de la educación
        es interactivo, práctico y está en nuestras manos!
        """
    }
    
    # Configuración personalizada
    config = {
        # Avatar personalizado - Profesora joven y moderna
        "avatar_image_url": "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
        "use_custom_avatar": True,
        
        # Voz personalizada - Rachel (profesional y autoridad)
        "voice_id": "21m00Tcm4TlvDq8ikWAM",
        "use_custom_voice": True,
        
        # Configuración de calidad
        "video_quality": "high",
        "presentation_theme": "academic"
    }
    
    # Enviar solicitud
    webhook_url = "http://localhost:8000/webhook/process"
    
    payload = {
        "content": contenido,
        "config": config
    }
    
    print("🚀 Enviando solicitud con configuración personalizada...")
    print(f"🎭 Avatar: {config['avatar_image_url']}")
    print(f"🎤 Voz: Rachel (ID: {config['voice_id']})")
    print(f"📹 Calidad: {config['video_quality']}")
    print("=" * 60)
    
    try:
        response = requests.post(
            webhook_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        response.raise_for_status()
        
        result = response.json()
        request_id = result["request_id"]
        
        print("✅ Solicitud enviada exitosamente!")
        print(f"🆔 Request ID: {request_id}")
        print(f"🔗 URL de estado: http://localhost:8000/webhook/status/{request_id}")
        
        return request_id
        
    except requests.RequestException as e:
        print(f"❌ Error enviando solicitud: {e}")
        return None


def enviar_solicitud_por_defecto():
    """Ejemplo usando configuración por defecto"""
    
    contenido = {
        "section1": "Introducción breve al tema usando avatar por defecto.",
        "section2": "Desarrollo del contenido principal con voz por defecto.",
        "section3": "Conclusión usando configuración estándar del sistema."
    }
    
    # Configuración por defecto
    config = {
        "use_custom_avatar": False,  # Usar avatar por defecto
        "use_custom_voice": False,   # Usar voz por defecto
        "video_quality": "medium",
        "presentation_theme": "simple"
    }
    
    webhook_url = "http://localhost:8000/webhook/process"
    
    payload = {
        "content": contenido,
        "config": config
    }
    
    print("\n🔧 Enviando solicitud con configuración por defecto...")
    print("🎭 Avatar: Por defecto del sistema")
    print("🎤 Voz: Por defecto del sistema")
    print("📹 Calidad: medium")
    print("=" * 60)
    
    try:
        response = requests.post(
            webhook_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        response.raise_for_status()
        
        result = response.json()
        request_id = result["request_id"]
        
        print("✅ Solicitud enviada exitosamente!")
        print(f"🆔 Request ID: {request_id}")
        
        return request_id
        
    except requests.RequestException as e:
        print(f"❌ Error enviando solicitud: {e}")
        return None


def monitorear_progreso(request_id: str):
    """Monitorea el progreso de una solicitud"""
    
    if not request_id:
        return
    
    print(f"\n🔍 Monitoreando progreso de: {request_id}")
    print("=" * 60)
    
    webhook_url = f"http://localhost:8000/webhook/status/{request_id}"
    
    for i in range(60):  # Máximo 5 minutos
        try:
            response = requests.get(webhook_url, timeout=10)
            response.raise_for_status()
            
            status = response.json()
            current_status = status.get("status", "unknown")
            progress = status.get("progress", {})
            
            print(f"⏱️  {i*5}s - Estado: {current_status}")
            
            for process, state in progress.items():
                emoji = "✅" if state == "completed" else "❌" if state == "failed" else "🔄"
                print(f"   {emoji} {process}: {state}")
            
            if current_status in ["completed", "failed"]:
                print(f"\n🏁 Procesamiento {current_status}")
                
                if current_status == "completed" and "results" in status:
                    print("\n📊 RESULTADOS:")
                    results = status["results"]
                    
                    # Videos
                    if "video_generation" in results:
                        video_result = results["video_generation"]
                        if video_result.get("success"):
                            videos = video_result.get("videos", [])
                            print(f"🎬 Videos: {len(videos)} generados")
                            for video in videos:
                                print(f"   - {video['type']}: {video.get('video_url', 'N/A')}")
                    
                    # Audio
                    if "audio_summary" in results:
                        audio_result = results["audio_summary"]
                        if audio_result.get("success"):
                            print(f"🎵 Audio resumen: Generado exitosamente")
                    
                    # Actividades
                    if "activities_generation" in results:
                        activities_result = results["activities_generation"]
                        if activities_result.get("success"):
                            activities = activities_result.get("activities", [])
                            print(f"📝 Actividades: {len(activities)} generadas")
                
                return
            
            print()
            time.sleep(5)
            
        except requests.RequestException as e:
            print(f"❌ Error consultando estado: {e}")
            break
    
    print("⏰ Tiempo de monitoreo agotado")


def verificar_webhook():
    """Verifica que el webhook esté funcionando"""
    
    try:
        response = requests.get("http://localhost:8000/webhook/health", timeout=5)
        response.raise_for_status()
        print("✅ Webhook está funcionando correctamente")
        return True
    except:
        print("❌ Webhook no está disponible")
        print("   Asegúrate de ejecutar: python start_webhook.py --dev")
        return False


def main():
    """Función principal"""
    
    print("🎯 EJEMPLO DE WEBHOOK CON CONFIGURACIÓN PERSONALIZADA")
    print("=" * 60)
    
    # Verificar que el webhook esté disponible
    if not verificar_webhook():
        return
    
    print("\n📋 Este ejemplo demuestra:")
    print("   🎭 Configuración de avatar personalizado")
    print("   🎤 Uso de IDs de voz específicos de ElevenLabs")
    print("   ⚙️ Fallbacks a configuración por defecto")
    print("   📊 Monitoreo de progreso en tiempo real")
    
    # Ejemplo 1: Configuración personalizada
    request_id_1 = enviar_solicitud_personalizada()
    
    # Ejemplo 2: Configuración por defecto
    request_id_2 = enviar_solicitud_por_defecto()
    
    # Monitorear la primera solicitud
    if request_id_1:
        monitorear_progreso(request_id_1)
    
    print("\n🎉 Ejemplos completados!")
    print("\n💡 Puedes consultar el estado de las solicitudes en:")
    if request_id_1:
        print(f"   http://localhost:8000/webhook/status/{request_id_1}")
    if request_id_2:
        print(f"   http://localhost:8000/webhook/status/{request_id_2}")


if __name__ == "__main__":
    main()
