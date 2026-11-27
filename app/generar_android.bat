@echo off
title EDO Paso a Paso - preparar Android
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\nodejs"

echo ============================================
echo   EDO Paso a Paso - preparar la app Android
echo ============================================
echo.
echo Requisito: Android Studio instalado (version Otter 2025.2.1 o mas nueva).
echo.

where node >nul 2>nul
if errorlevel 1 (
    echo Falta Node.js. Primero ejecuta instalar_y_probar.bat
    pause
    exit /b 1
)

if not exist node_modules (
    echo Instalando dependencias...
    call npm install || goto error
)

echo [1/3] Compilando la app web...
call npm run build || goto error
echo.

if not exist android (
    echo [2/3] Creando el proyecto Android (solo la primera vez)...
    call npx cap add android || goto error
) else (
    echo [2/3] Actualizando el proyecto Android...
)
call npx cap sync android || goto error
echo.

echo [3/3] Abriendo Android Studio...
echo       La primera vez tarda varios minutos descargando componentes (Gradle).
echo       Cuando termine, conecta tu telefono por USB y presiona el boton Run (triangulo verde).
call npx cap open android || goto error_studio
echo.
pause
exit /b 0

:error_studio
echo.
echo No se encontro Android Studio. Si ya lo instalaste en otra carpeta, abrelo
echo y usa File ^> Open para abrir la carpeta "android" que esta junto a este archivo.
pause
exit /b 1

:error
echo.
echo Ocurrio un error. Revisa el mensaje de arriba (o enviaselo a Claude).
pause
exit /b 1
