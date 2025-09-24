# 🎬 API Transcripción → Video

## 📋 Endpoint Principal

```
POST /webhook/transcription-to-video
```

## 🔧 Estructura de Solicitud

### Formato JSON Completo:
```json
{
  "transcription": [
    "Primer párrafo o sección de la transcripción...",
    "Segundo párrafo o sección...",
    "Tercer párrafo o sección..."
  ],
  "voice_id": "CcdlbriUyto64GgLEqRP",
  "avatar_image_url": "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
  "mobile_mode": true,
  "exclude_avatar_types": true
}
```

### Parámetros:

| Parámetro | Tipo | Requerido | Default | Descripción |
|-----------|------|-----------|---------|-------------|
| `transcription` | `string` o `array` | ✅ **SÍ** | - | Transcripción de texto. Puede ser un string único o array de strings |
| `voice_id` | `string` | ❌ No | `pNInz6obpgDQGcFmaJgB` | ID de voz de ElevenLabs |
| `avatar_image_url` | `string` | ❌ No | `null` | URL de imagen del avatar personalizado (hosteada en fal.ai) |
| `mobile_mode` | `boolean` | ❌ No | `true` | Usar formato móvil 9:16 (ideal para redes sociales) |
| `exclude_avatar_types` | `boolean` | ❌ No | `true` | Excluir escenas "intro" y "cierre" para procesamiento con avatar |

## 📝 Ejemplos de Uso

### Ejemplo 1: Básico con Array
```bash
curl -X POST "http://localhost:8000/webhook/transcription-to-video" \
  -H "Content-Type: application/json" \
  -d '{
    "transcription": [
      "Hola estudiantes, bienvenidos a la clase de hoy.",
      "Vamos a aprender sobre inteligencia artificial.",
      "Al final podrán aplicar estos conceptos en sus proyectos."
    ]
  }'
```

### Ejemplo 2: Con Voz Personalizada
```bash
curl -X POST "http://localhost:8000/webhook/transcription-to-video" \
  -H "Content-Type: application/json" \
  -d '{
    "transcription": "Transcripción completa en un solo texto...",
    "voice_id": "CcdlbriUyto64GgLEqRP"
  }'
```

### Ejemplo 3: Completo con Avatar y Voz
```bash
curl -X POST "http://localhost:8000/webhook/transcription-to-video" \
  -H "Content-Type: application/json" \
  -d '{
    "transcription": [
      "Párrafo 1...",
      "Párrafo 2...",
      "Párrafo 3..."
    ],
    "voice_id": "CcdlbriUyto64GgLEqRP",
    "avatar_image_url": "https://v3b.fal.media/files/b/tiger/iKlqjRzLPBfX57ZAoUyTE.jpg",
    "mobile_mode": true
  }'
```

## 📤 Respuesta Inmediata

```json
{
  "message": "Procesamiento de transcripción iniciado",
  "request_id": "uuid-generado-automaticamente",
  "status": "processing",
  "status_url": "/webhook/status/uuid-generado-automaticamente"
}
```

## 📊 Consultar Estado del Procesamiento

```bash
curl "http://localhost:8000/webhook/status/{request_id}"
```

### Respuesta cuando está completado:
```json
{
  "request_id": "uuid",
  "status": "completed",
  "progress": {
    "transcription_to_video": "completed"
  },
  "results": {
    "success": true,
    "guion": [
      {
        "script": "Texto de la escena generada",
        "type": "intro"
      }
    ],
    "video_results": {
      "success": true,
      "videos": [
        {
          "index": 1,
          "type": "indice",
          "duration": 23.1,
          "url": "https://storage.googleapis.com/..."
        }
      ],
      "final_video_url": "https://storage.googleapis.com/...",
      "successful_slides": 5,
      "total_slides": 7,
      "excluded_slides": [
        {
          "script": "Escena de intro para avatar",
          "type": "intro",
          "recommended_avatar_url": "https://...",
          "recommended_voice_id": "CcdlbriUyto64GgLEqRP"
        }
      ]
    },
    "avatar_config": {
      "avatar_image_url": "https://v3b.fal.media/files/...",
      "voice_id": "CcdlbriUyto64GgLEqRP"
    },
    "processing_time": 79.65,
    "total_scenes": 7,
    "processed_scenes": 5
  }
}
```

## 🎯 Tipos de Escena Generados

| Tipo | Descripción | Procesamiento |
|------|-------------|---------------|
| `intro` | Gancho inicial atrapante | **Excluido** (para avatar) |
| `indice` | Índice del contenido | ✅ **Procesado** |
| `desarrollo` | Contenido principal | ✅ **Procesado** |
| `imagen` | Escenas con apoyo visual | ✅ **Procesado** |
| `cierre` | Conclusión y call-to-action | **Excluido** (para avatar) |

## ⏱️ Tiempos de Procesamiento

- **Transcripciones cortas** (< 500 chars): ~30-60 segundos
- **Transcripciones medianas** (500-1500 chars): ~60-120 segundos  
- **Transcripciones largas** (> 1500 chars): ~2-5 minutos

## 🎥 Resultado Final

### Lo que obtienes:
- ✅ **Video final concatenado** en formato móvil 9:16
- ✅ **Videos individuales** de cada sección
- ✅ **Escenas para avatar** (intro/cierre) con parámetros personalizados
- ✅ **Guión estructurado** en formato JSON
- ✅ **URLs firmadas** válidas por 24 horas

### Especificaciones técnicas:
- **Formato**: MP4
- **Resolución**: 9:16 (móvil) o 16:9 (desktop)
- **Audio**: Voz sintética de ElevenLabs
- **Almacenamiento**: Google Cloud Storage
- **Duración típica**: 15-30 segundos por escena

## 🔗 Endpoints Adicionales

```bash
# Información del servicio
GET /

# Salud del servicio  
GET /webhook/health

# Curación de contenido (separado)
POST /curate
```

## 🚨 Consideraciones

1. **Transcripción mínima**: 50 caracteres
2. **URLs temporales**: Las URLs de video expiran en 24 horas
3. **Procesamiento asíncrono**: Usar el `request_id` para consultar el estado
4. **Reinicio del servidor**: El estado en memoria se pierde al reiniciar

## 🎉 ¡Listo para usar!

El API está completamente funcional y listo para integración en producción.

---

**Contacto**: Equipo de desarrollo
**Versión**: 2.0.0
**Última actualización**: Septiembre 2025
