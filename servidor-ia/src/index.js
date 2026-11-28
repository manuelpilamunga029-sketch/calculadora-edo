// Servidor intermedio entre la app y Gemini (Cloudflare Worker).
//
// ¿Por qué existe? La clave de la API de Gemini NO puede ir dentro de la app:
// cualquiera podría sacarla del APK y gastar tu cuota. Aquí la clave vive como
// "secreto" de Cloudflare, y además se limita cuántas preguntas hace cada usuario.
//
// La app envía la ecuación, los pasos ya resueltos por SymPy y la pregunta.
// Gemini solo EXPLICA: los pasos verificados se le dan como verdad.

const MAX_PREGUNTA = 600;          // caracteres
const MAX_HISTORIAL = 10;          // mensajes anteriores que se reenvían
const MAX_CUERPO = 30000;          // bytes del JSON recibido

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};

function responder(datos, estado = 200) {
  return new Response(JSON.stringify(datos), {
    status: estado,
    headers: { "Content-Type": "application/json; charset=utf-8", ...CORS },
  });
}

const INSTRUCCIONES = `Eres un tutor de ecuaciones diferenciales dentro de la app "EDO Paso a Paso".
Respondes en español, con tono cercano y claro, para estudiantes universitarios.

Recibirás un ejercicio ya resuelto: la ecuación, el método usado y los pasos.
Esos pasos los calculó y COMPROBÓ un sistema de álgebra computacional, así que son correctos:
- Úsalos como referencia y no los contradigas. Si tu cálculo da otra cosa, el error es tuyo.
- Explica el PORQUÉ de cada idea, no solo el qué.
- Si te preguntan por un paso, explica ese paso concreto del ejercicio.

Formato:
- Respuestas breves: como máximo unas 180 palabras, salvo que pidan más detalle.
- Escribe las fórmulas en LaTeX entre $...$ (en línea) o $$...$$ (aparte).
- Puedes usar **negritas** y listas cortas con guiones.

Si la pregunta no tiene que ver con matemáticas o con este ejercicio, di amablemente
que solo ayudas con ecuaciones diferenciales y el ejercicio actual.`;

function texto(valor, max) {
  return typeof valor === "string" ? valor.slice(0, max) : "";
}

// Convierte el ejercicio en un texto de contexto para el modelo.
export function describirEjercicio(ej) {
  const lineas = [`Ecuación: ${texto(ej.ecuacion, 300)}`];
  if (ej.metodo) lineas.push(`Método usado: ${texto(ej.metodo, 60)}`);
  if (Array.isArray(ej.condicion) && (ej.condicion.length === 2 || ej.condicion.length === 3)) {
    const [a, b, c] = ej.condicion.map((v) => texto(String(v), 20));
    lineas.push(`Condición inicial: y(${a}) = ${b}` + (c ? `, y'(${a}) = ${c}` : ""));
  }
  const pasos = Array.isArray(ej.pasos) ? ej.pasos.slice(0, 20) : [];
  pasos.forEach((p, i) => {
    lineas.push(`Paso ${i + 1}. ${texto(p?.titulo, 120)}: ${texto(p?.explicacion, 600)}` +
                (p?.latex ? ` Fórmula: ${texto(p.latex, 600)}` : ""));
  });
  if (ej.solucion_general) lineas.push(`Solución general: ${texto(ej.solucion_general, 400)}`);
  if (ej.solucion_particular) lineas.push(`Solución particular: ${texto(ej.solucion_particular, 400)}`);
  return lineas.join("\n");
}

// Arma la conversación en el formato de la API de Gemini.
export function armarContenido(cuerpo) {
  const contenido = [
    { role: "user", parts: [{ text: "Este es el ejercicio que estoy estudiando:\n" + describirEjercicio(cuerpo) }] },
    { role: "model", parts: [{ text: "Entendido. ¿Qué duda tienes sobre este ejercicio?" }] },
  ];
  const historial = Array.isArray(cuerpo.historial) ? cuerpo.historial.slice(-MAX_HISTORIAL) : [];
  for (const m of historial) {
    const t = texto(m?.texto, 2000);
    if (!t) continue;
    contenido.push({ role: m.rol === "ia" ? "model" : "user", parts: [{ text: t }] });
  }
  contenido.push({ role: "user", parts: [{ text: texto(cuerpo.pregunta, MAX_PREGUNTA) }] });
  return contenido;
}

// Llamada genérica a Gemini. Devuelve { texto } o { error, estado }.
async function llamarGemini(peticion, env) {
  const modelo = env.MODELO || "gemini-3.5-flash-lite";
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${modelo}:generateContent`;
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
    body: JSON.stringify(peticion),
  });
  if (r.status === 429) {
    return { error: "La IA está recibiendo muchas solicitudes. Intenta de nuevo en un minuto.", estado: 503 };
  }
  if (!r.ok) {
    console.log("Gemini respondió", r.status, (await r.text()).slice(0, 500));
    return { error: "No pude obtener respuesta de la IA en este momento.", estado: 502 };
  }
  const datos = await r.json();
  const partes = datos?.candidates?.[0]?.content?.parts ?? [];
  return { texto: partes.map((p) => p.text ?? "").join("").trim() };
}

async function preguntarAGemini(cuerpo, env) {
  const r = await llamarGemini({
    systemInstruction: { parts: [{ text: INSTRUCCIONES }] },
    contents: armarContenido(cuerpo),
    generationConfig: { temperature: 0.4, maxOutputTokens: 1024 },
  }, env);
  if (r.error) return r;
  if (!r.texto) {
    return { error: "La IA no dio una respuesta para esa pregunta. Prueba a reformularla.", estado: 502 };
  }
  return { respuesta: r.texto };
}

// ---------------------------------------------------------------------------
// Leer una ecuación desde una foto
// ---------------------------------------------------------------------------

const MAX_IMAGEN = 2_500_000;      // caracteres de la imagen en base64 (~1,8 MB)
const TIPOS_IMAGEN = ["image/jpeg", "image/png", "image/webp"];

export const INSTRUCCIONES_FOTO = `Eres el lector de fotos de la app "EDO Paso a Paso".
Mira la imagen (puede ser letra a mano, un libro, una pizarra o una captura) y busca una
ecuación diferencial ordinaria de primer o de segundo orden.

Transcríbela al formato de texto que entiende la app:
- Derivada: y' (o dy/dx); segunda derivada: y''. Forma con diferenciales: M dx + N dy = 0,
  tal como esté escrita.
- Potencias con ^ : x^2, y^(1/2). Multiplicación con * o con espacio: 2*x*y o 2x y.
- Funciones: sin, cos, tan, ln, exp(...) o e^(...), sqrt(...).
- Usa solo las variables x e y. Si la imagen usa otra variable independiente (por ejemplo t),
  cámbiala por x y dilo en "nota".
- Si hay una condición inicial y(a) = b, ponla en "condicion" como ["a", "b"].
  Si además hay y'(a) = c (ecuaciones de segundo orden), ponla como ["a", "b", "c"].
- Si hay varias ecuaciones, toma la primera y dilo en "nota".

Responde SOLO con este JSON, sin texto adicional:
{"encontrada": true o false, "ecuacion": "texto de la ecuación", "condicion": null, ["a", "b"] o ["a", "b", "c"], "nota": "comentario breve o cadena vacía"}`;

// Revisa y limpia lo que devolvió el modelo (nunca se confía en su formato).
export function interpretarLectura(textoModelo) {
  let datos;
  try {
    const limpio = textoModelo.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "");
    datos = JSON.parse(limpio);
  } catch {
    return { encontrada: false, nota: "No pude interpretar la respuesta de la IA." };
  }
  const ecuacion = texto(datos?.ecuacion, 300).trim();
  if (!datos?.encontrada || !ecuacion || !ecuacion.includes("=")) {
    return { encontrada: false, nota: texto(datos?.nota, 300) || "No encontré una ecuación diferencial en la foto." };
  }
  let condicion = null;
  if (Array.isArray(datos.condicion) && (datos.condicion.length === 2 || datos.condicion.length === 3)) {
    condicion = datos.condicion.map((v) => texto(String(v ?? ""), 20).trim());
    if (!condicion[0] || !condicion[1]) condicion = null;
    else if (condicion.length === 3 && !condicion[2]) condicion = condicion.slice(0, 2);
  }
  return { encontrada: true, ecuacion, condicion, nota: texto(datos?.nota, 300) };
}

async function leerFoto(cuerpo, env) {
  const r = await llamarGemini({
    contents: [{ role: "user", parts: [
      { inlineData: { mimeType: cuerpo.tipo, data: cuerpo.imagen } },
      { text: INSTRUCCIONES_FOTO },
    ] }],
    generationConfig: { temperature: 0, maxOutputTokens: 400, responseMimeType: "application/json" },
  }, env);
  if (r.error) return r;
  return { lectura: interpretarLectura(r.texto || "") };
}

// ---------------------------------------------------------------------------

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") return new Response(null, { headers: CORS });

    const { pathname } = new URL(request.url);
    if (request.method === "GET" && pathname === "/") {
      return responder({ servicio: "EDO Paso a Paso - IA", ok: true, configurado: !!env.GEMINI_API_KEY });
    }
    const rutas = ["/preguntar", "/leer-foto"];
    if (request.method !== "POST" || !rutas.includes(pathname)) {
      return responder({ error: "Ruta no encontrada." }, 404);
    }
    if (!env.GEMINI_API_KEY) {
      return responder({ error: "El servidor no tiene configurada la clave de Gemini." }, 500);
    }

    // Límite por usuario (por dirección IP): evita que alguien agote la cuota.
    if (env.LIMITADOR) {
      const ip = request.headers.get("CF-Connecting-IP") || "desconocida";
      const { success } = await env.LIMITADOR.limit({ key: ip });
      if (!success) {
        return responder({ error: "Hiciste muchas solicitudes seguidas. Espera un minuto e intenta otra vez." }, 429);
      }
    }

    const esFoto = pathname === "/leer-foto";
    const crudo = await request.text();
    if (crudo.length > (esFoto ? MAX_IMAGEN + 1000 : MAX_CUERPO)) {
      return responder({ error: esFoto ? "La foto es demasiado grande." : "La solicitud es demasiado grande." }, 413);
    }
    let cuerpo;
    try {
      cuerpo = JSON.parse(crudo);
    } catch {
      return responder({ error: "Solicitud inválida." }, 400);
    }

    if (esFoto) {
      if (!TIPOS_IMAGEN.includes(cuerpo?.tipo) || typeof cuerpo?.imagen !== "string" ||
          !/^[A-Za-z0-9+/=]+$/.test(cuerpo.imagen.slice(0, 200))) {
        return responder({ error: "Envía una imagen JPG, PNG o WEBP." }, 400);
      }
    } else if (!texto(cuerpo?.pregunta, MAX_PREGUNTA).trim()) {
      return responder({ error: "Escribe una pregunta." }, 400);
    }

    try {
      const r = esFoto ? await leerFoto(cuerpo, env) : await preguntarAGemini(cuerpo, env);
      if (r.error) return responder({ error: r.error }, r.estado);
      return responder(esFoto ? r.lectura : { respuesta: r.respuesta });
    } catch (e) {
      console.log("Fallo al llamar a Gemini:", e?.message);
      return responder({ error: "No pude conectar con la IA. Intenta de nuevo." }, 502);
    }
  },
};
