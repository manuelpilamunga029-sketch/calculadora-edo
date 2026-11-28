import { useEffect, useLayoutEffect, useRef, useState } from "react";
import katex from "katex";
import "katex/dist/katex.min.css";
import { useMotor } from "./motor.js";
import ChatIA from "./ChatIA.jsx";
import FotoEcuacion from "./FotoEcuacion.jsx";
import { URL_DONACION, URL_PATREON } from "./config.js";

// En la app de Android (Capacitor) no se muestra el botón de apoyo.
const ES_APP_NATIVA = typeof window !== "undefined" && !!window.Capacitor?.isNativePlatform?.();
const MOSTRAR_APOYO = !!(URL_DONACION || URL_PATREON) && !ES_APP_NATIVA;

function Apoyo() {
  if (!MOSTRAR_APOYO) return null;
  return (
    <div className="apoyo-caja">
      <span className="apoyo-texto">¿Te ayudó? Apoya el proyecto:</span>
      <div className="apoyo-botones">
        {URL_PATREON && (
          <a className="apoyo apoyo-patreon" href={URL_PATREON} target="_blank" rel="noopener noreferrer">
            ❤️ <strong>Patreon</strong> · desde $1.50/mes
          </a>
        )}
        {URL_DONACION && (
          <a className="apoyo" href={URL_DONACION} target="_blank" rel="noopener noreferrer">
            ☕ <strong>PayPal</strong> · una vez
          </a>
        )}
      </div>
    </div>
  );
}

const METODOS = [
  ["", "Automático"],
  ["separables", "Separables"],
  ["lineales", "Lineal"],
  ["exactas", "Exacta"],
  ["bernoulli", "Bernoulli"],
  ["homogeneas", "Homogénea"],
];

// Teclas que insertan texto donde está el cursor.
const TECLAS = [
  ["y''", "y''"], ["y'", "y'"], ["x", "x"], ["y", "y"], ["=", " = "], ["^", "^"], ["( )", "()"],
  ["+", " + "], ["−", " - "], ["×", "*"], ["÷", "/"], ["eˣ", "e^()"], ["√", "sqrt()"],
  ["sen", "sin()"], ["cos", "cos()"], ["tan", "tan()"], ["ln", "ln()"], ["dx", " dx"], ["dy", " dy"],
];

const EJEMPLOS = [
  { ecuacion: "y' = x*y", x0: "0", y0: "2" },
  { ecuacion: "y' + y = x" },
  { ecuacion: "x y' + 2y = 4x^2" },
  { ecuacion: "(2x y + 3) dx + (x^2 - 1) dy = 0" },
  { ecuacion: "y' = -x/y", x0: "0", y0: "3" },
  { ecuacion: "y' + y = x y^2" },
  { ecuacion: "y' = (x + y)/x", x0: "1", y0: "2" },
  { ecuacion: "y'' + 4y = 0" },
  { ecuacion: "y'' - 3y' + 2y = e^x", x0: "0", y0: "1", dy0: "0" },
];

// ¿La ecuación es de segundo orden? (tiene y'' o d²y/dx²)
const esSegundoOrden = (texto) => /''|d\^?2\s*y/.test(texto.replace(/\s+/g, "").replace(/’/g, "'"));

// Texto de las condiciones iniciales: "y(0) = 1, y'(0) = 0"
function textoCondicion([a, b, c]) {
  return `y(${a}) = ${b}` + (c !== undefined && c !== "" ? `,  y'(${a}) = ${c}` : "");
}

function Formula({ latex, bloque = true }) {
  const html = katex.renderToString(latex, { displayMode: bloque, throwOnError: false });
  return <span className={bloque ? "formula" : ""} dangerouslySetInnerHTML={{ __html: html }} />;
}

export default function App() {
  const motor = useMotor();
  const entrada = useRef(null);
  const cursorPendiente = useRef(null);   // dónde dejar el cursor tras insertar con el teclado
  const [ecuacion, setEcuacion] = useState("");
  const [metodo, setMetodo] = useState("");
  const [conCondicion, setConCondicion] = useState(false);
  const [x0, setX0] = useState("");
  const [y0, setY0] = useState("");
  const [dy0, setDy0] = useState("");
  const [vista, setVista] = useState({ latex: "" });
  const [resultado, setResultado] = useState(null);
  const [calculando, setCalculando] = useState(false);

  // Vista previa de la ecuación mientras se escribe (con una pequeña espera).
  useEffect(() => {
    if (!motor.listo || !ecuacion.includes("=")) return setVista({ latex: "" });
    const t = setTimeout(() => motor.vista(ecuacion).then(setVista).catch(() => {}), 350);
    return () => clearTimeout(t);
  }, [ecuacion, motor.listo]);

  function insertar(texto) {
    // Se lee el valor y el cursor directamente del campo, no del estado de React,
    // para que varias pulsaciones seguidas no usen un valor viejo.
    const el = entrada.current;
    const actual = el.value;
    const ini = el.selectionStart ?? actual.length;
    const fin = el.selectionEnd ?? actual.length;
    // Si la tecla trae paréntesis vacíos, el cursor queda dentro de ellos.
    cursorPendiente.current = ini + (texto.endsWith("()") ? texto.length - 1 : texto.length);
    setEcuacion(actual.slice(0, ini) + texto + actual.slice(fin));
  }

  // Coloca el cursor justo después de que React actualiza el campo.
  useLayoutEffect(() => {
    const pos = cursorPendiente.current;
    if (pos === null) return;
    cursorPendiente.current = null;
    entrada.current.focus();
    entrada.current.setSelectionRange(pos, pos);
  }, [ecuacion]);

  async function resolver(metodoElegido = metodo, datos = {}) {
    const ec = datos.ecuacion ?? ecuacion;
    // Un ejemplo trae sus propias condiciones (o ninguna); no se usan las que quedaron escritas.
    const desdeEjemplo = datos.ecuacion !== undefined;
    const usarCondicion = desdeEjemplo ? datos.x0 !== undefined : conCondicion;
    const a = datos.x0 ?? x0, b = datos.y0 ?? y0;
    const c = esSegundoOrden(ec) ? (desdeEjemplo ? datos.dy0 ?? "" : dy0) : "";
    if (!ec.trim()) return;
    setCalculando(true);
    try {
      const r = await motor.resolver(ec, usarCondicion ? a : null, usarCondicion ? b : null, metodoElegido,
                                     usarCondicion ? c : null);
      setResultado({ ...r, condicion: usarCondicion && a && b ? (c ? [a, b, c] : [a, b]) : null });
    } catch (e) {
      setResultado({
        pasos: [], error: e.message === "tiempo"
          ? "Esta ecuación tardó demasiado en resolverse. Revisa que esté bien escrita."
          : "Ocurrió un error inesperado.",
      });
    }
    setCalculando(false);
    requestAnimationFrame(() => document.getElementById("resultado")?.scrollIntoView({ behavior: "smooth" }));
  }

  function usarEjemplo(ej) {
    setEcuacion(ej.ecuacion);
    setConCondicion(ej.x0 !== undefined);
    setX0(ej.x0 ?? ""); setY0(ej.y0 ?? ""); setDy0(ej.dy0 ?? "");
    setMetodo("");
    resolver("", ej);
  }

  function cambiarMetodo(m) {
    setMetodo(m);
    if (resultado && !resultado.error) resolver(m);
  }

  const nombres = resultado?.nombres ?? {};

  return (
    <div className="app">
      <header>
        <h1>EDO Paso a Paso</h1>
        <p>Ecuaciones diferenciales resueltas y explicadas</p>
      </header>

      {!motor.listo && (
        <div className="cargando"><span className="giro" />{motor.texto}</div>
      )}

      <section className="tarjeta">
        <label className="etiqueta" htmlFor="ecuacion">Escribe la ecuación</label>
        <input
          id="ecuacion" ref={entrada} value={ecuacion} autoComplete="off" spellCheck="false"
          placeholder="y' = x*y" onChange={(e) => setEcuacion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && resolver()}
        />
        <FotoEcuacion deshabilitado={calculando} alLeer={(ec, condicion) => {
          // La foto solo rellena los campos: el usuario revisa y luego pulsa "Resolver".
          setEcuacion(ec);
          setResultado(null);
          setMetodo("");
          setConCondicion(!!condicion);
          setX0(condicion?.[0] ?? "");
          setY0(condicion?.[1] ?? "");
          setDy0(condicion?.[2] ?? "");
        }} />
        <div className="vista">
          {vista.latex ? <Formula latex={vista.latex} /> :
            <span className="pista">{ecuacion && vista.error ? "Revisa la ecuación" : "Se mostrará aquí cómo la entendí"}</span>}
        </div>

        <div className="teclado">
          {TECLAS.map(([etiqueta, texto]) => (
            <button key={etiqueta} type="button" onMouseDown={(e) => e.preventDefault()} onClick={() => insertar(texto)}>{etiqueta}</button>
          ))}
          <button type="button" className="borrar" onClick={() => setEcuacion("")}>Borrar</button>
        </div>

        <label className="etiqueta">Método</label>
        <div className="metodos">
          {METODOS.map(([valor, nombre]) => (
            <button key={valor} type="button" className={metodo === valor ? "activo" : ""}
              onClick={() => cambiarMetodo(valor)}>{nombre}</button>
          ))}
        </div>

        <label className="casilla">
          <input type="checkbox" checked={conCondicion} onChange={(e) => setConCondicion(e.target.checked)} />
          {esSegundoOrden(ecuacion) ? "Condiciones iniciales" : "Condición inicial"}
        </label>
        {conCondicion && (
          <div className="condicion">
            <span>
              y( <input value={x0} onChange={(e) => setX0(e.target.value)} placeholder="0" inputMode="decimal" /> )
              = <input value={y0} onChange={(e) => setY0(e.target.value)} placeholder="1" inputMode="decimal" />
            </span>
            {esSegundoOrden(ecuacion) && (
              <span>
                y'( <input value={x0} onChange={(e) => setX0(e.target.value)} placeholder="0" inputMode="decimal"
                  aria-label="x0 de la derivada" /> )
                = <input value={dy0} onChange={(e) => setDy0(e.target.value)} placeholder="0" inputMode="decimal" />
              </span>
            )}
          </div>
        )}

        <button className="resolver" disabled={!motor.listo || calculando || !ecuacion.trim()}
          onClick={() => resolver()}>
          {calculando ? "Resolviendo…" : "Resolver paso a paso"}
        </button>
      </section>

      {!resultado && (
        <section className="ejemplos">
          <span className="etiqueta">Prueba con un ejemplo</span>
          {EJEMPLOS.map((ej) => (
            <button key={ej.ecuacion} disabled={!motor.listo} onClick={() => usarEjemplo(ej)}>
              {ej.ecuacion}{ej.x0 !== undefined ? `,  ${textoCondicion([ej.x0, ej.y0, ej.dy0])}` : ""}
            </button>
          ))}
        </section>
      )}

      {resultado && (
        <section id="resultado">
          {resultado.metodo && !resultado.error && (
            <span className="insignia">Método: {nombres[resultado.metodo] ?? resultado.metodo}</span>
          )}
          {resultado.pasos.map((p, i) => (
            <article className="tarjeta paso" key={i}>
              <h3><span className="numero">{i + 1}</span>{p.titulo}</h3>
              <p>{p.explicacion}</p>
              {p.latex && <Formula latex={p.latex} />}
            </article>
          ))}
          {resultado.error && <div className="tarjeta aviso">{resultado.error}</div>}
          {!resultado.error && resultado.verificada === false && (
            <div className="tarjeta aviso">
              No pude comprobar automáticamente esta solución. Revísala sustituyéndola en la ecuación.
            </div>
          )}
          {resultado.solucion_general && (
            <div className="tarjeta solucion">
              <h3>Solución general</h3>
              <Formula latex={resultado.solucion_general} />
              {resultado.soluciones_constantes?.length > 0 && (
                <p>Soluciones constantes: {resultado.soluciones_constantes.map((s) =>
                  <Formula key={s} latex={s} bloque={false} />)}</p>
              )}
            </div>
          )}
          {resultado.aviso_condicion && (
            <div className="tarjeta aviso">{resultado.aviso_condicion}</div>
          )}
          {resultado.solucion_particular && (
            <div className="tarjeta solucion">
              <h3>Solución con {resultado.condicion ? textoCondicion(resultado.condicion) : ""}</h3>
              <Formula latex={resultado.solucion_particular} />
            </div>
          )}
          {resultado.otros_metodos?.length > 0 && (
            <div className="tarjeta otros">
              <h3>También puedes resolverla como</h3>
              {resultado.otros_metodos.map((m) => (
                <button key={m} onClick={() => cambiarMetodo(m)}>{nombres[m] ?? m}</button>
              ))}
            </div>
          )}
          <ChatIA resultado={resultado} />
          <Apoyo />
          <button className="nueva" onClick={() => { setResultado(null); setEcuacion(""); entrada.current?.focus(); }}>
            Nueva ecuación
          </button>
        </section>
      )}
    </div>
  );
}
