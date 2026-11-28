// Copia a public/ lo que la app necesita para funcionar sin internet:
//  - Pyodide (Python compilado a WebAssembly) desde node_modules
//  - Los módulos del motor (.py) desde la carpeta de arriba, que es la fuente única
import { cpSync, mkdirSync, existsSync } from "node:fs";

const PYODIDE = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm",
                 "python_stdlib.zip", "pyodide-lock.json"];
mkdirSync("public/pyodide", { recursive: true });
for (const f of PYODIDE) cpSync(`node_modules/pyodide/${f}`, `public/pyodide/${f}`);

const MOTOR = ["comun.py", "separables.py", "lineales.py", "exactas.py", "bernoulli.py",
               "homogeneas.py", "segundo_orden.py", "resolver.py"];
mkdirSync("public/py", { recursive: true });
for (const f of MOTOR) {
  if (!existsSync(`../${f}`)) throw new Error(`Falta ../${f}: la carpeta app debe estar dentro de calculadora-edo`);
  cpSync(`../${f}`, `public/py/${f}`);
}
console.log("Pyodide y motor copiados a public/");
