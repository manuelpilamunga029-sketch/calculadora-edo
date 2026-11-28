// Web Worker: carga Pyodide + SymPy + el motor y resuelve ecuaciones en segundo plano,
// para que la interfaz no se congele mientras Python calcula.
import puente from "./puente.py?raw";

const BASE = new URL("../", self.location.href);   // raíz de la app
const MOTOR = ["comun.py", "separables.py", "lineales.py", "exactas.py", "bernoulli.py",
               "homogeneas.py", "segundo_orden.py", "resolver.py"];
const RUEDAS = ["mpmath-1.4.1-py3-none-any.whl", "sympy-1.14.0-py3-none-any.whl"];

let py = null;

const avisar = (texto) => self.postMessage({ tipo: "progreso", texto });

async function bytes(ruta) {
  const r = await fetch(new URL(ruta, BASE), { cache: "no-store" });   // siempre la versión actual del motor
  if (!r.ok) throw new Error(`No se pudo cargar ${ruta}`);
  return new Uint8Array(await r.arrayBuffer());
}

async function iniciar() {
  avisar("Cargando Python…");
  const { loadPyodide } = await import(/* @vite-ignore */ new URL("pyodide/pyodide.mjs", BASE).href);
  py = await loadPyodide({ indexURL: new URL("pyodide/", BASE).href });

  avisar("Cargando SymPy…");
  for (const r of RUEDAS) py.unpackArchive(await bytes(`wheels/${r}`), "wheel");

  avisar("Cargando los métodos…");
  for (const f of MOTOR) {
    const texto = new TextDecoder().decode(await bytes(`py/${f}`));
    py.FS.writeFile(`/home/pyodide/${f}`, texto);
  }
  py.FS.writeFile("/home/pyodide/puente.py", puente);
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide'); import puente");

  avisar("Preparando…");
  py.runPython("puente.resolver(\"y' = x*y\", None, None, None)");   // calentamiento
  self.postMessage({ tipo: "listo" });
}

function llamar(funcion, ...args) {
  const f = py.globals.get("puente")[funcion];
  try {
    return JSON.parse(f(...args));
  } finally {
    f.destroy?.();
  }
}

self.onmessage = async ({ data }) => {
  try {
    if (data.tipo === "iniciar") {
      await iniciar();
    } else if (data.tipo === "resolver") {
      // undefined (no null) para que Python reciba None: Pyodide convierte null en jsnull.
      const r = llamar("resolver", data.ecuacion, data.x0 || undefined, data.y0 || undefined,
                       data.metodo || undefined, data.dy0 || undefined);
      self.postMessage({ tipo: "resultado", id: data.id, datos: r });
    } else if (data.tipo === "vista") {
      const r = llamar("vista_previa", data.texto);
      self.postMessage({ tipo: "vista", id: data.id, datos: r });
    }
  } catch (e) {
    self.postMessage({ tipo: "fallo", id: data.id, texto: String(e?.message ?? e) });
  }
};
