@echo off
setlocal

:: ======================================================
::  LexScan - Instalacion y arranque Windows
::  Ejecutar: doble clic en setup.bat
:: ======================================================

set "HOST=127.0.0.1"
set "PORT=8001"
set "APP_URL=http://%HOST%:%PORT%/app"
set "API_URL=http://%HOST%:%PORT%"
set "BACKEND_DIR=%~dp0..\backend"

title LexScan - Instalacion y arranque

echo.
echo  ======================================
echo    LexScan - Lector de Contratos
echo    Instalacion automatica Windows
echo  ======================================
echo.

echo [1/5] Verificando Python...
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado.
    echo Descargalo desde https://python.org y vuelve a ejecutar este script.
    pause
    exit /b 1
)
python --version

echo.
echo [2/5] Instalando dependencias Python...
cd /d "%BACKEND_DIR%"
python -m pip install --upgrade pip
if errorlevel 1 (
    echo [ERROR] No se pudo actualizar pip.
    pause
    exit /b 1
)

python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] No se pudieron instalar las dependencias de backend\requirements.txt.
    pause
    exit /b 1
)
echo [OK] Dependencias instaladas.

echo.
echo [3/5] Verificando Ollama...
where ollama >nul 2>&1
if errorlevel 1 (
    echo [AVISO] Ollama no esta instalado.
    where winget >nul 2>&1
    if errorlevel 1 (
        echo [AVISO] winget no esta disponible para instalar Ollama automaticamente.
        echo Descarga Ollama desde https://ollama.com/download/windows
        echo Luego vuelve a ejecutar este script.
        pause
        exit /b 1
    ) else (
        echo Instalando Ollama con winget...
        winget install --id Ollama.Ollama -e --source winget --accept-package-agreements --accept-source-agreements
        if errorlevel 1 (
            echo [ERROR] No se pudo instalar Ollama con winget.
            echo Descargalo desde https://ollama.com/download/windows y vuelve a ejecutar este script.
            pause
            exit /b 1
        )
        if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
            set "PATH=%LOCALAPPDATA%\Programs\Ollama;%PATH%"
        )
        where ollama >nul 2>&1
        if errorlevel 1 (
            echo [OK] Ollama instalado.
            echo Cierra esta ventana y ejecuta setup.bat otra vez para refrescar el PATH.
            pause
            exit /b 0
        )
    )
) else (
    ollama --version
)

echo.
echo [4/5] Preparando Ollama y modelo mistral...
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo Iniciando servidor Ollama...
    start "Ollama" /B ollama serve
    timeout /t 5 /nobreak >nul
)

ollama pull mistral
if errorlevel 1 (
    echo [ERROR] No se pudo descargar o verificar el modelo mistral.
    echo Revisa tu conexion a internet o ejecuta manualmente: ollama pull mistral
    pause
    exit /b 1
)
echo [OK] Ollama listo.

echo.
echo [5/5] Iniciando LexScan...

netstat -ano | findstr ":%PORT% " | findstr LISTENING >nul 2>&1
if not errorlevel 1 (
    echo [AVISO] El puerto %PORT% ya esta ocupado.
    echo Si LexScan ya esta corriendo, entra a:
    echo   %APP_URL%
    echo.
    echo Si no abre, cierra el proceso que usa el puerto %PORT% o cambia PORT en scripts\setup.bat.
    start "" "%APP_URL%"
    pause
    exit /b 0
)

echo.
echo ======================================
echo  LexScan esta iniciando:
echo.
echo   Aplicacion: %APP_URL%
echo   API:        %API_URL%
echo   Docs:       %API_URL%/docs
echo.
echo  Se abrira el navegador automaticamente.
echo  Presiona Ctrl+C para detener el servidor.
echo ======================================
echo.

start "" powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Sleep -Seconds 3; Start-Process '%APP_URL%'"
python -m uvicorn main:app --host %HOST% --port %PORT% --reload

pause
