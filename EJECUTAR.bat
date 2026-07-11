@echo off
cd /d "%~dp0"

:: Verificar que Python este instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en el PATH.
    echo Descargalo desde https://www.python.org
    pause
    exit /b 1
)

:: Verificar dependencias
python -c "import pdfplumber, openpyxl" >nul 2>&1
if errorlevel 1 (
    echo Instalando dependencias necesarias...
    pip install -r requirements.txt
    echo.
)

:: Instalar tkinterdnd2 para arrastrar archivos (opcional)
python -c "import tkinterdnd2" >nul 2>&1
if errorlevel 1 (
    echo Instalando soporte de arrastre de archivos...
    pip install tkinterdnd2
    echo.
)

:: Lanzar la aplicacion sin ventana de consola
start "" pythonw "%~dp0VERIFICADOR.pyw"
