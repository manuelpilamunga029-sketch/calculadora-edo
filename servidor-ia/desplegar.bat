@echo off
title EDO Paso a Paso - publicar el servidor de IA
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\nodejs"

echo ======================================================
echo   Publicar el servidor de IA (Cloudflare Workers)
echo ======================================================
echo.
echo Necesitas:
echo   1. Una cuenta gratuita de Cloudflare (https://dash.cloudflare.com/sign-up)
echo   2. Tu clave de Gemini (https://aistudio.google.com/apikey)
echo.
pause

where node >nul 2>nul
if errorlevel 1 (
    echo Falta Node.js. Primero ejecuta app\instalar_y_probar.bat
    pause
    exit /b 1
)

echo.
echo [1/4] Instalando la herramienta de Cloudflare (wrangler)...
call npm install || goto error

echo.
echo [2/4] Iniciando sesion en Cloudflare. Se abrira el navegador: acepta el permiso.
call npx wrangler login || goto error

echo.
echo [3/4] Publicando el servidor...
echo       Si pregunta por un subdominio "workers.dev", escribe uno (por ejemplo tu nombre).
call npx wrangler deploy || goto error

echo.
echo [4/4] Guardando tu clave de Gemini como secreto.
echo       Pega la clave cuando lo pida y presiona Enter. No se guarda en ningun archivo.
call npx wrangler secret put GEMINI_API_KEY || goto error

echo.
echo ======================================================
echo   Listo. Copia la direccion que termina en .workers.dev
echo   (aparece arriba, en el paso 3) y enviasela a Claude.
echo ======================================================
pause
exit /b 0

:error
echo.
echo Ocurrio un error. Revisa el mensaje de arriba (o enviaselo a Claude).
pause
exit /b 1
