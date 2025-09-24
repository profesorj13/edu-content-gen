#!/usr/bin/env python3
"""
Comparación visual entre theme fijo vs responsive
"""

import os
from pathlib import Path

def create_theme_comparison():
    """Crear temas para comparar visualmente"""
    
    print("🔍 CREANDO COMPARACIÓN VISUAL DE THEMES")
    print("=" * 50)
    
    # Crear theme fijo (el anterior) para comparación
    theme_fixed_content = '''/* @theme mobile-fixed */

/* Tema FIJO para comparación */
@import 'default';

section {
  width: 1080px;
  height: 1920px;
  padding: 80px 60px;
  font-size: 32px;
  line-height: 1.4;
}

h1 {
  font-size: 48px;
  margin-bottom: 40px;
  text-align: center;
}

h2 {
  font-size: 40px;
  margin-bottom: 30px;
}

li {
  margin: 15px 0;
  font-size: 30px;
}

p {
  margin: 20px 0;
  font-size: 32px;
}

blockquote {
  font-size: 36px;
  text-align: center;
  margin: 40px 0;
  padding: 30px;
}
'''
    
    # Guardar theme fijo
    theme_fixed_path = Path("./ppt-gen/themes/mobile-fixed.css")
    with open(theme_fixed_path, 'w', encoding='utf-8') as f:
        f.write(theme_fixed_content)
    
    print("✅ Theme fijo creado: mobile-fixed.css")
    print("   • H1: 48px (fijo)")
    print("   • H2: 40px (fijo)")
    print("   • Párrafos: 32px (fijo)")
    print("   • Padding: 80px 60px (fijo)")
    print()
    
    print("✅ Theme responsive existente: mobile.css")
    print("   • H1: 8vw (~86px responsive)")
    print("   • H2: 6.5vw (~70px responsive)")
    print("   • Párrafos: 5vw (~54px responsive)")
    print("   • Padding: 8vh 5vw (responsive)")
    print("   • Flexbox centrado vertical")
    print()
    
    print("📊 DIFERENCIAS ESPERADAS:")
    print("THEME FIJO:")
    print("   ❌ Texto pequeño (48px máximo)")
    print("   ❌ Espacios en blanco arriba/abajo")
    print("   ❌ No aprovecha el viewport completo")
    print()
    print("THEME RESPONSIVE:")
    print("   ✅ Texto grande (~86px para H1)")
    print("   ✅ Centrado vertical automático")
    print("   ✅ Aprovecha todo el espacio disponible")
    print("   ✅ Escalable a cualquier resolución")
    
    return str(theme_fixed_path)

if __name__ == "__main__":
    create_theme_comparison()
