// Chat "Pregúntale a la IA": dudas sobre el ejercicio resuelto.
// La IA recibe la ecuación y los pasos verificados por el motor, y solo explica.
import { useEffect, useRef, useState } from "react";
import renderMathInElement from "katex/contrib/auto-render";
import { URL_IA } from "./config.js";

const SUGERENCIAS = [
  "¿Por qué se usa este método?",
  "Explícame el paso 2 con más detalle",
  "¿Cómo compruebo que la solución es correcta?",
  "Dame un ejercicio parecido para practicar",
];

// Texto de la IA -> HTML seguro: se escapa todo y solo se permiten **negritas**,
// listas con guiones y saltos de línea. Las fórmulas $...$ las dibuja KaTeX después.
function aHtml(texto) {
  const escapado = texto.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const esItem = (l) => /^\s*[-*•]\s+/.test(l);
  return escapado
    .split(/\n{2,}/)
    .map((bloque) => {
      // Un bloque puede mezclar una frase y una lista: se agrupan las líneas seguidas de lista.
      let html = "", lista = [], parrafo = [];
      const cerrarParrafo = () => { if (parrafo.length) html += `<p>${parrafo.join("<br>")}</p>`; parrafo = []; };
      const cerrarLista = () => { if (lista.length) html += "<ul>" + lista.map((l) => `<li>${l}</li>`).join("") + "</ul>"; lista = []; };
      for (const linea of bloque.split("\n")) {
        if (esItem(linea)) { cerrarParrafo(); lista.push(linea.replace(/^\s*[-*•]\s+/, "")); }
        else { cerrarLista(); parrafo.push(linea); }
      }
      cerrarParrafo(); cerrarLista();
      return html;
    })
    .join("")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

function Mensaje({ rol, texto }) {
  const caja = useRef(null);
  useEffect(() => {
    if (rol !== "ia" || !caja.current) return;
    renderMathInElement(caja.current, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "$", right: "$", display: false },
        { left: "\\(", right: "\\)", display: false },
        { left: "\\[", right: "\\]", display: true },
      ],
      throwOnError: false,
    });
  }, [texto, rol]);
  return rol === "ia"
    ? <div ref={caja} className="mensaje ia" dangerouslySetInnerHTML={{ __html: aHtml(texto) }} />
    : <div className="mensaje usuario">{texto}</div>;
}

export default function ChatIA({ resultado }) {
  const [mensajes, setMensajes] = useState([]);
  const [pregunta, setPregunta] = useState("");
  const [esperando, setEsperando] = useState(false);
  const [error, setError] = useState("");
  const final = useRef(null);

  // Un ejercicio nuevo empieza una conversación nueva.
  useEffect(() => { setMensajes([]); setError(""); }, [resultado]);
  useEffect(() => { final.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [mensajes, esperando]);

  if (!URL_IA || !resultado?.pasos?.length) return null;

  async function enviar(textoPregunta) {
    const q = textoPregunta.trim();
    if (!q || esperando) return;
    if (!navigator.onLine) { setError("El chat con la IA necesita internet. El resto de la app funciona sin conexión."); return; }
    setError("");
    setPregunta("");
    const historial = mensajes;
    setMensajes([...historial, { rol: "usuario", texto: q }]);
    setEsperando(true);
    try {
      const r = await fetch(`${URL_IA.replace(/\/$/, "")}/preguntar`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ecuacion: resultado.ecuacion,
          metodo: resultado.nombres?.[resultado.metodo] ?? resultado.metodo,
          condicion: resultado.condicion,
          pasos: resultado.pasos,
          solucion_general: resultado.solucion_general,
          solucion_particular: resultado.solucion_particular,
          historial,
          pregunta: q,
        }),
        signal: AbortSignal.timeout(60000),
      });
      const datos = await r.json().catch(() => ({}));
      if (!r.ok || !datos.respuesta) throw new Error(datos.error || "No pude obtener respuesta de la IA.");
      setMensajes((m) => [...m, { rol: "ia", texto: datos.respuesta }]);
    } catch (e) {
      setMensajes(historial);       // se quita la pregunta para que pueda reintentarla
      setPregunta(q);
      setError(e.name === "TimeoutError" ? "La IA tardó demasiado en responder. Intenta otra vez."
               : e.message === "Failed to fetch" ? "No pude conectar con la IA. Revisa tu conexión."
               : e.message);
    }
    setEsperando(false);
  }

  return (
    <section className="tarjeta chat">
      <h3>Pregúntale a la IA</h3>
      <p className="nota">¿Te quedó alguna duda sobre este ejercicio? La IA conoce los pasos de arriba.</p>

      {mensajes.length === 0 && (
        <div className="sugerencias">
          {SUGERENCIAS.map((s) => (
            <button key={s} disabled={esperando} onClick={() => enviar(s)}>{s}</button>
          ))}
        </div>
      )}

      <div className="mensajes">
        {mensajes.map((m, i) => <Mensaje key={i} {...m} />)}
        {esperando && <div className="mensaje ia escribiendo"><span /><span /><span /></div>}
        <div ref={final} />
      </div>

      {error && <p className="error-chat">{error}</p>}

      <form className="entrada-chat" onSubmit={(e) => { e.preventDefault(); enviar(pregunta); }}>
        <input value={pregunta} maxLength={600} placeholder="Escribe tu duda…"
          onChange={(e) => setPregunta(e.target.value)} disabled={esperando} />
        <button type="submit" disabled={esperando || !pregunta.trim()} aria-label="Enviar pregunta">Enviar</button>
      </form>
      <p className="nota pequena">La IA puede equivocarse. Los pasos de arriba sí están verificados por el motor.</p>
    </section>
  );
}
