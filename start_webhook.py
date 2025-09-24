#!/usr/bin/env python3
"""
Script de Inicio Rápido para el Webhook
======================================

Este script facilita el inicio del servidor webhook con diferentes configuraciones
y proporciona comandos útiles para desarrollo y producción.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()


def check_environment():
    """Verifica que las variables de entorno estén configuradas"""
    required_vars = {
        "básicas": [
            "ELEVENLABS_API_KEY",
            "FAL_KEY"
        ],
        "curador": [
            "AZURE_OPENAI_API_KEY_5",
            "AZURE_OPENAI_ENDPOINT_5",
            "AZURE_OPENAI_API_VERSION_5",
            "AZURE_OPENAI_DEPLOYMENT_5_MINI"
        ]
    }
    
    missing = {}
    for category, vars_list in required_vars.items():
        missing_vars = [var for var in vars_list if not os.getenv(var)]
        if missing_vars:
            missing[category] = missing_vars
    
    if missing:
        print("⚠️  Variables de entorno faltantes:")
        for category, vars_list in missing.items():
            print(f"\n{category.upper()}:")
            for var in vars_list:
                print(f"  ❌ {var}")
        
        print("\n💡 Configura las variables en tu archivo .env")
        print("   Puedes usar .env.example como referencia")
        return False
    
    print("✅ Todas las variables de entorno están configuradas")
    return True


def check_dependencies():
    """Verifica que las dependencias estén instaladas"""
    try:
        import fastapi
        import uvicorn
        import pydantic
        print("✅ Dependencias del webhook instaladas")
        return True
    except ImportError as e:
        print(f"❌ Dependencia faltante: {e}")
        print("   Ejecuta: pip install -r requirements.txt")
        return False


def start_server(host="0.0.0.0", port=8000, reload=True, log_level="info"):
    """Inicia el servidor webhook"""
    print(f"🚀 Iniciando servidor webhook...")
    print(f"🌐 Host: {host}:{port}")
    print(f"🔄 Reload: {reload}")
    print(f"📝 Log level: {log_level}")
    print("=" * 50)
    
    cmd = [
        sys.executable, "-m", "uvicorn", 
        "webhook_server:app",
        "--host", host,
        "--port", str(port),
        "--log-level", log_level
    ]
    
    if reload:
        cmd.append("--reload")
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n⏹️  Servidor detenido por el usuario")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error iniciando servidor: {e}")


def run_test_client(webhook_url="http://localhost:8000", ejemplo="ia"):
    """Ejecuta el cliente de prueba"""
    print(f"🧪 Ejecutando cliente de prueba...")
    print(f"🔗 URL: {webhook_url}")
    print(f"📚 Ejemplo: {ejemplo}")
    print("=" * 50)
    
    cmd = [
        sys.executable, "webhook_client.py",
        "--url", webhook_url,
        "--ejemplo", ejemplo
    ]
    
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Error ejecutando cliente: {e}")


def show_status():
    """Muestra el estado del sistema"""
    print("📊 ESTADO DEL SISTEMA")
    print("=" * 50)
    
    # Verificar archivos principales
    archivos_principales = [
        "webhook_server.py",
        "webhook_client.py", 
        "curador.py",
        "audio-generator.py",
        "video_generator.py",
        "config.yaml",
        ".env"
    ]
    
    print("\n📁 Archivos principales:")
    for archivo in archivos_principales:
        if Path(archivo).exists():
            print(f"  ✅ {archivo}")
        else:
            print(f"  ❌ {archivo}")
    
    print("\n🔐 Variables de entorno:")
    check_environment()
    
    print("\n📦 Dependencias:")
    check_dependencies()


def main():
    parser = argparse.ArgumentParser(
        description="Script de inicio rápido para el Webhook de Contenido Educativo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:

# Iniciar servidor en modo desarrollo
python start_webhook.py --dev

# Iniciar servidor en producción
python start_webhook.py --prod --host 0.0.0.0 --port 8000

# Solo verificar estado del sistema
python start_webhook.py --status

# Ejecutar cliente de prueba
python start_webhook.py --test --ejemplo ia

# Verificar todo y luego iniciar
python start_webhook.py --check --dev
        """
    )
    
    # Modos principales
    parser.add_argument("--dev", action="store_true", 
                       help="Modo desarrollo (reload activado)")
    parser.add_argument("--prod", action="store_true", 
                       help="Modo producción (sin reload)")
    parser.add_argument("--status", action="store_true", 
                       help="Mostrar estado del sistema")
    parser.add_argument("--test", action="store_true", 
                       help="Ejecutar cliente de prueba")
    parser.add_argument("--check", action="store_true", 
                       help="Verificar configuración antes de iniciar")
    
    # Configuración del servidor
    parser.add_argument("--host", default="0.0.0.0", 
                       help="Host del servidor")
    parser.add_argument("--port", type=int, default=8000, 
                       help="Puerto del servidor")
    parser.add_argument("--log-level", default="info", 
                       choices=["debug", "info", "warning", "error"],
                       help="Nivel de logging")
    
    # Configuración del cliente de prueba
    parser.add_argument("--webhook-url", default="http://localhost:8000", 
                       help="URL del webhook para pruebas")
    parser.add_argument("--ejemplo", choices=["ia", "matematicas"], 
                       default="ia", help="Ejemplo para cliente de prueba")
    
    args = parser.parse_args()
    
    # Mostrar estado si se solicita
    if args.status:
        show_status()
        return
    
    # Ejecutar cliente de prueba
    if args.test:
        run_test_client(args.webhook_url, args.ejemplo)
        return
    
    # Verificar configuración si se solicita
    if args.check or args.dev or args.prod:
        print("🔍 Verificando configuración del sistema...")
        print("=" * 50)
        
        if not check_dependencies():
            print("\n❌ Faltan dependencias. Instala con:")
            print("   pip install -r requirements.txt")
            sys.exit(1)
        
        if not check_environment():
            print("\n❌ Configuración de entorno incompleta")
            print("   Configura tu archivo .env antes de continuar")
            if not args.check:  # Si solo es check, no salir
                sys.exit(1)
        
        if args.check and not (args.dev or args.prod):
            print("\n✅ Sistema configurado correctamente")
            return
    
    # Iniciar servidor
    if args.dev:
        print("\n🔧 Iniciando en modo DESARROLLO")
        start_server(args.host, args.port, reload=True, log_level=args.log_level)
    elif args.prod:
        print("\n🚀 Iniciando en modo PRODUCCIÓN")
        start_server(args.host, args.port, reload=False, log_level=args.log_level)
    else:
        # Sin argumentos, mostrar ayuda
        parser.print_help()
        print("\n💡 Comandos rápidos:")
        print("   python start_webhook.py --dev     # Modo desarrollo")
        print("   python start_webhook.py --status  # Ver estado")
        print("   python start_webhook.py --test    # Probar webhook")


if __name__ == "__main__":
    main()
