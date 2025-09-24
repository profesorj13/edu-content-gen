#!/usr/bin/env python3
"""
Cliente de prueba para el nuevo endpoint de transcripción a video
"""

import requests
import json
import time
from typing import Dict, Any


class TranscriptionWebhookClient:
    """Cliente para probar el webhook de transcripción a video"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
    
    def test_transcription_to_video(self, transcription: str, **kwargs) -> Dict[str, Any]:
        """
        Prueba el endpoint de transcripción a video
        
        Args:
            transcription: Texto de transcripción
            **kwargs: Parámetros opcionales (voice_id, mobile_mode, etc.)
        """
        print("🎬 Probando endpoint de transcripción a video...")
        
        # Preparar payload
        payload = {
            "transcription": transcription,
            "voice_id": kwargs.get("voice_id", "pNInz6obpgDQGcFmaJgB"),
            "mobile_mode": kwargs.get("mobile_mode", True),
            "exclude_avatar_types": kwargs.get("exclude_avatar_types", True)
        }
        
        print(f"📝 Enviando transcripción de {len(transcription)} caracteres...")
        
        try:
            # Enviar solicitud
            response = requests.post(
                f"{self.base_url}/webhook/transcription-to-video",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 202:
                result = response.json()
                request_id = result["request_id"]
                
                print(f"✅ Solicitud enviada exitosamente")
                print(f"🆔 Request ID: {request_id}")
                print(f"🔗 Status URL: {result['status_url']}")
                
                # Monitorear progreso
                return self.monitor_progress(request_id)
                
            else:
                print(f"❌ Error en solicitud: {response.status_code}")
                print(f"📄 Respuesta: {response.text}")
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except Exception as e:
            print(f"❌ Error de conexión: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def monitor_progress(self, request_id: str, max_wait: int = 300) -> Dict[str, Any]:
        """
        Monitorea el progreso de una solicitud
        
        Args:
            request_id: ID de la solicitud
            max_wait: Tiempo máximo de espera en segundos
        """
        print(f"⏳ Monitoreando progreso de {request_id}...")
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            try:
                response = requests.get(f"{self.base_url}/webhook/status/{request_id}")
                
                if response.status_code == 200:
                    status_data = response.json()
                    status = status_data.get("status")
                    
                    print(f"📊 Estado: {status}")
                    
                    if status == "completed":
                        print("✅ ¡Procesamiento completado!")
                        return self.format_results(status_data)
                    
                    elif status == "failed":
                        print("❌ Procesamiento falló")
                        error_msg = status_data.get("error_message", "Error desconocido")
                        print(f"💥 Error: {error_msg}")
                        return {"success": False, "error": error_msg}
                    
                    elif status == "processing":
                        print("⚙️ Procesando... esperando 10s")
                        time.sleep(10)
                    
                else:
                    print(f"❌ Error consultando estado: {response.status_code}")
                    time.sleep(5)
                    
            except Exception as e:
                print(f"❌ Error monitoreando: {str(e)}")
                time.sleep(5)
        
        print(f"⏰ Tiempo de espera agotado ({max_wait}s)")
        return {"success": False, "error": "Timeout"}
    
    def format_results(self, status_data: Dict[str, Any]) -> Dict[str, Any]:
        """Formatea y muestra los resultados"""
        results = status_data.get("results", {})
        
        print(f"\n🎉 RESULTADOS:")
        print(f"✅ Éxito: {results.get('success', False)}")
        print(f"⏱️ Tiempo total: {results.get('processing_time', 0):.2f}s")
        print(f"🎬 Escenas totales: {results.get('total_scenes', 0)}")
        print(f"📹 Videos procesados: {results.get('processed_scenes', 0)}")
        
        # Mostrar guión generado
        guion = results.get('guion', [])
        if guion:
            print(f"\n📋 GUIÓN GENERADO ({len(guion)} escenas):")
            for i, escena in enumerate(guion[:3]):  # Mostrar primeras 3
                print(f"  {i+1}. [{escena.get('type', 'unknown').upper()}] {escena.get('script', '')[:100]}...")
            
            if len(guion) > 3:
                print(f"  ... y {len(guion) - 3} escenas más")
        
        # Mostrar resultados de video
        video_results = results.get('video_results', {})
        if video_results:
            print(f"\n🎥 VIDEOS GENERADOS:")
            videos = video_results.get('videos', [])
            for video in videos[:3]:  # Mostrar primeros 3
                print(f"  • [{video.get('type', 'unknown').upper()}] ({video.get('duration', 0):.1f}s)")
                print(f"    {video.get('url', 'No URL')}")
            
            if len(videos) > 3:
                print(f"  ... y {len(videos) - 3} videos más")
            
            # Video final
            final_video = video_results.get('final_video_url')
            if final_video:
                print(f"\n🎬 VIDEO FINAL CONCATENADO:")
                print(f"  {final_video}")
        
        # Escenas excluidas
        excluded = results.get('excluded_scenes', [])
        if excluded:
            print(f"\n⏭️ ESCENAS EXCLUIDAS PARA AVATAR ({len(excluded)}):")
            for escena in excluded:
                print(f"  • [{escena.get('type', 'unknown').upper()}] {escena.get('script', '')[:80]}...")
        
        return results
    
    def test_health(self) -> bool:
        """Prueba el endpoint de salud"""
        try:
            response = requests.get(f"{self.base_url}/webhook/health")
            return response.status_code == 200
        except:
            return False


def main():
    """Función principal de prueba"""
    print("🚀 Cliente de prueba para Transcripción → Video")
    
    # Transcripción de ejemplo
    sample_transcription = """
    Buenos días a todos. Hoy vamos a hablar sobre, eh, bueno, sobre el tema de la inteligencia artificial 
    y su impacto en la educación. Es un tema muy interesante, ¿verdad?
    
    Primero, eh, vamos a ver qué es exactamente la inteligencia artificial. Bueno, podríamos decir que 
    es la capacidad de las máquinas para realizar tareas que normalmente requieren inteligencia humana.
    
    En el ámbito educativo, la IA puede ayudar de muchas maneras. Por ejemplo, puede personalizar 
    el aprendizaje para cada estudiante, ¿sí? También puede automatizar tareas administrativas 
    y proporcionar retroalimentación inmediata.
    
    Pero también hay desafíos, claro. Tenemos que considerar temas como la privacidad de los datos, 
    la equidad en el acceso a la tecnología, y bueno, también el riesgo de que la tecnología 
    reemplace completamente la interacción humana.
    
    En conclusión, la inteligencia artificial en la educación es una herramienta muy poderosa, 
    pero debemos usarla de manera responsable. Muchas gracias por su atención.
    """
    
    # Crear cliente
    client = TranscriptionWebhookClient()
    
    # Verificar salud del servicio
    if not client.test_health():
        print("❌ El servicio no está disponible. ¿Está corriendo el webhook?")
        print("💡 Ejecuta: python webhook_server.py")
        return
    
    print("✅ Servicio disponible")
    
    # Probar transcripción a video
    result = client.test_transcription_to_video(
        transcription=sample_transcription,
        voice_id="pNInz6obpgDQGcFmaJgB",  # Voz por defecto
        mobile_mode=True,
        exclude_avatar_types=True
    )
    
    if result.get("success"):
        print("\n🎉 ¡Prueba completada exitosamente!")
    else:
        print(f"\n❌ Prueba falló: {result.get('error', 'Error desconocido')}")


if __name__ == "__main__":
    main()
