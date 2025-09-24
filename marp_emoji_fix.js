#!/usr/bin/env node

/**
 * Script personalizado para generar PDFs con MARP
 * Configuración específica para mejorar el renderizado de emojis
 */

const { Marp } = require('@marp-team/marp-core');
const puppeteer = require('puppeteer');
const fs = require('fs').promises;
const path = require('path');

async function generatePdfWithEmojis(markdownPath, outputPath, themePath) {
    try {
        console.log('🚀 Iniciando generación PDF con configuración emoji-optimizada...');
        
        // Leer el archivo markdown
        const markdown = await fs.readFile(markdownPath, 'utf8');
        
        // Leer el tema CSS si existe
        let theme = '';
        if (themePath && await fs.access(themePath).then(() => true).catch(() => false)) {
            theme = await fs.readFile(themePath, 'utf8');
        }
        
        // Configurar Marp
        const marp = new Marp({
            html: true,
            container: false
        });
        
        if (theme) {
            marp.themeSet.add(theme);
            marp.use({ theme: 'mobile' });
        }
        
        // Renderizar markdown a HTML
        const { html, css } = marp.render(markdown);
        
        // HTML completo con configuración optimizada para emojis
        const fullHtml = `
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        ${css}
        
        /* Configuración específica para emojis */
        * {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", Roboto, Helvetica, Arial, sans-serif;
            text-rendering: optimizeLegibility;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
        }
        
        /* Forzar renderizado correcto de emojis */
        li, p, h1, h2, h3 {
            font-variant-emoji: emoji;
            font-feature-settings: "liga", "clig", "calt";
        }
    </style>
</head>
<body>
    ${html}
</body>
</html>`;
        
        // Configurar Puppeteer con opciones optimizadas
        const browser = await puppeteer.launch({
            headless: 'new',
            args: [
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-accelerated-2d-canvas',
                '--no-first-run',
                '--no-zygote',
                '--single-process',
                '--disable-gpu',
                '--font-render-hinting=none'  // Mejora renderizado de fuentes
            ]
        });
        
        const page = await browser.newPage();
        
        // Configurar viewport para mobile
        await page.setViewport({
            width: 1080,
            height: 1920,
            deviceScaleFactor: 1
        });
        
        // Cargar HTML
        await page.setContent(fullHtml, {
            waitUntil: 'networkidle0',
            timeout: 30000
        });
        
        // Esperar a que las fuentes se carguen completamente
        await page.evaluateHandle('document.fonts.ready');
        
        // Generar PDF
        await page.pdf({
            path: outputPath,
            width: '1080px',
            height: '1920px',
            printBackground: true,
            preferCSSPageSize: true,
            margin: { top: 0, right: 0, bottom: 0, left: 0 }
        });
        
        await browser.close();
        
        console.log('✅ PDF generado exitosamente:', outputPath);
        return true;
        
    } catch (error) {
        console.error('❌ Error generando PDF:', error);
        return false;
    }
}

// Ejecutar si se llama directamente
if (require.main === module) {
    const args = process.argv.slice(2);
    if (args.length < 2) {
        console.log('Uso: node marp_emoji_fix.js <markdown_path> <output_path> [theme_path]');
        process.exit(1);
    }
    
    const [markdownPath, outputPath, themePath] = args;
    generatePdfWithEmojis(markdownPath, outputPath, themePath)
        .then(success => process.exit(success ? 0 : 1));
}

module.exports = { generatePdfWithEmojis };
