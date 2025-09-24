#!/bin/bash

# Script de instalación de dependencias para el Generador de Presentaciones MARP
# Soporta macOS y Linux

echo "🚀 Instalador de dependencias para Generador MARP"
echo "================================================"

# Detectar sistema operativo
OS="unknown"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    OS="windows"
fi

echo "Sistema operativo detectado: $OS"

# Función para verificar si un comando existe
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Verificar Node.js
echo ""
echo "📦 Verificando Node.js..."
if command_exists node; then
    NODE_VERSION=$(node --version)
    echo "✅ Node.js ya está instalado: $NODE_VERSION"
else
    echo "❌ Node.js no está instalado"
    echo "Por favor instala Node.js desde: https://nodejs.org/"
    echo "O usa un gestor de versiones como nvm:"
    echo "  curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash"
    echo "  nvm install node"
    exit 1
fi

# Verificar npm
echo ""
echo "📦 Verificando npm..."
if command_exists npm; then
    NPM_VERSION=$(npm --version)
    echo "✅ npm ya está instalado: $NPM_VERSION"
else
    echo "❌ npm no está instalado (debería venir con Node.js)"
    exit 1
fi

# Instalar MARP CLI
echo ""
echo "📦 Instalando MARP CLI..."
if command_exists marp; then
    MARP_VERSION=$(marp --version)
    echo "✅ MARP CLI ya está instalado: $MARP_VERSION"
else
    echo "Instalando @marp-team/marp-cli..."
    npm install -g @marp-team/marp-cli
    
    if [ $? -eq 0 ]; then
        echo "✅ MARP CLI instalado exitosamente"
    else
        echo "❌ Error al instalar MARP CLI"
        echo "Intenta ejecutar manualmente: npm install -g @marp-team/marp-cli"
        exit 1
    fi
fi

# Instalar ImageMagick según el sistema operativo
echo ""
echo "📦 Verificando ImageMagick..."
if command_exists convert || command_exists magick; then
    if command_exists convert; then
        IMAGEMAGICK_VERSION=$(convert --version | head -n1)
    else
        IMAGEMAGICK_VERSION=$(magick --version | head -n1)
    fi
    echo "✅ ImageMagick ya está instalado: $IMAGEMAGICK_VERSION"
else
    echo "❌ ImageMagick no está instalado"
    
    if [ "$OS" == "macos" ]; then
        echo "Instalando ImageMagick usando Homebrew..."
        if command_exists brew; then
            brew install imagemagick ghostscript
            if [ $? -eq 0 ]; then
                echo "✅ ImageMagick y Ghostscript instalados exitosamente"
            else
                echo "❌ Error al instalar ImageMagick/Ghostscript con Homebrew"
                echo "Intenta instalar manualmente: brew install imagemagick ghostscript"
            fi
        else
            echo "❌ Homebrew no está instalado"
            echo "Instala Homebrew desde: https://brew.sh/"
            echo "Luego ejecuta: brew install imagemagick"
        fi
        
    elif [ "$OS" == "linux" ]; then
        echo "Instalando ImageMagick..."
        
        # Detectar distribución de Linux
        if command_exists apt-get; then
            sudo apt-get update
            sudo apt-get install -y imagemagick ghostscript
        elif command_exists yum; then
            sudo yum install -y ImageMagick ghostscript
        elif command_exists pacman; then
            sudo pacman -S imagemagick ghostscript
        else
            echo "❌ No se pudo detectar el gestor de paquetes de tu distribución"
            echo "Instala ImageMagick manualmente usando tu gestor de paquetes:"
            echo "  Ubuntu/Debian: sudo apt-get install imagemagick"
            echo "  CentOS/RHEL: sudo yum install ImageMagick"
            echo "  Arch: sudo pacman -S imagemagick"
        fi
        
    elif [ "$OS" == "windows" ]; then
        echo "❌ Instalación automática no soportada en Windows"
        echo "Descarga ImageMagick desde: https://imagemagick.org/script/download.php#windows"
        echo "Asegúrate de agregar ImageMagick al PATH del sistema"
        
    else
        echo "❌ Sistema operativo no soportado para instalación automática"
        echo "Instala ImageMagick manualmente desde: https://imagemagick.org/"
    fi
fi

# Verificación final
echo ""
echo "🔍 Verificación final de dependencias..."
echo "========================================"

# Verificar MARP
if command_exists marp; then
    MARP_VERSION=$(marp --version)
    echo "✅ MARP CLI: $MARP_VERSION"
    MARP_OK=true
else
    echo "❌ MARP CLI: No instalado"
    MARP_OK=false
fi

# Verificar ImageMagick
if command_exists convert; then
    IMAGEMAGICK_VERSION=$(convert --version | head -n1 | cut -d' ' -f3)
    echo "✅ ImageMagick: $IMAGEMAGICK_VERSION"
    IMAGEMAGICK_OK=true
else
    echo "❌ ImageMagick: No instalado"
    IMAGEMAGICK_OK=false
fi

# Verificar Python
if command_exists python3; then
    PYTHON_VERSION=$(python3 --version)
    echo "✅ Python: $PYTHON_VERSION"
    PYTHON_OK=true
elif command_exists python; then
    PYTHON_VERSION=$(python --version)
    echo "✅ Python: $PYTHON_VERSION"
    PYTHON_OK=true
else
    echo "❌ Python: No instalado"
    PYTHON_OK=false
fi

echo ""
if [ "$MARP_OK" = true ] && [ "$IMAGEMAGICK_OK" = true ] && [ "$PYTHON_OK" = true ]; then
    echo "🎉 ¡Todas las dependencias están instaladas correctamente!"
    echo ""
    echo "Puedes probar el generador ejecutando:"
    echo "  python3 example_usage.py"
    echo ""
    echo "O usar el generador en tu propio código:"
    echo "  from marp_generator import MarpPresentationGenerator"
else
    echo "⚠️  Algunas dependencias no están instaladas correctamente."
    echo "Por favor revisa los mensajes de error arriba e instala manualmente."
fi

echo ""
echo "📚 Para más información, consulta el README.md"

