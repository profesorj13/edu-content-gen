# 🚀 Guía de Instalación - Generador de Presentaciones MARP

Esta guía te ayudará a instalar y configurar el generador en cualquier sistema.

## 📋 Opciones de Instalación

### 🐳 **Opción 1: Docker (Recomendado - Más Fácil)**

Tenemos **dos versiones Docker** según tus necesidades:

#### **A) Versión CLI (Línea de comandos)**
```bash
# 1. Clonar el repositorio
git clone <tu-repositorio>
cd ppt-gen

# 2. Construir y ejecutar con Docker
docker-compose up -d

# 3. Entrar al contenedor
docker-compose exec marp-generator bash

# 4. Probar el generador
python3 ejemplo_completo.py
```

#### **B) Versión WEB (Interfaz web con puertos expuestos)**
```bash
# 1. Usar la configuración web
docker-compose -f docker-compose.web.yml up -d

# 2. Acceder a la interfaz web
# http://localhost:8080 - Interfaz principal
# http://localhost:8080/status - Estado del sistema
# http://localhost:3000 - Preview en tiempo real

# 3. Usar desde línea de comandos también
docker-compose -f docker-compose.web.yml exec marp-generator-web bash
```

### 🔧 **Opción 2: Instalación Automática**

Usa nuestro script de instalación que detecta tu sistema operativo:

```bash
# 1. Hacer el script ejecutable
chmod +x install_dependencies.sh

# 2. Ejecutar instalación
./install_dependencies.sh

# 3. Seguir las instrucciones en pantalla
```

### 🛠️ **Opción 3: Instalación Manual**

#### **macOS**
```bash
# Instalar Homebrew si no lo tienes
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Instalar dependencias
brew install node imagemagick ghostscript

# Instalar MARP CLI
npm install -g @marp-team/marp-cli

# Verificar Python (viene preinstalado)
python3 --version
```

#### **Ubuntu/Debian**
```bash
# Actualizar paquetes
sudo apt-get update

# Instalar Node.js
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs

# Instalar ImageMagick y Ghostscript
sudo apt-get install -y imagemagick ghostscript

# Instalar MARP CLI
sudo npm install -g @marp-team/marp-cli

# Verificar Python
python3 --version
```

#### **CentOS/RHEL**
```bash
# Instalar Node.js
curl -fsSL https://rpm.nodesource.com/setup_20.x | sudo bash -
sudo yum install -y nodejs

# Instalar ImageMagick y Ghostscript
sudo yum install -y ImageMagick ghostscript

# Instalar MARP CLI
sudo npm install -g @marp-team/marp-cli

# Verificar Python
python3 --version
```

#### **Windows**
1. **Node.js**: Descargar desde [nodejs.org](https://nodejs.org/)
2. **ImageMagick**: Descargar desde [imagemagick.org](https://imagemagick.org/script/download.php#windows)
3. **Ghostscript**: Descargar desde [ghostscript.com](https://www.ghostscript.com/download/gsdnld.html)
4. **MARP CLI**: Abrir PowerShell como administrador y ejecutar:
   ```powershell
   npm install -g @marp-team/marp-cli
   ```

## ✅ Verificación de Instalación

Ejecuta este comando para verificar que todo esté instalado:

```python
python3 -c "
from marp_generator import check_dependencies
deps = check_dependencies()
print(f'MARP CLI: {\"✅\" if deps[\"marp\"] else \"❌\"}')
print(f'ImageMagick: {\"✅\" if deps[\"imagemagick\"] else \"❌\"}')
print('🎉 ¡Todo listo!' if all(deps.values()) else '⚠️ Faltan dependencias')
"
```

## 🎯 Prueba Rápida

```python
from marp_generator import MarpPresentationGenerator

# Crear generador
generator = MarpPresentationGenerator(theme="default", paginate=True)

# Agregar diapositivas
generator.add_index_slide("Mi Primera Presentación", [
    "Configuración completa",
    "Sistema funcionando", 
    "¡Listo para crear!"
])

generator.add_text_image_slide(
    "Estado del Sistema",
    "✅ Todas las dependencias instaladas\n✅ Generador funcionando\n✅ ¡A crear presentaciones!"
)

# Generar presentación
result = generator.generate_complete_presentation("./output", "mi_primera_presentacion")

if result["success"]:
    print("🎉 ¡Éxito! Presentación generada en:", result["pdf_path"])
else:
    print("❌ Error en la generación")
```

## 🚨 Solución de Problemas

### Error: "marp-cli no encontrado"
```bash
# Reinstalar MARP CLI
npm install -g @marp-team/marp-cli

# O usar npx para ejecución temporal
npx @marp-team/marp-cli --version
```

### Error: "ImageMagick no encontrado"
```bash
# macOS
brew install imagemagick ghostscript

# Ubuntu/Debian
sudo apt-get install imagemagick ghostscript

# Verificar instalación
convert --version
gs --version
```

### Error: "Falló conversión PDF a imágenes"
```bash
# Instalar Ghostscript si falta
# macOS
brew install ghostscript

# Ubuntu/Debian  
sudo apt-get install ghostscript
```

### Permisos de ImageMagick (Linux)
Si tienes errores de permisos con PDFs, edita la política de ImageMagick:

```bash
sudo nano /etc/ImageMagick-6/policy.xml
# O
sudo nano /etc/ImageMagick-7/policy.xml

# Buscar la línea que dice:
# <policy domain="coder" rights="none" pattern="PDF" />
# Y cambiarla por:
# <policy domain="coder" rights="read|write" pattern="PDF" />
```

## 📦 Distribución del Proyecto

### Para Compartir con Otros Desarrolladores:

1. **Con Docker** (Más fácil):
   ```bash
   # Incluir estos archivos en tu repositorio:
   - Dockerfile
   - docker-compose.yml
   - README.md
   - INSTALACION.md
   
   # El usuario solo necesita ejecutar:
   docker-compose up -d
   ```

2. **Con Script de Instalación**:
   ```bash
   # Incluir:
   - install_dependencies.sh
   - requirements.txt (aunque esté vacío)
   - README.md
   - INSTALACION.md
   
   # El usuario ejecuta:
   chmod +x install_dependencies.sh
   ./install_dependencies.sh
   ```

3. **Manual**:
   - Incluir guía completa de instalación
   - Documentar todas las dependencias
   - Proporcionar scripts de verificación

## 🎓 Siguientes Pasos

Una vez instalado, consulta:
- `README.md` - Documentación completa de uso
- `config.py` - Configuración y personalización
- Ejemplos en la carpeta de pruebas

¡Ya estás listo para crear presentaciones increíbles! 🚀
