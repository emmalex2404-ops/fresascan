#!/usr/bin/env bash
# instalar.sh - Prepara el entorno de FresaScan en el Arduino UNO Q (Debian, ARM64).
# Ejecutar CON INTERNET (antes de activar el Access Point), desde la carpeta del proyecto:
#     cd ~/fresascan && bash sistema/instalar.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PROYECTO="$(pwd)"

echo "==> Arquitectura: $(uname -m)  (se espera aarch64)"
echo "==> Python: $(python3 --version)"

echo "==> Paquetes del sistema"
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip sqlite3 curl

echo "==> Entorno virtual en $PROYECTO/.venv"
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip wheel
pip install -r requirements.txt

echo "==> Tailwind local (el celular no tendrá internet en la red de la placa)"
mkdir -p static/vendor static/subidas static/resultados modelos datos
curl -fsSL https://cdn.tailwindcss.com/3.4.16 -o static/vendor/tailwind.js \
  || curl -fsSL https://cdn.tailwindcss.com -o static/vendor/tailwind.js
ls -lh static/vendor/tailwind.js

echo "==> Verificación de librerías"
python - <<'EOF'
import cv2, flask, numpy, onnxruntime, sqlite3
print("OpenCV      ", cv2.__version__)
print("Flask       ", flask.__version__ if hasattr(flask, "__version__") else "ok")
print("NumPy       ", numpy.__version__)
print("ONNX Runtime", onnxruntime.__version__, onnxruntime.get_available_providers())
print("SQLite      ", sqlite3.sqlite_version)
EOF

echo "==> Base de datos"
python database.py

if [ ! -f modelos/mancha_angular.onnx ]; then
  echo "AVISO: falta modelos/mancha_angular.onnx. Cópialo desde tu PC con scp antes de arrancar."
fi
echo "Listo."
