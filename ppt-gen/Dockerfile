# Dockerfile para el Generador de Presentaciones MARP
# Imagen base con Node.js y Python
FROM node:20-slim

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    imagemagick \
    ghostscript \
    && rm -rf /var/lib/apt/lists/*

# Instalar MARP CLI globalmente
RUN npm install -g @marp-team/marp-cli

# Crear directorio de trabajo
WORKDIR /app

# Copiar archivos del proyecto
COPY . .

# Crear directorio de salida
RUN mkdir -p /app/output

# Verificar que todas las dependencias estén instaladas
RUN python3 -c "from marp_generator import check_dependencies; deps = check_dependencies(); print('MARP CLI:', '✓' if deps['marp'] else '✗'); print('ImageMagick:', '✓' if deps['imagemagick'] else '✗')"

# Exponer puertos para versión web (opcional)
EXPOSE 8080 8081 3000

# Comando por defecto (CLI)
CMD ["python3", "-c", "print('🎉 Generador MARP listo!\\n📋 CLI: python3 ejemplo_completo.py\\n🌐 Web: python3 web_server.py')"]
