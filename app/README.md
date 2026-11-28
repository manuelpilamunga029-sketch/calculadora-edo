# EDO Paso a Paso — la app

Interfaz en React que ejecuta el motor de Python (`../*.py`) dentro del teléfono con
**Pyodide**. Funciona **sin internet** y sin servidor: Python, SymPy y el motor viajan dentro de la app.

## Cómo está armada

| Archivo | Qué hace |
| --- | --- |
| `src/App.jsx` | La pantalla: entrada, teclado matemático, método, condición inicial y pasos |
| `src/estilos.css` | Estilos (pensados primero para el teléfono) |
| `src/motor.worker.js` | Web Worker: carga Pyodide, SymPy y el motor en segundo plano para que la app no se congele |
| `src/FotoEcuacion.jsx` | Botón "Desde una foto": la IA lee la ecuación de una imagen |
| `src/ChatIA.jsx` | Chat "Pregúntale a la IA" debajo de los pasos |
| `src/config.js` | Dirección del servidor de IA (vacía = chat oculto) |
| `src/motor.js` | Comunicación con el worker, con límite de 25 s y reinicio si Python se cuelga |
| `src/puente.py` | Funciones de Python que llama la app: `resolver()` y `vista_previa()` |
| `scripts/preparar.mjs` | Antes de cada `dev`/`build` copia Pyodide y los `.py` de la carpeta de arriba a `public/` |
| `public/wheels/` | SymPy y mpmath empaquetados, para no descargarlos de internet |
| `capacitor.config.json` | Configuración de Android (nombre e identificador de la app) |

El motor de Python tiene **una sola copia**: la carpeta de arriba (`calculadora-edo/`).
Si cambias o agregas un método, la app lo toma en el siguiente `npm run dev` o `npm run build`.
Si agregas un archivo `.py` nuevo, añádelo también a la lista `MOTOR` en `scripts/preparar.mjs`
y en `src/motor.worker.js`.

## Requisitos (una sola vez)

1. **Node.js** (versión LTS): https://nodejs.org
2. En PowerShell, dentro de esta carpeta `app`:

   ```
   npm install
   ```

## Probarla en la computadora

```
npm run dev
```

Abre en el navegador la dirección que aparece (`http://localhost:5173`).
La primera carga tarda unos segundos mientras se prepara Python.

**En tu teléfono, sin instalar nada:** conecta el teléfono a la misma red wifi y abre la
dirección `Network` que muestra `npm run dev` (algo como `http://192.168.1.20:5173`).
Si no carga, permite Node.js en el firewall de Windows cuando lo pregunte.

## Publicar la versión web

Doble clic en **`publicar_web.bat`**: compila la app y la sube a Cloudflare Pages.
Queda en **https://edo-paso-a-paso.pages.dev** y funciona aunque tu computadora esté apagada.
Repítelo cada vez que quieras publicar cambios.

## Generar la app de Android

Requiere **Android Studio**: https://developer.android.com/studio

1. Crear el proyecto Android (solo la primera vez):

   ```
   npm run android:crear
   ```

2. Cada vez que quieras probar en el teléfono:

   ```
   npm run android
   ```

   Se abre Android Studio. Conecta el teléfono por USB (con la depuración USB activada)
   y presiona el botón ▶ Run.

Para publicar en Play Store: en Android Studio, **Build → Generate Signed App Bundle**.
Guarda bien la clave (keystore): sin ella no podrás publicar actualizaciones.

> El identificador `com.edopasoapaso.app` de `capacitor.config.json` no se puede cambiar
> después de publicar. Si quieres otro, cámbialo antes de `npm run android:crear`.
