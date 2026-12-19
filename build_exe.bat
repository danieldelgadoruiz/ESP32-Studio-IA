@echo off
setlocal EnableExtensions
title Compilar ESP32 Studio IA
pushd "%~dp0."

echo ==========================================================
echo    Compilar ESP32 Studio IA en un .exe
echo ==========================================================
echo.
echo Este proceso tarda entre 5 y 15 minutos y deja el resultado
echo en la carpeta:  dist\ESP32Studio\
echo.
echo Si solo quieres USAR la aplicacion, cierra esta ventana y
echo ejecuta  run.bat  en su lugar.
echo.
pause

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

echo [1/3] Creando el entorno virtual...
%PYCMD% -m venv .venv
if errorlevel 1 goto :sin_venv
goto :deps

:tengo_venv
echo [1/3] Entorno virtual encontrado.

:deps
echo [2/3] Instalando dependencias y PyInstaller...
"%VPY%" -m pip install --upgrade pip --quiet
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 goto :error_pip
"%VPY%" -m pip install pyinstaller
if errorlevel 1 goto :error_pip

rem ---------- 3. Compilar ----------
echo [3/3] Generando el ejecutable...
"%VPY%" -m PyInstaller --noconfirm --clean --onedir --name "ESP32Studio" --collect-all streamlit --collect-all google --collect-all altair --collect-all pyarrow --copy-metadata streamlit --copy-metadata google-genai --copy-metadata pydantic --copy-metadata pydantic-core --copy-metadata pandas --add-data "app.py;." --add-data "core;core" --add-data ".streamlit;.streamlit" launcher.py
if errorlevel 1 goto :error_build

echo.
echo ==========================================================
echo   LISTO
echo ==========================================================
echo El ejecutable esta en:
echo    %CD%\dist\ESP32Studio\ESP32Studio.exe
echo.
echo Para llevarlo a otro equipo, copia TODA la carpeta
echo dist\ESP32Studio (no solo el .exe).
echo.
if exist "dist\ESP32Studio" start "" "%CD%\dist\ESP32Studio"
pause
goto :fin

rem ---------- Alternativas y errores ----------
:sin_venv
echo.
echo [AVISO] No se pudo crear el entorno virtual.
echo Se usara el Python del sistema.
echo.
%PYCMD% -m pip install -r requirements.txt
if errorlevel 1 goto :error_pip
%PYCMD% -m pip install pyinstaller
if errorlevel 1 goto :error_pip
"%PYCMD%" -m PyInstaller --noconfirm --clean --onedir --name "ESP32Studio" --collect-all streamlit --collect-all google --collect-all altair --collect-all pyarrow --copy-metadata streamlit --copy-metadata google-genai --copy-metadata pydantic --copy-metadata pydantic-core --copy-metadata pandas --add-data "app.py;." --add-data "core;core" --add-data ".streamlit;.streamlit" launcher.py
if errorlevel 1 goto :error_build
echo.
echo Listo: %CD%\dist\ESP32Studio\ESP32Studio.exe
pause
goto :fin

:error_pip
echo.
echo [ERROR] No se pudieron instalar las dependencias.
echo Revisa la conexion a internet o ejecuta como administrador.
echo.
pause
goto :fin

:error_build
echo.
echo [ERROR] La compilacion fallo.
echo Prueba a ejecutar  run.bat  primero: si la app funciona,
echo el problema esta solo en PyInstaller.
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
pause
goto :fin

:fin
popd
endlocal
