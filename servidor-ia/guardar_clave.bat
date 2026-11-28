@echo off
title EDO Paso a Paso - guardar la clave de Gemini
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\nodejs"

echo ======================================================
echo   Guardar (o cambiar) la clave de Gemini en el servidor
echo ======================================================
echo.
echo 1. Copia tu clave desde https://aistudio.google.com/apikey
echo 2. Cuando aparezca "Enter a secret value", pegala con CLIC DERECHO
echo    (o Ctrl+V) y presiona Enter.
echo.
echo    OJO: por seguridad la clave NO se ve mientras la pegas.
echo    Es normal que la linea quede en blanco o con asteriscos.
echo.
pause
call npx wrangler secret put GEMINI_API_KEY
echo.
pause
