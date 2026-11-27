"""Genera vista_previa.html con los pasos de algunos ejemplos, renderizados con KaTeX."""
import json
from resolver import resolver, NOMBRES_BONITOS

EJEMPLOS = [("y' = x*y", (0, 2)), ("y' = -x/y", (0, 3)), ("dy/dx = x^2/(1 - y^2)", None),
            ("y' + y = x", (0, 1)), ("x y' + 2y = 4x^2", None), ("y' + y = sin(x)", None),
            ("(2x y + 3) dx + (x^2 - 1) dy = 0", (0, 1)),
            ("(y cos(x) + 2x e^y) dx + (sin(x) + x^2 e^y - 1) dy = 0", None),
            ("(2y^2 + 3x) dx + 2x y dy = 0", None), ("y' = y^2 + x", None)]
datos = []
for e, c in EJEMPLOS:
    r = resolver(e, c, metodo="exactas" if "dx" in e else None).a_dict()
    r["condicion"] = c
    r["metodo_nombre"] = NOMBRES_BONITOS.get(r["metodo"], "")
    r["otros_nombres"] = [NOMBRES_BONITOS[m] for m in r["otros_metodos"]]
    datos.append(r)

html = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vista previa: calculadora de EDOs</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<style>
body{font-family:system-ui,sans-serif;background:#f4f6fb;margin:0;color:#1d2433}
header{background:#2b4c9b;color:#fff;padding:16px 20px}header h1{margin:0;font-size:1.2rem}
header p{margin:4px 0 0;opacity:.85;font-size:.9rem}
.tabs{display:flex;gap:6px;overflow-x:auto;padding:12px 16px}
.tabs button{border:1px solid #c9d2e8;background:#fff;border-radius:20px;padding:6px 12px;cursor:pointer;white-space:nowrap}
.tabs button.on{background:#2b4c9b;color:#fff;border-color:#2b4c9b}
main{max-width:720px;margin:0 auto;padding:0 16px 40px}
.card{background:#fff;border-radius:12px;padding:14px 16px;margin:10px 0;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.n{display:inline-block;width:24px;height:24px;border-radius:50%;background:#e3e9f7;color:#2b4c9b;text-align:center;line-height:24px;font-weight:600;margin-right:8px}
.t{font-weight:600}.e{color:#4a5468;margin:6px 0 8px;line-height:1.45;font-size:.95rem}
.f{overflow-x:auto;padding:4px 0}
.met{display:inline-block;background:#e3e9f7;color:#2b4c9b;border-radius:12px;padding:3px 10px;font-size:.85rem;margin:12px 0 0}.sol{border-left:4px solid #2e9e5b}.err{border-left:4px solid #d9822b;color:#7a4a12}
</style></head><body>
<header><h1>Ecuaciones diferenciales · paso a paso</h1><p>Vista previa del motor de la app</p></header>
<div class="tabs" id="tabs"></div><main id="main"></main>
<script>
const DATOS = __DATOS__;
const tex = (s, d=true) => katex.renderToString(s, {displayMode:d, throwOnError:false});
function mostrar(i){
  document.querySelectorAll('.tabs button').forEach((b,j)=>b.classList.toggle('on',i===j));
  const r = DATOS[i]; let h = r.metodo_nombre ? `<span class="met">Método: ${r.metodo_nombre}</span>` : '';
  r.pasos.forEach((p,k)=>{ h += `<div class="card"><span class="n">${k+1}</span><span class="t">${p.titulo}</span>
    <div class="e">${p.explicacion}</div>${p.latex?`<div class="f">${tex(p.latex)}</div>`:''}</div>`; });
  if (r.error) h += `<div class="card err">${r.error}</div>`;
  if (r.solucion_general) h += `<div class="card sol"><span class="t">Solución general</span><div class="f">${tex(r.solucion_general)}</div>
    ${r.soluciones_constantes.length?`<div class="e">Soluciones constantes: ${r.soluciones_constantes.map(s=>tex(s,false)).join(', ')}</div>`:''}</div>`;
  if (r.otros_nombres.length) h += `<div class="card"><span class="t">También puedes resolverla por:</span> ${r.otros_nombres.join(', ')}</div>`;
  if (r.solucion_particular) h += `<div class="card sol"><span class="t">Solución con y(${r.condicion[0]}) = ${r.condicion[1]}</span><div class="f">${tex(r.solucion_particular)}</div></div>`;
  document.getElementById('main').innerHTML = h;
}
const tabs = document.getElementById('tabs');
DATOS.forEach((r,i)=>{ const b=document.createElement('button'); b.textContent=r.ecuacion; b.onclick=()=>mostrar(i); tabs.appendChild(b); });
mostrar(0);
</script></body></html>"""
open("vista_previa.html", "w", encoding="utf-8").write(html.replace("__DATOS__", json.dumps(datos, ensure_ascii=False)))
print("ok")
