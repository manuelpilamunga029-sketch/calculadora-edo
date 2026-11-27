"""
Puente entre la app y el motor. El Web Worker llama a estas dos funciones
y recibe siempre texto JSON.
"""

import json

import sympy as sp

import comun
import resolver as motor


def resolver(ecuacion: str, x0: str | None, y0: str | None, metodo: str | None) -> str:
    # Solo hay condición inicial si llegan dos textos no vacíos (nunca None ni jsnull).
    hay_condicion = isinstance(x0, str) and isinstance(y0, str) and x0.strip() and y0.strip()
    condicion = (x0.strip(), y0.strip()) if hay_condicion else None
    metodo = metodo if isinstance(metodo, str) and metodo else None
    try:
        res = motor.resolver(ecuacion, condicion=condicion, metodo=metodo)
        datos = res.a_dict()
    except Exception as exc:  # cualquier fallo inesperado de SymPy
        datos = {"ecuacion": ecuacion, "metodo": metodo or "", "aplica": False,
                 "pasos": [], "error": f"No pude resolverla ({type(exc).__name__})."}
    datos["nombres"] = motor.NOMBRES_BONITOS
    return json.dumps(datos, ensure_ascii=False)


def vista_previa(texto: str) -> str:
    """LaTeX de lo que el usuario va escribiendo, para que vea cómo se interpretó."""
    try:
        normal = comun._normalizar(texto)
        izq, der = normal.split("=")
        cambios = {comun._P: sp.Symbol("y'"), comun._DX: sp.Symbol("dx"),
                   comun._DY: sp.Symbol("dy")}
        comun._parsear_lado(izq), comun._parsear_lado(der)   # valida la sintaxis
        locales = {**comun._LOCALES, "_p": comun._P, "_dx": comun._DX, "_dy": comun._DY}

        def sin_reordenar(lado):
            # evaluate=False conserva el orden en que el usuario escribió los términos
            expr = comun.parse_expr(lado.strip(), local_dict=locales,
                                    transformations=comun._TRANSFORMACIONES, evaluate=False)
            return sp.latex(expr.subs(cambios, simultaneous=True), order="none")

        return json.dumps({"latex": f"{sin_reordenar(izq)} = {sin_reordenar(der)}"})
    except Exception as exc:
        return json.dumps({"latex": "", "error": str(exc)})
