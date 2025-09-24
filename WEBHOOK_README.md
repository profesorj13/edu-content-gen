# Webhook de Contenido Educativo 🚀

Sistema de webhook para procesamiento automático de contenido educativo con generación paralela de videos, audio y actividades.

## 🏗️ Arquitectura del Sistema

```
┌─────────────────┐    HTTP POST     ┌──────────────────┐
│   Cliente       │ ──────────────► │   Webhook        │
│   (Solicitud)   │                 │   Server         │
└─────────────────┘                 └──────────────────┘
                                             │
                                             ▼
                                    ┌──────────────────┐
                                    │  Content         │
                                    │  Processor       │
                                    └──────────────────┘
                                             │
                        ┌────────────────────┼────────────────────┐
                        ▼                    ▼                    ▼
              ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
              │ Video Generator │  │ Audio Summary   │  │ Activities Gen  │
              │ (Paralelo)      │  │ (Paralelo)      │  │ (Paralelo)      │
              └─────────────────┘  └─────────────────┘  └─────────────────┘
                        │                    │                    │
                        ▼                    ▼                    ▼
              ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
              │ • Avatar Intro  │  │ • Audio Resumen │  │ • Preguntas     │
              │ • PPT Videos    │  │ • Múltiples     │  │ • Ejercicios    │
              │ • Avatar Outro  │  │   Voces         │  │ • Evaluaciones  │
              └─────────────────┘  └─────────────────┘  └─────────────────┘
```

## 📋 Estructura de Solicitud

### Endpoint Principal
```
POST /webhook/process
```

### Formato JSON de Solicitud
```json
{
    "request_id": "opcional-id-unico",
    "content": {
        "section1": "Texto largo de introducción...",
        "section2": "Texto largo del contenido principal...", 
        "section3": "Texto largo de conclusión..."
    },
    "config": {
        "avatar_image_url": "https://example.com/mi-avatar.jpg",
        "voice_id": "EXAVITQu4vr4xnSDxMaL",
        "video_quality": "high",
        "presentation_theme": "simple",
        "use_custom_avatar": true,
        "use_custom_voice": true
    }
}
```

### Campos Obligatorios
- `content.section1`: Texto de introducción (mínimo 10 caracteres)
- `content.section2`: Contenido principal (mínimo 10 caracteres)
- `content.section3`: Texto de conclusión (mínimo 10 caracteres)

### Campos Opcionales
- `request_id`: ID único (se genera automáticamente si no se proporciona)
- `config.avatar_image_url`: URL de imagen del avatar personalizado
- `config.voice_id`: ID directo de voz de ElevenLabs (ej: "EXAVITQu4vr4xnSDxMaL")
- `config.video_quality`: Calidad de video (default: "high")
- `config.presentation_theme`: Tema de presentación (default: "simple")
- `config.use_custom_avatar`: Si usar avatar personalizado (default: true)
- `config.use_custom_voice`: Si usar voz personalizada (default: true)

### Configuración por Defecto
Si no se proporcionan `avatar_image_url` o `voice_id`, o si `use_custom_*` es `false`, el sistema usará:
- **Avatar por defecto**: Avatar femenino profesional predefinido
- **Voz por defecto**: Sarah (EXAVITQu4vr4xnSDxMaL) - Voz femenina profesional en español

## 🚀 Inicio Rápido

### 1. Instalar Dependencias
```bash
pip install -r requirements.txt
```

### 2. Configurar Variables de Entorno
```bash
cp .env.example .env
# Editar .env con tus API keys
```

### 3. Iniciar Servidor
```bash
# Modo desarrollo (con auto-reload)
python start_webhook.py --dev

# Modo producción
python start_webhook.py --prod

# Verificar estado del sistema
python start_webhook.py --status
```

### 4. Probar el Webhook
```bash
# En otra terminal
python start_webhook.py --test --ejemplo ia
```

## 🔄 Flujo de Procesamiento

### 1. Recepción de Solicitud
- ✅ Validación de datos de entrada
- ✅ Generación de `request_id` único
- ✅ Respuesta inmediata con estado "processing"

### 2. Procesamiento Paralelo
El sistema ejecuta 3 procesos simultáneamente:

#### 🎬 Video Generator Process
1. **Video Avatar Intro**: Genera video con avatar usando `section1`
2. **Presentación PPT**: Crea presentación Marp desde `section2`
3. **Videos con PPT**: Combina imágenes de PPT con audio (TODO)
4. **Video Avatar Outro**: Genera video con avatar usando `section3`

#### 🎵 Audio Summary Process
1. Combina las 3 secciones en un resumen coherente
2. Genera audio con la voz especificada
3. Almacena en caché local y opcionalmente en GCS

#### 📝 Activities Generator Process
1. Analiza el contenido de las 3 secciones
2. Genera preguntas de opción múltiple
3. Crea ejercicios de verdadero/falso
4. Produce preguntas abiertas con respuestas modelo

### 3. Monitoreo de Estado
- Estado en tiempo real de cada proceso
- Información de progreso detallada
- Manejo de errores por proceso individual

## 📊 Endpoints de la API

### POST /webhook/process
Procesa contenido educativo y retorna inmediatamente.

**Respuesta (202 Accepted):**
```json
{
    "message": "Solicitud recibida y procesamiento iniciado",
    "request_id": "uuid-generado",
    "status": "processing",
    "status_url": "/webhook/status/uuid-generado"
}
```

### GET /webhook/status/{request_id}
Consulta el estado de procesamiento de una solicitud.

**Respuesta:**
```json
{
    "request_id": "uuid",
    "status": "processing|completed|failed",
    "progress": {
        "video_generation": "processing|completed|failed",
        "audio_summary": "processing|completed|failed",
        "activities_generation": "processing|completed|failed"
    },
    "results": {
        "video_generation": {
            "success": true,
            "videos": [...],
            "presentation_files": [...],
            "processing_time": 45.2
        },
        "audio_summary": {
            "success": true,
            "audio_url": "https://...",
            "local_path": "/path/to/audio.mp3",
            "processing_time": 12.5
        },
        "activities_generation": {
            "success": true,
            "activities": [...],
            "processing_time": 8.3
        }
    },
    "created_at": 1703123456.789,
    "updated_at": 1703123501.234
}
```

### GET /webhook/health
Verificación de salud del servicio.

### GET /
Información general del servicio y endpoints disponibles.

## 🎯 Ejemplos de Uso

### Usando cURL
```bash
# Con avatar y voz personalizados
curl -X POST "http://localhost:8000/webhook/process" \
  -H "Content-Type: application/json" \
  -d '{
    "content": {
      "section1": "Introducción a la inteligencia artificial...",
      "section2": "Desarrollo del tema con ejemplos...",
      "section3": "Conclusiones y reflexiones finales..."
    },
    "config": {
      "avatar_image_url": "https://example.com/mi-avatar.jpg",
      "voice_id": "EXAVITQu4vr4xnSDxMaL",
      "video_quality": "high",
      "use_custom_avatar": true,
      "use_custom_voice": true
    }
  }'

# Con configuración por defecto
curl -X POST "http://localhost:8000/webhook/process" \
  -H "Content-Type: application/json" \
  -d '{
    "content": {
      "section1": "Introducción...",
      "section2": "Desarrollo...", 
      "section3": "Conclusión..."
    },
    "config": {
      "video_quality": "medium",
      "use_custom_avatar": false,
      "use_custom_voice": false
    }
  }'
```

### Usando Python
```python
import requests

response = requests.post(
    "http://localhost:8000/webhook/process",
    json={
        "content": {
            "section1": "Texto de introducción...",
            "section2": "Contenido principal...",
            "section3": "Conclusión..."
        },
        "config": {
            "voice_id": "profesor_masculino",
            "video_quality": "medium"
        }
    }
)

request_id = response.json()["request_id"]
print(f"Request ID: {request_id}")
```

### Usando el Cliente de Prueba
```bash
# Con configuración por defecto
python webhook_client.py --ejemplo ia

# Con voz personalizada de ElevenLabs
python webhook_client.py --ejemplo ia --voz EXAVITQu4vr4xnSDxMaL

# Con avatar y voz personalizados
python webhook_client.py --ejemplo matematicas \
  --avatar "https://example.com/mi-profesor.jpg" \
  --voz "pNInz6obpgDQGcFmaJgB"

# Con configuración completa
python webhook_client.py --ejemplo ia \
  --avatar "https://example.com/avatar.jpg" \
  --voz "21m00Tcm4TlvDq8ikWAM" \
  --calidad medium \
  --tema corporate

# Solo consultar estado
python webhook_client.py --solo-estado uuid-del-request

# Verificar salud del webhook
python webhook_client.py --health
```

## ⚙️ Configuración Avanzada

### Variables de Entorno Requeridas
```env
# Azure OpenAI (para curador y actividades)
AZURE_OPENAI_API_KEY_5=tu_key
AZURE_OPENAI_ENDPOINT_5=https://tu-endpoint.openai.azure.com/
AZURE_OPENAI_API_VERSION_5=2024-02-15-preview
AZURE_OPENAI_DEPLOYMENT_5_MINI=deployment-name
AZURE_OPENAI_DEPLOYMENT_5_NANO=deployment-name

# ElevenLabs (para audio)
ELEVENLABS_API_KEY=tu_key

# fal.ai (para videos)
FAL_KEY=tu_key
```

### Configuración del Servidor
```python
# En webhook_server.py, puedes modificar:
- Puerto del servidor (default: 8000)
- Configuración de logging
- Timeouts de procesamiento
- Directorio de salida
```

### Configuración de Voces ElevenLabs

#### IDs de Voces Recomendadas
El webhook acepta IDs directos de ElevenLabs:

**Voces Femeninas:**
- `EXAVITQu4vr4xnSDxMaL` - **Sarah** (Por defecto) - Profesional, clara
- `21m00Tcm4TlvDq8ikWAM` - **Rachel** - Profesional, autoridad  
- `AZnzlk1XvdvUeBnXmlld` - **Domi** - Energética, juvenil

**Voces Masculinas:**
- `pNInz6obpgDQGcFmaJgB` - **Adam** - Profesional, confiable
- `ErXwobaYiN019PkySvjV` - **Antoni** - Suave, narración
- `VR6AewLTigWG4xSOukaG` - **Arnold** - Profunda, autoridad

#### Configuración de Voz
```json
// Voz personalizada
{"voice_id": "EXAVITQu4vr4xnSDxMaL", "use_custom_voice": true}

// Voz por defecto
{"use_custom_voice": false}
```

### Calidades de Video
- `high`: 1080p, 30fps (mejor calidad)
- `medium`: 720p, 24fps (balance)
- `low`: 480p, 24fps (menor tamaño)

## 🔧 Desarrollo y Debugging

### Logs del Sistema
El servidor genera logs detallados:
```bash
# Ver logs en tiempo real
python start_webhook.py --dev --log-level debug
```

### Estructura de Archivos de Salida
```
webhook_output/
├── {request_id}/
│   ├── presentation/
│   │   ├── slides.md
│   │   ├── slides.pdf
│   │   └── images/
│   ├── videos/
│   │   ├── intro_avatar.mp4
│   │   ├── content_ppt.mp4
│   │   └── outro_avatar.mp4
│   ├── audio/
│   │   └── summary.mp3
│   └── activities/
│       └── questions.json
```

### Testing
```bash
# Ejecutar tests unitarios (TODO)
python -m pytest tests/

# Probar endpoints individualmente
python webhook_client.py --health
python webhook_client.py --test
```

## 🚨 Manejo de Errores

### Errores Comunes
1. **API Keys no configuradas**: Verificar archivo `.env`
2. **Contenido muy corto**: Mínimo 10 caracteres por sección
3. **Timeout de procesamiento**: Aumentar límites en el código
4. **Memoria insuficiente**: Para procesamiento paralelo intensivo

### Códigos de Estado HTTP
- `202`: Solicitud aceptada y procesándose
- `400`: Error en datos de entrada
- `404`: Request ID no encontrado
- `500`: Error interno del servidor

### Recuperación de Errores
- Cada proceso maneja errores independientemente
- Fallos parciales no afectan otros procesos
- Estado detallado disponible por proceso

## 📈 Escalabilidad

### Para Producción
1. **Base de Datos**: Reemplazar almacén en memoria con Redis/PostgreSQL
2. **Queue System**: Usar Celery o RQ para procesamiento asíncrono
3. **Load Balancer**: Nginx para múltiples instancias
4. **Monitoring**: Prometheus + Grafana para métricas
5. **Storage**: S3/GCS para archivos generados

### Límites Actuales
- Almacenamiento en memoria (no persistente)
- Un servidor, un proceso
- Sin autenticación/autorización
- Sin rate limiting

## 🔒 Seguridad

### Consideraciones
- [ ] Autenticación de API keys
- [ ] Rate limiting por IP
- [ ] Validación estricta de entrada
- [ ] Sanitización de archivos subidos
- [ ] HTTPS en producción

### Recomendaciones
1. Usar HTTPS en producción
2. Implementar autenticación JWT
3. Validar y sanitizar todo input
4. Limitar tamaño de solicitudes
5. Monitoring de seguridad

---

## 🎉 Estado Actual

### ✅ Completado
- [x] Estructura base del webhook
- [x] Validación de datos con Pydantic
- [x] Procesamiento paralelo básico
- [x] Video generator con avatar
- [x] Audio generator básico
- [x] Sistema de monitoreo de estado
- [x] Cliente de prueba completo
- [x] Scripts de inicio y configuración

### 🚧 En Desarrollo
- [ ] Video generator con PPT completo
- [ ] Generador de actividades con GPT-5
- [ ] Audio summary mejorado
- [ ] Integración completa de presentaciones

### 🔮 Próximas Funcionalidades
- [ ] Persistencia en base de datos
- [ ] Sistema de colas
- [ ] Autenticación y autorización
- [ ] Métricas y monitoring
- [ ] Documentación API automática (Swagger)
- [ ] Tests unitarios e integración
