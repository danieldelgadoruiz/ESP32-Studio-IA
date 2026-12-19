@echo off
setlocal EnableExtensions
title ESP32 Studio IA
pushd "%~dp0."

echo ==========================================================
echo    ESP32 Studio IA
echo ==========================================================
echo.

rem ---------- 1. Buscar un Python 3.10 o superior ----------
set "PYCMD="
for %%C in ("py -3" "python" "python3") do (
    if not defined PYCMD (
        %%~C -c "import sys;raise SystemExit(0 if sys.version_info>=(3,10) else 1)" >nul 2>&1
        if not errorlevel 1 set "PYCMD=%%~C"
    )
)

if not defined PYCMD goto :sinpython

echo Python encontrado:
%PYCMD% -c "import sys;print('   version', sys.version.split()[0]);print('   ruta   ', sys.executable)"
echo.

rem ---------- 2. Entorno virtual ----------
set "VPY=.venv\Scripts\python.exe"

if exist "%VPY%" goto :tengo_venv

echo Creando el entorno virtual (solo la primera vez)...
%PYCMD% -m venv .venv
if errorlevel 1 goto :sin_venv
echo Entorno virtual creado.
goto :instalar

:tengo_venv
echo Entorno virtual encontrado.

:instalar
"%VPY%" -c "import streamlit" >nul 2>&1
if not errorlevel 1 goto :arrancar

echo Instalando dependencias (puede tardar unos minutos)...
"%VPY%" -m pip install --upgrade pip --quiet
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 goto :error_pip

:arrancar
echo.
echo Abriendo la aplicacion en el navegador...
echo Para cerrarla, pulsa Ctrl+C en esta ventana.
echo.
"%VPY%" -m streamlit run app.py
goto :fin

rem ---------- Alternativas y errores ----------
:sin_venv
echo.
echo [AVISO] No se pudo crear el entorno virtual.
echo Se intentara usar el Python del sistema.
echo.
%PYCMD% -m pip install -r requirements.txt
if errorlevel 1 goto :error_pip
%PYCMD% -m streamlit run app.py
goto :fin

:error_pip
echo.
echo [ERROR] No se pudieron instalar las dependencias.
echo   - Revisa la conexion a internet
echo   - Si estas en una red corporativa, prueba con datos moviles
echo   - Ejecuta este archivo como administrador
echo.
pause
goto :fin

:sinpython
echo.
echo [ERROR] No se encontro Python 3.10 o superior en este equipo.
echo.
echo  1. Descargalo de: https://www.python.org/downloads/windows/
echo  2. En la PRIMERA pantalla del instalador marca la casilla
echo     "Add python.exe to PATH"
echo  3. Reinicia el equipo y vuelve a ejecutar este archivo
echo.
echo Si ya lo tienes instalado, abre el Simbolo del sistema y escribe:
echo     py --version
echo.
echo Si eso funciona, ejecuta este archivo con:
echo     py run.bat
echo.
pause
goto :fin

:fin
popd
endlocal
