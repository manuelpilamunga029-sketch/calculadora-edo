"""
Método para ecuaciones HOMOGÉNEAS (de grado cero), paso a paso.

Una ecuación y' = f(x, y) es homogénea cuando f(tx, ty) = f(x, y): el lado
derecho solo depende del cociente y/x. El cambio y = v·x la convierte en una
ecuación de variables separables en v y x.
"""

from __future__ import annotations

import sympy as sp

from comun import (
    x, y, C, Paso, Resultado, ErrorDeEntrada, leer_ecuacion,
    es_elemental, tex, factor_tex, con_valor_absoluto, es_legible,
    absorber_constante, simplificar, aplicar_condicion, verificar_explicita,
    renombrar_exponencial, K,
)

NOMBRE = "homogeneas"
v = sp.Symbol("v")
_t = sp.Symbol("t", positive=True)
_xp = sp.Symbol("x", positive=True)     # x > 0, como se suele tomar en clase


def funcion_de_v(f: sp.Expr):
    """Si f es homogénea de grado 0, devuelve F(v) = f(x, v·x); si no, None."""
    if not (f.has(x) and f.has(y)):
        return None
    # Se sustituye y = v·x tomando x > 0 (así sqrt(x²) = x); si queda algo con x,
    # el lado derecho no depende solo de y/x.
    F = sp.simplify(f.subs({y: v * _xp, x: _xp}, simultaneous=True))
    if F.has(_xp):
        return None
    return F


def aplica(f: sp.Expr, texto: str = "") -> bool:
    F = funcion_de_v(f)
    # Si F(v) = v la ecuación es y' = y/x, que ya es separable directamente.
    return F is not None and sp.simplify(F - v) != 0


def resolver(texto: str, condicion: tuple | None = None) -> Resultado:
    res = Resultado(ecuacion=texto, metodo=NOMBRE)
    try:
        f = leer_ecuacion(texto)
    except ErrorDeEntrada as exc:
        res.error = str(exc)
        return res

    pasos = res.pasos
    pasos.append(Paso(
        "Escribir la ecuación en forma normal",
        "Despejamos la derivada para analizar el lado derecho.",
        rf"\frac{{dy}}{{dx}} = {tex(f)}",
    ))

    F = funcion_de_v(f)
    if F is None or sp.simplify(F - v) == 0:
        res.error = ("Esta ecuación no es homogénea: el lado derecho no depende solo del "
                     "cociente y/x (no se cumple f(tx, ty) = f(x, y)).")
        return res
    res.aplica = True

    pasos.append(Paso(
        "Comprobar que es homogénea",
        "Si cambiamos x por t·x e y por t·y, el lado derecho no cambia: f(tx, ty) = f(x, y). "
        "Eso significa que solo depende del cociente y/x, y por eso conviene llamar "
        "v = y/x a ese cociente. Trabajamos con x > 0.",
        rf"f(tx, ty) = f(x, y)",
    ))

    pasos.append(Paso(
        "Hacer el cambio y = v·x",
        "Escribimos y = v·x, donde v es una nueva función de x. Por la regla del producto, "
        "y' = v + x·v'. Al sustituir, el lado derecho queda solo en función de v.",
        rf"y = v x, \quad y' = v + x\, v' \;\Longrightarrow\; v + x\, v' = {tex(F)}",
    ))

    resta = sp.simplify(F - v)
    pasos.append(Paso(
        "Obtener una ecuación separable",
        "Pasamos v al otro lado: x·v' = F(v) − v. Ahora a un lado solo hay v y al otro solo "
        "x, así que se pueden separar las variables.",
        rf"x\, \frac{{dv}}{{dx}} = {tex(resta)} \;\Longrightarrow\; "
        rf"\frac{{dv}}{{{tex(resta)}}} = \frac{{dx}}{{x}}",
    ))

    # Valores de v que anulan F(v) - v: dan soluciones rectas y = v0·x.
    try:
        raices = [r for r in sp.solve(resta, v) if r.is_real is not False]
    except NotImplementedError:
        raices = []
    if raices:
        res.soluciones_constantes = [rf"y = {tex(r * x)}" for r in raices]
        pasos.append(Paso(
            "Buscar soluciones rectas",
            "Antes de dividir entre F(v) − v vemos dónde vale cero. Si F(v₀) = v₀, la recta "
            "y = v₀·x cumple la ecuación; la anotamos para no perderla.",
            r",\quad ".join(res.soluciones_constantes),
        ))

    H = sp.integrate(sp.simplify(1 / resta), v)
    if not es_elemental(H):
        res.error = "La integral en v no tiene primitiva elemental."
        return res
    H = simplificar(H)
    pasos.append(Paso(
        "Integrar ambos lados",
        "Integramos el lado izquierdo respecto de v y el derecho respecto de x. "
        "La integral de 1/x es ln|x|.",
        rf"\int \frac{{dv}}{{{tex(resta)}}} = \int \frac{{dx}}{{x}} \;\Longrightarrow\; "
        rf"{tex(con_valor_absoluto(H))} = \ln\left|x\right| + C",
    ))

    # --- Volver a y = v·x -------------------------------------------------
    try:
        candidatas_v = sp.solve(sp.Eq(H, sp.log(x) + C), v)
    except NotImplementedError:
        candidatas_v = []
    explicitas = []
    if 0 < len(candidatas_v) <= 2:
        # Las funciones hiperbólicas se reescriben con exponenciales, como se ve en clase.
        candidatas = [sp.expand(simplificar((c * x).rewrite(sp.exp))) for c in candidatas_v]
        if all(es_legible(c) for c in candidatas):
            explicitas = [absorber_constante(c)[0] for c in candidatas]

    constante = C
    if explicitas:
        renombradas = [renombrar_exponencial(s) for s in explicitas]
        if all(r[1] for r in renombradas):
            explicitas = [sp.simplify(r[0]) for r in renombradas]
            constante = K
        sol_tex = r",\quad ".join(rf"y = {tex(s)}" for s in explicitas)
        pasos.append(Paso(
            "Volver a la variable y",
            "Despejamos v y deshacemos el cambio con y = v·x."
            + (" La potencia de e con C es solo otra constante; la llamamos K."
               if constante == K else ""),
            sol_tex,
        ))
        res.solucion_general = sol_tex
        particular = None
        if condicion is not None:
            particular = aplicar_condicion(res, explicitas, constante, condicion, f)
        verificar_explicita(res, f, [particular] if particular is not None else explicitas)
        return res

    relacion = H.subs(v, y / x)
    rel_tex = tex(con_valor_absoluto(relacion))
    res.solucion_general = rf"{rel_tex} = \ln\left|x\right| + C"
    pasos.append(Paso(
        "Volver a la variable y",
        "Sustituimos v = y/x. Despejar y no es práctico aquí, así que la solución queda en "
        "forma implícita, que es igual de válida.",
        res.solucion_general,
    ))
    if condicion is not None:
        x0, y0 = (sp.nsimplify(c) for c in condicion)
        valores = sp.solve(sp.Eq(relacion.subs({x: x0, y: y0}), sp.log(sp.Abs(x0)) + C), C)
        if valores:
            res.solucion_particular = rf"{rel_tex} = \ln\left|x\right| + {tex(valores[0])}"
            pasos.append(Paso(
                "Aplicar la condición inicial",
                f"Sustituimos x = {x0}, y = {y0} para hallar C.",
                rf"C = {tex(valores[0])} \;\Longrightarrow\; {res.solucion_particular}",
            ))
    G = relacion - sp.log(x)
    dydx = sp.simplify(-sp.diff(G, x) / sp.diff(G, y))
    res.verificada = sp.simplify(dydx - f) == 0
    if res.verificada:
        pasos.append(Paso(
            "Comprobar la solución",
            "Derivamos la relación implícitamente y despejamos y'. Debe salir la ecuación original.",
            rf"y' = {tex(dydx)}\;\checkmark",
        ))
    return res
