#!/bin/bash
# Launcher para macOS — doble clic en Finder para abrir la aplicacion
cd "$(dirname "$0")"

echo "=== Verificador de Tickets de Combustible ==="
echo "Verificando dependencias..."

pip3 install -r requirements.txt --quiet 2>/dev/null || \
pip install -r requirements.txt --quiet 2>/dev/null

echo "Iniciando aplicacion..."
python3 VERIFICADOR.pyw 2>/dev/null || python VERIFICADOR.pyw
