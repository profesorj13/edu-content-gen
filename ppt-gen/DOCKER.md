# 🐳 Guía Docker - Generador de Presentaciones MARP

## 📋 **Dos Opciones Docker Disponibles**

### 1️⃣ **docker-compose.yml** - Versión CLI (Sin puertos)
- **Uso**: Herramienta de línea de comandos
- **Puertos**: Ninguno expuesto
- **Ideal para**: Desarrollo, scripts, automatización

```bash
# Iniciar
docker-compose up -d

# Usar
docker-compose exec marp-generator bash
python3 ejemplo_completo.py

# Detener
docker-compose down
```

### 2️⃣ **docker-compose.web.yml** - Versión WEB (Con puertos)
- **Uso**: Interfaz web + línea de comandos
- **Puertos expuestos**:
  - `8080` - Interfaz web principal
  - `8081` - Puerto adicional (futuras funciones)
  - `3000` - Preview en tiempo real de MARP
- **Ideal para**: Uso interactivo, demos, interfaz gráfica

```bash
# Iniciar
docker-compose -f docker-compose.web.yml up -d

# Acceder
# 🌐 http://localhost:8080 - Interfaz web
# 📊 http://localhost:8080/status - Estado del sistema
# 👁️ http://localhost:3000 - Preview en tiempo real

# También CLI
docker-compose -f docker-compose.web.yml exec marp-generator-web bash

# Detener
docker-compose -f docker-compose.web.yml down
```

## 🤔 **¿Cuándo usar cada versión?**

### **Usa CLI (sin puertos) cuando:**
- Solo necesites generar presentaciones por comando
- Estés automatizando el proceso
- No necesites interfaz visual
- Quieras máximo rendimiento

### **Usa WEB (con puertos) cuando:**
- Quieras una interfaz gráfica
- Necesites demostrar el sistema
- Quieras preview en tiempo real
- Trabajen múltiples usuarios

## 🛠️ **Comandos útiles**

```bash
# Ver logs
docker-compose logs -f
docker-compose -f docker-compose.web.yml logs -f

# Reconstruir imagen
docker-compose build --no-cache
docker-compose -f docker-compose.web.yml build --no-cache

# Ver estado
docker-compose ps
docker-compose -f docker-compose.web.yml ps

# Limpiar todo
docker-compose down -v --remove-orphans
docker system prune -a
```

## 🌐 **Funciones de la Interfaz Web**

La interfaz web (`http://localhost:8080`) incluye:

- ✅ **Formulario intuitivo** para crear presentaciones
- ✅ **Selector de temas** (default, gaia, uncover)
- ✅ **Editor JSON** para diapositivas complejas
- ✅ **Descarga directa** de archivos generados
- ✅ **Estado del sistema** en tiempo real
- ✅ **Preview automático** en puerto 3000

## 📁 **Estructura de archivos**

```
ppt-gen/
├── docker-compose.yml      # ← Versión CLI (sin puertos)
├── docker-compose.web.yml  # ← Versión WEB (con puertos)
├── web_server.py           # ← Servidor web incluido
├── Dockerfile              # ← Imagen base (soporta ambas)
└── ...
```

## 🚀 **Próximos pasos**

Después de elegir tu versión:

1. **Probar ejemplo**: `python3 ejemplo_completo.py`
2. **Leer documentación**: `README.md`
3. **Ver instalación manual**: `INSTALACION.md`
4. **Personalizar**: Editar `config.py`

¡Tu generador MARP está listo para usar! 🎉
