# 🎬 Webhook de Transcripción a Video

## Descripción

Nueva funcionalidad del webhook que permite convertir automáticamente una transcripción de texto en videos educativos estructurados.

## 🔄 Flujo de Procesamiento

```mermaid
graph LR
    A[Transcripción] --> B[generar_guion_simple]
    B --> C[Guión JSON]
    C --> D[process_slides_main]
    D --> E[Videos + Video Final]
```

### Pasos del Proceso:

1. **Recepción**: Se recibe una transcripción de texto crudo
2. **Generación de Guión**: Se usa `generar_guion_simple.py` para convertir la transcripción en escenas estructuradas
3. **Procesamiento de Videos**: Se usa `process_slides_main.py` para generar videos individuales y concatenados

## 🚀 Uso del Webhook

### Endpoint Principal
```
POST /webhook/transcription-to-video
```

### Payload de Ejemplo
```json
{
  "transcription": "Buenos días a todos. Hoy vamos a hablar sobre inteligencia artificial...",
  "voice_id": "pNInz6obpgDQGcFmaJgB",
  "mobile_mode": true,
  "exclude_avatar_types": true
}
```

### Parámetros

| Parámetro | Tipo | Descripción | Default |
|-----------|------|-------------|---------|
| `transcription` | string | Texto de transcripción a procesar | **Requerido** |
| `voice_id` | string | ID de voz de ElevenLabs | `pNInz6obpgDQGcFmaJgB` |
| `mobile_mode` | boolean | Usar formato móvil 9:16 | `true` |
| `exclude_avatar_types` | boolean | Excluir tipos 'intro' y 'cierre' para avatar | `true` |

### Respuesta Inmediata
```json
{
  "message": "Procesamiento de transcripción iniciado",
  "request_id": "uuid-generado",
  "status": "processing",
  "status_url": "/webhook/status/uuid-generado"
}
```

## 📊 Monitoreo del Progreso

### Consultar Estado
```
GET /webhook/status/{request_id}
```

### Estados Posibles
- `processing`: En proceso
- `completed`: Completado exitosamente
- `failed`: Falló con error

### Respuesta Completa (Estado: completed)
```json
{
  "request_id": "uuid",
  "status": "completed",
  "results": {
    "success": true,
    "guion": [
      {
        "script": "Texto de la escena",
        "type": "intro"
      }
    ],
    "video_results": {
      "success": true,
      "videos": [
        {
          "index": 1,
          "type": "indice",
          "duration": 15.3,
          "url": "path/to/video.mp4"
        }
      ],
      "final_video_url": "path/to/final_video.mp4",
      "successful_slides": 5,
      "excluded_slides": [
        {
          "script": "Escena excluida para avatar",
          "type": "intro"
        }
      ]
    },
    "processing_time": 45.2,
    "total_scenes": 7,
    "processed_scenes": 5
  }
}
```

## 🧪 Pruebas

### Usar el Cliente de Prueba
```bash
# Ejecutar el webhook server
python webhook_server.py

# En otra terminal, ejecutar las pruebas
python test_transcription_webhook.py
```

### Prueba Manual con cURL
```bash
curl -X POST "http://localhost:8000/webhook/transcription-to-video" \
  -H "Content-Type: application/json" \
  -d '{
    "transcription": "Tu transcripción aquí...",
    "mobile_mode": true
  }'
```

## 📁 Estructura de Archivos Generados

```
output_TIMESTAMP/
├── slide_000.mp4          # Videos individuales
├── slide_001.mp4
├── slide_002.mp4
├── ...
└── final_video_TIMESTAMP.mp4  # Video final concatenado

temp_TIMESTAMP/
├── slide_000.md           # Archivos temporales
├── slide_000_audio.mp3
├── ...
```

## 🔧 Configuración

### Variables de Entorno Requeridas
```bash
# Azure OpenAI (para generar_guion_simple)
AZURE_OPENAI_API_KEY_5=your_key
AZURE_OPENAI_ENDPOINT_5=your_endpoint
AZURE_OPENAI_API_VERSION_5=2024-12-01-preview
AZURE_OPENAI_DEPLOYMENT_5_MINI=gpt-5-mini

# ElevenLabs (para audio)
ELEVENLABS_API_KEY=your_key

# fal.ai (para avatares, si aplica)
FAL_KEY=your_key
```

### Dependencias
```bash
pip install -r requirements.txt
```

## 🎯 Tipos de Escena Generados

| Tipo | Descripción | Procesamiento |
|------|-------------|---------------|
| `intro` | Gancho inicial | **Excluido** (para avatar) |
| `indice` | Índice del contenido | ✅ **Procesado** |
| `desarrollo` | Contenido principal | ✅ **Procesado** |
| `imagen` | Escenas con apoyo visual | ✅ **Procesado** |
| `cierre` | Conclusión y call-to-action | **Excluido** (para avatar) |

## 🔄 Integración con Avatar

Las escenas de tipo `intro` y `cierre` son excluidas del procesamiento de slides (cuando `exclude_avatar_types=true`) para que puedan ser procesadas por separado con avatar de video.

## ⚠️ Consideraciones

1. **Tiempo de Procesamiento**: Puede tomar varios minutos dependiendo de la longitud de la transcripción
2. **Recursos**: Requiere conexión a Azure OpenAI, ElevenLabs y fal.ai
3. **Almacenamiento**: Los videos se guardan localmente en directorios timestamped
4. **Concurrencia**: El procesamiento se ejecuta en background tasks

## 📞 Endpoints Disponibles

| Endpoint | Descripción |
|----------|-------------|
| `GET /` | Información del servicio |
| `POST /webhook/transcription-to-video` | **NUEVO**: Transcripción → Video |
| `POST /curate` | Curación de contenido |
| `POST /webhook/process` | Procesamiento legacy |
| `GET /webhook/status/{id}` | Estado de solicitud |
| `GET /webhook/health` | Salud del servicio |

## 🎉 ¡Listo para Usar!

El webhook está ahora configurado para recibir transcripciones y generar automáticamente videos educativos estructurados. ¡Pruébalo con el cliente de prueba incluido!
