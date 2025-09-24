import requests

# Configurá estos valores
TOKEN = "YOUR_FIGMA_TOKEN_HERE"  # Reemplaza con tu token de Figma

FILE_KEY = "mOQi6vvD9979rScuMnQ6vw" # está en la URL de tu archivo de Figma
NODE_ID = "0:1"           # id del frame que quieras exportar

# Paso 1: exportar frame a PNG
url = f"https://api.figma.com/v1/images/{FILE_KEY}?ids={NODE_ID}&format=png"

headers = {"X-Figma-Token": TOKEN}
resp = requests.get(url, headers=headers)
resp.raise_for_status()

data = resp.json()
image_url = data["images"][NODE_ID]
print("👉 URL firmada para bajar el PNG:", image_url)

# Paso 2: descargar el PNG
img_resp = requests.get(image_url)
with open("output.png", "wb") as f:
    f.write(img_resp.content)

print("✅ Imagen exportada a output.png")
