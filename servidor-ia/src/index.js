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
  if (Array.isArray(ej.condicion) && ej.condicion.length === 2) {
    lineas.push(`Condición inicial: y(${texto(String(ej.condicion[0]), 20)}) = ${texto(String(ej.condicion[1]), 20)}`);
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

async function preguntarAGemini(cuerpo, env) {
  const modelo = env.MODELO || "gemini-3.5-flash-lite";
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${modelo}:generateContent`;
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
    body: JSON.stringify({
      systemInstruction: { parts: [{ text: INSTRUCCIONES }] },
      contents: armarContenido(cuerpo),
      generationConfig: { temperature: 0.4, maxOutputTokens: 1024 },
    }),
  });
  if (r.status === 429) {
    return { error: "La IA está recibiendo muchas preguntas. Intenta de nuevo en un minuto.", estado: 503 };
  }
  if (!r.ok) {
    console.log("Gemini respondió", r.status, (await r.text()).slice(0, 500));
    return { error: "No pude obtener respuesta de la IA en este momento.", estado: 502 };
  }
  const datos = await r.json();
  const partes = datos?.candidates?.[0]?.content?.parts ?? [];
  const respuesta = partes.map((p) => p.text ?? "").join("").trim();
  if (!respuesta) {
    return { error: "La IA no dio una respuesta para esa pregunta. Prueba a reformularla.", estado: 502 };
  }
  return { respuesta };
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") return new Response(null, { headers: CORS });

    const { pathname } = new URL(request.url);
    if (request.method === "GET" && pathname === "/") {
      return responder({ servicio: "EDO Paso a Paso - IA", ok: true, configurado: !!env.GEMINI_API_KEY });
    }
    if (request.method !== "POST" || pathname !== "/preguntar") {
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
        return responder({ error: "Hiciste muchas preguntas seguidas. Espera un minuto e intenta otra vez." }, 429);
      }
    }

    const crudo = await request.text();
    if (crudo.length > MAX_CUERPO) return responder({ error: "La solicitud es demasiado grande." }, 413);
    let cuerpo;
    try {
      cuerpo = JSON.parse(crudo);
    } catch {
      return responder({ error: "Solicitud inválida." }, 400);
    }
    if (!texto(cuerpo?.pregunta, MAX_PREGUNTA).trim()) {
      return responder({ error: "Escribe una pregunta." }, 400);
    }

    try {
      const r = await preguntarAGemini(cuerpo, env);
      return r.error ? responder({ error: r.error }, r.estado) : responder({ respuesta: r.respuesta });
    } catch (e) {
      console.log("Fallo al llamar a Gemini:", e?.message);
      return responder({ error: "No pude conectar con la IA. Intenta de nuevo." }, 502);
    }
  },
};
