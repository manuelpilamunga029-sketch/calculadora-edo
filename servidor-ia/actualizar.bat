@echo off
title EDO Paso a Paso - actualizar el servidor de IA
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\nodejs"
echo Publicando la version nueva del servidor de IA...
echo (La clave de Gemini ya guardada se conserva; no hay que pegarla otra vez.)
echo.
call npx wrangler deploy
echo.
pause
