@echo off
title EDO Paso a Paso - publicar la version web
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\nodejs"

echo ======================================================
echo   Publicar la app en internet (Cloudflare Pages)
echo ======================================================
echo.

if not exist "..\servidor-ia\node_modules" (
    echo Primero ejecuta ..\servidor-ia\desplegar.bat (instala la herramienta de Cloudflare).
    pause
    exit /b 1
)
if not exist node_modules (
    echo Instalando dependencias de la app...
    call npm install || goto error
)

echo [1/3] Compilando la app...
call npm run build || goto error

cd /d "%~dp0..\servidor-ia"

echo.
echo [2/3] Creando el proyecto en Cloudflare Pages (solo la primera vez)...
call npx wrangler pages project create edo-paso-a-paso --production-branch main >nul 2>nul
echo       Listo (si ya existia, se reutiliza).

echo.
echo [3/3] Subiendo la app...
call npx wrangler pages deploy "%~dp0dist" --project-name edo-paso-a-paso --branch main --commit-dirty=true || goto error

echo.
echo ======================================================
echo   Listo. Tu app esta en:  https://edo-paso-a-paso.pages.dev
echo   (la primera vez puede tardar 1 o 2 minutos en abrir)
echo   Funciona aunque apagues tu computadora.
echo ======================================================
pause
exit /b 0

:error
echo.
echo Ocurrio un error. Revisa el mensaje de arriba (o enviaselo a Claude).
pause
exit /b 1
