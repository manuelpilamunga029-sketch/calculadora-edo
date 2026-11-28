// Pruebas del servidor sin internet: se simula la respuesta de Gemini.
// Ejecutar con:  node prueba.mjs
import servidor, { armarContenido, interpretarLectura, describirEjercicio } from "./src/index.js";

let ultimaLlamada = null;
let respuestaGemini = { status: 200, cuerpo: { candidates: [{ content: { parts: [{ text: "Porque $h(y)$ no depende de $x$." }] } }] } };
globalThis.fetch = async (url, opciones) => {
  ultimaLlamada = { url, opciones, cuerpo: JSON.parse(opciones.body) };
  const { status, cuerpo } = respuestaGemini;
  return new Response(JSON.stringify(cuerpo), { status });
};

let permitir = true;
const env = { GEMINI_API_KEY: "clave-de-prueba", MODELO: "gemini-flash-latest",
              LIMITADOR: { limit: async () => ({ success: permitir }) } };

const ejercicio = {
  ecuacion: "y' = x*y", metodo: "separables", condicion: ["0", "2"],
  pasos: [{ titulo: "Separar las variables", explicacion: "Dividimos entre y.", latex: "\\frac{1}{y} dy = x dx" }],
  solucion_general: "y = K e^{x^2/2}",
  historial: [{ rol: "usuario", texto: "hola" }, { rol: "ia", texto: "¡Hola!" }],
  pregunta: "¿Por qué se divide entre y?",
};

async function pedir(cuerpo, metodo = "POST", ruta = "/preguntar") {
  const r = await servidor.fetch(new Request("https://ia.ejemplo/" + ruta.replace(/^\//, ""), {
    method: metodo, headers: { "Content-Type": "application/json", "CF-Connecting-IP": "1.2.3.4" },
    body: metodo === "POST" ? JSON.stringify(cuerpo) : undefined,
  }), env);
  return { estado: r.status, datos: metodo === "OPTIONS" ? null : await r.json(), cors: r.headers.get("Access-Control-Allow-Origin") };
}

const resultados = [];
function revisar(nombre, condicion) { resultados.push([nombre, condicion]); }

let r = await pedir(ejercicio);
revisar("respuesta normal", r.estado === 200 && r.datos.respuesta.includes("$h(y)$") && r.cors === "*");
revisar("usa el modelo configurado", ultimaLlamada.url.includes("gemini-flash-latest:generateContent"));
revisar("envía la clave en la cabecera, no en la URL", ultimaLlamada.opciones.headers["x-goog-api-key"] === "clave-de-prueba" && !ultimaLlamada.url.includes("clave"));
const contexto = ultimaLlamada.cuerpo.contents[0].parts[0].text;
revisar("el contexto incluye ecuación, pasos y condición", contexto.includes("y' = x*y") && contexto.includes("Separar las variables") && contexto.includes("y(0) = 2"));
revisar("historial y pregunta en orden", ultimaLlamada.cuerpo.contents.map((c) => c.role).join(",") === "user,model,user,model,user");
revisar("instrucciones de sistema en español", ultimaLlamada.cuerpo.systemInstruction.parts[0].text.includes("tutor de ecuaciones diferenciales"));

r = await pedir({ ...ejercicio, pregunta: "   " });
revisar("pregunta vacía -> 400", r.estado === 400);

r = await pedir(null, "OPTIONS");
revisar("OPTIONS (CORS) -> 200", r.estado === 200 && r.cors === "*");

r = await pedir(null, "GET", "/");
revisar("GET / indica que está configurado", r.estado === 200 && r.datos.configurado === true);

r = await pedir(ejercicio, "POST", "/otra");
revisar("ruta desconocida -> 404", r.estado === 404);

permitir = false;
r = await pedir(ejercicio);
revisar("límite por usuario -> 429", r.estado === 429 && r.datos.error.includes("minuto"));
permitir = true;

respuestaGemini = { status: 429, cuerpo: {} };
r = await pedir(ejercicio);
revisar("Gemini saturado -> 503 con mensaje claro", r.estado === 503 && r.datos.error.includes("muchas solicitudes"));

respuestaGemini = { status: 200, cuerpo: { candidates: [{ finishReason: "SAFETY" }] } };
r = await pedir(ejercicio);
revisar("respuesta vacía -> 502", r.estado === 502);

const sinClave = { ...env, GEMINI_API_KEY: "" };
const r2 = await servidor.fetch(new Request("https://ia.ejemplo/preguntar", { method: "POST", body: JSON.stringify(ejercicio) }), sinClave);
revisar("sin clave -> 500", r2.status === 500);

const largo = armarContenido({ ...ejercicio, historial: Array.from({ length: 30 }, (_, i) => ({ rol: i % 2 ? "ia" : "usuario", texto: "m" + i })) });
revisar("historial recortado a 10 mensajes", largo.length === 2 + 10 + 1);


// --- Leer foto ------------------------------------------------------------
const foto = { tipo: "image/jpeg", imagen: "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk" };
respuestaGemini = { status: 200, cuerpo: { candidates: [{ content: { parts: [{ text:
  '{"encontrada": true, "ecuacion": "y\' + 2x y = x", "condicion": ["0", "1"], "nota": ""}' }] } }] } };
r = await pedir(foto, "POST", "/leer-foto");
revisar("foto: lee ecuación y condición", r.estado === 200 && r.datos.ecuacion === "y' + 2x y = x" && r.datos.condicion[1] === "1");
revisar("foto: envía la imagen como inlineData", ultimaLlamada.cuerpo.contents[0].parts[0].inlineData.mimeType === "image/jpeg");
revisar("foto: pide respuesta en JSON", ultimaLlamada.cuerpo.generationConfig.responseMimeType === "application/json");

respuestaGemini = { status: 200, cuerpo: { candidates: [{ content: { parts: [{ text:
  '{"encontrada": false, "ecuacion": "", "condicion": null, "nota": "Es una foto de un gato."}' }] } }] } };
r = await pedir(foto, "POST", "/leer-foto");
revisar("foto sin ecuación -> encontrada false con nota", r.estado === 200 && r.datos.encontrada === false && r.datos.nota.includes("gato"));

r = await pedir({ tipo: "application/pdf", imagen: "abc" }, "POST", "/leer-foto");
revisar("foto: tipo no permitido -> 400", r.estado === 400);

r = await pedir({ tipo: "image/png", imagen: "A".repeat(2_600_000) }, "POST", "/leer-foto");
revisar("foto demasiado grande -> 413", r.estado === 413);

revisar("lectura: tolera ```json ...```", interpretarLectura('```json\n{"encontrada":true,"ecuacion":"y\' = x*y","condicion":null,"nota":""}\n```').ecuacion === "y' = x*y");
revisar("lectura: JSON roto -> no encontrada", interpretarLectura("hola").encontrada === false);
revisar("lectura: ecuación sin '=' se descarta", interpretarLectura('{"encontrada":true,"ecuacion":"y\' + y","condicion":null}').encontrada === false);
revisar("lectura: segundo orden con dos condiciones", JSON.stringify(interpretarLectura('{"encontrada":true,"ecuacion":"y\'\' + 4y = 0","condicion":["0","1","2"],"nota":""}').condicion) === '["0","1","2"]');
revisar("lectura: tercera condición vacía se quita", interpretarLectura('{"encontrada":true,"ecuacion":"y\'\' + 4y = 0","condicion":["0","1",""],"nota":""}').condicion.length === 2);
revisar("chat: describe y'(x0)", describirEjercicio({ ecuacion: "y'' + 4y = 0", condicion: ["0", "1", "2"] }).includes("y'(0) = 2"));

let fallos = 0;
for (const [nombre, ok] of resultados) { console.log(`[${ok ? "OK " : "FALLO"}] ${nombre}`); fallos += !ok; }
console.log(`\n${fallos ? fallos + " fallos" : "Todo correcto"}`);
process.exit(fallos ? 1 : 0);
