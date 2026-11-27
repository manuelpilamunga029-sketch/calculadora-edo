@echo off
title EDO Paso a Paso - instalar y probar
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\nodejs"

echo ============================================
echo   EDO Paso a Paso - instalar y probar
echo ============================================
echo.

rem Si la app ya esta corriendo (otra ventana abierta), solo se abre en el navegador.
curl -s -o nul --max-time 2 http://localhost:5173 && (
    echo La app ya esta abierta en otra ventana. Abriendola en el navegador...
    start "" http://localhost:5173
    timeout /t 4 >nul
    exit /b 0
)

where node >nul 2>nul
if errorlevel 1 (
    echo [1/3] Node.js no esta instalado. Instalando con winget...
    echo       Si Windows pide permiso de administrador, acepta.
    winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements
    set "PATH=%PATH%;%ProgramFiles%\nodejs"
) else (
    echo [1/3] Node.js ya esta instalado.
)

where node >nul 2>nul
if errorlevel 1 (
    echo.
    echo No se pudo instalar Node.js. Instalalo desde https://nodejs.org y vuelve a abrir este archivo.
    pause
    exit /b 1
)
node -v
echo.

echo [2/3] Instalando dependencias de la app (npm install)...
call npm install
if errorlevel 1 (
    echo.
    echo Fallo npm install. Revisa el mensaje de arriba.
    pause
    exit /b 1
)
echo.

echo [3/3] Iniciando la app en http://localhost:5173
echo       Deja esta ventana abierta mientras la usas. Para detenerla: Ctrl+C
echo.
call npm run dev -- --open
pause
