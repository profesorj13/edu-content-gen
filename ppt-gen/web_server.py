#!/usr/bin/env python3
"""
Servidor web simple para el Generador de Presentaciones MARP
Proporciona una interfaz web básica para generar presentaciones
"""

import os
import json
import tempfile
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from marp_generator import MarpPresentationGenerator, check_dependencies
import cgi

class MarpWebHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Manejar peticiones GET"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            self.serve_index()
        elif parsed_path.path == '/status':
            self.serve_status()
        elif parsed_path.path.startswith('/output/'):
            self.serve_file()
        else:
            self.send_error(404, "Página no encontrada")
    
    def do_POST(self):
        """Manejar peticiones POST"""
        if self.path == '/generate':
            self.handle_generate()
        else:
            self.send_error(404, "Endpoint no encontrado")
    
    def serve_index(self):
        """Servir página principal"""
        html = """
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Generador MARP - Interfaz Web</title>
            <style>
                body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
                .container { background: #f5f5f5; padding: 20px; border-radius: 8px; }
                .form-group { margin-bottom: 15px; }
                label { display: block; margin-bottom: 5px; font-weight: bold; }
                input, textarea, select { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
                textarea { height: 100px; resize: vertical; }
                button { background: #007cba; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
                button:hover { background: #005a87; }
                .result { margin-top: 20px; padding: 15px; background: #e8f5e8; border-radius: 4px; }
                .error { background: #f8e8e8; color: #d00; }
            </style>
        </head>
        <body>
            <h1>🎓 Generador de Presentaciones MARP</h1>
            <div class="container">
                <form id="generateForm">
                    <div class="form-group">
                        <label for="title">Título de la presentación:</label>
                        <input type="text" id="title" name="title" required value="Mi Presentación">
                    </div>
                    
                    <div class="form-group">
                        <label for="theme">Tema:</label>
                        <select id="theme" name="theme">
                            <option value="default">Default</option>
                            <option value="gaia">Gaia</option>
                            <option value="uncover">Uncover</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="slides">Contenido de diapositivas (JSON):</label>
                        <textarea id="slides" name="slides" required>[
    {"tipo": "index", "titulo": "Agenda", "contenido": ["Punto 1", "Punto 2", "Punto 3"]},
    {"tipo": "text_image", "titulo": "Contenido", "contenido": "Aquí va el contenido de la diapositiva"}
]</textarea>
                    </div>
                    
                    <button type="submit">🚀 Generar Presentación</button>
                </form>
                
                <div id="result" style="display: none;"></div>
            </div>
            
            <script>
                document.getElementById('generateForm').addEventListener('submit', async (e) => {
                    e.preventDefault();
                    
                    const formData = new FormData(e.target);
                    const data = {
                        title: formData.get('title'),
                        theme: formData.get('theme'),
                        slides: JSON.parse(formData.get('slides'))
                    };
                    
                    const resultDiv = document.getElementById('result');
                    resultDiv.style.display = 'block';
                    resultDiv.innerHTML = '⏳ Generando presentación...';
                    resultDiv.className = '';
                    
                    try {
                        const response = await fetch('/generate', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify(data)
                        });
                        
                        const result = await response.json();
                        
                        if (result.success) {
                            resultDiv.className = 'result';
                            resultDiv.innerHTML = `
                                <h3>✅ ¡Presentación generada exitosamente!</h3>
                                <p><strong>Archivos generados:</strong></p>
                                <ul>
                                    <li><a href="${result.markdown_path}" target="_blank">📄 Archivo Markdown</a></li>
                                    <li><a href="${result.pdf_path}" target="_blank">📋 Archivo PDF</a></li>
                                    <li>🖼️ ${result.image_count} imágenes generadas</li>
                                </ul>
                            `;
                        } else {
                            throw new Error(result.error || 'Error desconocido');
                        }
                    } catch (error) {
                        resultDiv.className = 'result error';
                        resultDiv.innerHTML = `<h3>❌ Error:</h3><p>${error.message}</p>`;
                    }
                });
            </script>
        </body>
        </html>
        """
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def serve_status(self):
        """Servir estado del sistema"""
        deps = check_dependencies()
        status = {
            'status': 'ok' if all(deps.values()) else 'error',
            'dependencies': deps,
            'message': 'Sistema funcionando correctamente' if all(deps.values()) else 'Faltan dependencias'
        }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(status, indent=2).encode('utf-8'))
    
    def handle_generate(self):
        """Manejar generación de presentación"""
        try:
            # Leer datos del POST
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            # Crear generador
            generator = MarpPresentationGenerator(
                theme=data.get('theme', 'default'),
                paginate=True
            )
            
            # Procesar diapositivas
            for slide in data.get('slides', []):
                if slide['tipo'] == 'index':
                    generator.add_index_slide(slide['titulo'], slide['contenido'])
                elif slide['tipo'] == 'text_image':
                    generator.add_text_image_slide(
                        slide['titulo'], 
                        slide['contenido'], 
                        slide.get('imagen')
                    )
                elif slide['tipo'] == 'image_only':
                    generator.add_image_slide(
                        slide['titulo'], 
                        slide.get('imagen', ''), 
                        slide.get('contenido', '')
                    )
            
            # Generar presentación
            output_name = data.get('title', 'presentacion').replace(' ', '_').lower()
            result = generator.generate_complete_presentation('./output', output_name)
            
            if result['success']:
                response = {
                    'success': True,
                    'markdown_path': f"/output/{os.path.basename(result['markdown_path'])}",
                    'pdf_path': f"/output/{os.path.basename(result['pdf_path'])}",
                    'image_count': len(result['image_files']),
                    'message': 'Presentación generada exitosamente'
                }
            else:
                response = {
                    'success': False,
                    'error': 'Error al generar la presentación'
                }
            
        except Exception as e:
            response = {
                'success': False,
                'error': str(e)
            }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response, indent=2).encode('utf-8'))
    
    def serve_file(self):
        """Servir archivos del directorio output"""
        try:
            file_path = '.' + self.path
            if os.path.exists(file_path) and os.path.isfile(file_path):
                with open(file_path, 'rb') as f:
                    content = f.read()
                
                # Determinar tipo de contenido
                if file_path.endswith('.pdf'):
                    content_type = 'application/pdf'
                elif file_path.endswith('.png'):
                    content_type = 'image/png'
                elif file_path.endswith('.md'):
                    content_type = 'text/markdown; charset=utf-8'
                else:
                    content_type = 'application/octet-stream'
                
                self.send_response(200)
                self.send_header('Content-type', content_type)
                self.send_header('Content-Length', str(len(content)))
                self.end_headers()
                self.wfile.write(content)
            else:
                self.send_error(404, "Archivo no encontrado")
        except Exception as e:
            self.send_error(500, f"Error al servir archivo: {str(e)}")

def run_server(port=8080):
    """Ejecutar servidor web"""
    # Crear directorio output si no existe
    os.makedirs('./output', exist_ok=True)
    
    server_address = ('', port)
    httpd = HTTPServer(server_address, MarpWebHandler)
    
    print(f"🌐 Servidor web iniciado en http://localhost:{port}")
    print(f"📊 Estado del sistema: http://localhost:{port}/status")
    print(f"🛑 Presiona Ctrl+C para detener el servidor")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Servidor detenido por el usuario")
        httpd.shutdown()

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run_server(port)
