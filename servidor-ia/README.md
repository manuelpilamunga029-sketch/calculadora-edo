# Servidor de IA (Cloudflare Workers + Gemini)

Intermediario entre la app y Gemini para el chat **"Pregúntale a la IA"**.

## Por qué hace falta

La clave de la API de Gemini **no puede ir dentro de la app**: cualquiera podría
extraerla del APK y gastar tu cuota. Este servidor guarda la clave como *secreto* de
Cloudflare y además limita a **6 preguntas por minuto** por usuario.

La app le envía la ecuación, los pasos ya verificados por el motor de Python y la
pregunta. Gemini solo **explica**: se le indica que esos pasos son correctos.

## Publicarlo (una sola vez)

1. Crea una cuenta gratuita en Cloudflare: https://dash.cloudflare.com/sign-up
2. Saca tu clave de Gemini en Google AI Studio: https://aistudio.google.com/apikey
3. Doble clic en **`desplegar.bat`** y sigue lo que pide:
   - se abre el navegador para iniciar sesión en Cloudflare
   - publica el servidor y muestra su dirección (`https://...workers.dev`)
   - pide la clave de Gemini: pégala y presiona Enter (no se guarda en ningún archivo)
4. Pon esa dirección en `../app/src/config.js` (`URL_IA`).

Para comprobar que funciona, abre la dirección en el navegador: debe decir `"configurado": true`.

## Archivos

| Archivo | Qué hace |
| --- | --- |
| `src/index.js` | El servidor: `/preguntar` (chat) y `/leer-foto` (lee la ecuación de una foto); limita por usuario y llama a Gemini |
| `wrangler.toml` | Configuración: modelo (`gemini-3.5-flash-lite`) y límite de preguntas |
| `prueba.mjs` | Pruebas sin internet (Gemini simulado): `node prueba.mjs` |
| `desplegar.bat` | Publica el servidor y guarda la clave (la primera vez) |
| `actualizar.bat` | Publica cambios del servidor sin volver a pedir la clave |
| `guardar_clave.bat` | Guarda o cambia la clave de Gemini |

## Costos y privacidad

- El nivel gratuito de Gemini tiene límites más bajos, y en ese nivel Google puede usar
  el contenido para mejorar sus productos. El nivel de pago cobra por uso y no lo hace.
- La política de privacidad de la app en Play Store debe decir que las preguntas del
  chat y el ejercicio se envían a Google Gemini para generar la respuesta.
- Cloudflare Workers tiene un plan gratuito suficiente para empezar.
