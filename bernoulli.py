"""
Método para ecuaciones de BERNOULLI, paso a paso.

Una ecuación de Bernoulli tiene la forma

    y' + P(x) y = Q(x) yⁿ      con n ≠ 0, 1

No es lineal por el término yⁿ, pero el cambio de variable v = y^(1−n) la
convierte en una ecuación lineal en v, que se resuelve con factor integrante.
"""

from __future__ import annotations

import sympy as sp

from comun import (
    x, y, C, Paso, Resultado, ErrorDeEntrada, leer_ecuacion,
    tex, factor_tex, es_legible, absorber_constante, simplificar,
    aplicar_condicion, verificar_explicita,
)
from lineales import metodo_factor_integrante

NOMBRE = "bernoulli"
v = sp.Symbol("v")


def coeficientes(f: sp.Expr):
    """
    Si y' = f(x, y) es de Bernoulli, devuelve (P, Q, n) con y' + P y = Q yⁿ; si no, None.
    Se agrupan los términos de f según la potencia de y que llevan: deben aparecer
    solo y¹ y yⁿ, con coeficientes que dependan únicamente de x.
    """
    grupos: dict = {}
    for termino in sp.Add.make_args(sp.expand(f)):
        coef, parte_y = termino.as_independent(y, as_Add=False)
        if parte_y == 1:
            return None                      # término sin y: no es Bernoulli
        if parte_y == y:
            k = sp.Integer(1)
        elif parte_y.is_Pow and parte_y.base == y and parte_y.exp.is_Number:
            k = parte_y.exp
        else:
            return None                      # y dentro de otra función
        if coef.has(y):
            return None
        grupos[k] = grupos.get(k, 0) + coef
    exponentes = set(grupos) - {sp.Integer(1)}
    if len(exponentes) != 1 or sp.Integer(1) not in grupos:
        return None
    n = exponentes.pop()
    if n == 0:
        return None
    P = sp.simplify(-grupos[sp.Integer(1)])
    Q = sp.simplify(grupos[n])
    if P == 0 or Q == 0:
        return None
    return P, Q, n


def aplica(f: sp.Expr, texto: str = "") -> bool:
    return coeficientes(f) is not None


def _yn_tex(n) -> str:
    return "y" if n == 1 else rf"y^{{{tex(n)}}}"


def resolver(texto: str, condicion: tuple | None = None) -> Resultado:
    res = Resultado(ecuacion=texto, metodo=NOMBRE)
    try:
        f = leer_ecuacion(texto)
    except ErrorDeEntrada as exc:
        res.error = str(exc)
        return res

    coef = coeficientes(f)
    if coef is None:
        res.error = ("Esta ecuación no es de Bernoulli: debe poder escribirse como "
                     "y' + P(x)·y = Q(x)·yⁿ con n distinto de 0 y de 1.")
        return res
    P, Q, n = coef
    res.aplica = True
    pasos = res.pasos
    m = 1 - n                                  # exponente del cambio v = y^(1-n)

    pasos.append(Paso(
        "Identificar la forma de Bernoulli",
        "Pasamos el término con y a la izquierda. Queda y' + P(x)·y = Q(x)·yⁿ: sería lineal "
        "si no fuera por el factor yⁿ de la derecha. Identificamos P, Q y el exponente n.",
        rf"y' + {factor_tex(P)}\, y = {factor_tex(Q)}\, {_yn_tex(n)}"
        rf"\qquad P = {tex(P)},\; Q = {tex(Q)},\; n = {tex(n)}",
    ))

    if n.is_positive:
        res.soluciones_constantes = ["y = 0"]
        pasos.append(Paso(
            "Solución y = 0",
            "Como n > 0, la función y = 0 cumple la ecuación. La anotamos ahora porque en el "
            "siguiente paso dividiremos entre yⁿ y se perdería.",
            "y = 0",
        ))

    pasos.append(Paso(
        "Hacer el cambio de variable",
        "La idea es eliminar la potencia yⁿ. Dividimos toda la ecuación entre yⁿ y llamamos "
        "v = y^(1−n). Por la regla de la cadena, v' = (1−n)·y^(−n)·y', que es justo el "
        "término que aparece al dividir.",
        rf"v = y^{{{tex(m)}}}, \qquad v' = {tex(m)}\, y^{{{tex(-n)}}}\, y'",
    ))

    P_v, Q_v = sp.simplify(m * P), sp.simplify(m * Q)
    pasos.append(Paso(
        "Obtener la ecuación lineal en v",
        f"Al dividir entre yⁿ queda y^(−n)·y' + P·y^(1−n) = Q. Sustituimos y^(1−n) = v e "
        f"y^(−n)·y' = v'/(1−n), y multiplicamos por (1−n) = {m}. El resultado es lineal en v.",
        rf"v' + {factor_tex(P_v)}\, v = {tex(Q_v)}",
    ))

    pasos_lineal, v_sol, error = metodo_factor_integrante(P_v, Q_v, v="v")
    pasos.extend(pasos_lineal)
    if v_sol is None:
        res.error = error
        return res

    # --- Volver a y ------------------------------------------------------
    relacion = sp.Eq(y**m, v_sol)
    try:
        candidatas = sp.solve(relacion, y)
    except NotImplementedError:
        candidatas = []
    explicitas = []
    if 0 < len(candidatas) <= 2 and all(es_legible(c) for c in candidatas):
        explicitas = [absorber_constante(simplificar(c))[0] for c in candidatas]

    if explicitas:
        sol_tex = r",\quad ".join(rf"y = {tex(s)}" for s in explicitas)
        pasos.append(Paso(
            "Volver a la variable y",
            f"Deshacemos el cambio: como v = y^({tex(m)}), despejamos y a partir de la "
            "solución encontrada para v.",
            rf"y^{{{tex(m)}}} = {tex(v_sol)} \;\Longrightarrow\; {sol_tex}",
        ))
        res.solucion_general = sol_tex
        particular = None
        if condicion is not None:
            particular = aplicar_condicion(res, explicitas, C, condicion, f)
        verificar_explicita(res, f, [particular] if particular is not None else explicitas)
        return res

    # Forma implícita y^(1-n) = v(x)
    res.solucion_general = rf"y^{{{tex(m)}}} = {tex(v_sol)}"
    pasos.append(Paso(
        "Volver a la variable y",
        "Deshacemos el cambio v = y^(1−n). Despejar y daría una fórmula complicada, así que "
        "dejamos la solución en esta forma, que es igual de válida.",
        res.solucion_general,
    ))
    if condicion is not None:
        x0, y0 = (sp.nsimplify(c) for c in condicion)
        valores = sp.solve(sp.Eq(y0**m, v_sol.subs(x, x0)), C)
        if valores:
            part = simplificar(v_sol.subs(C, valores[0]))
            res.solucion_particular = rf"y^{{{tex(m)}}} = {tex(part)}"
            pasos.append(Paso(
                "Aplicar la condición inicial",
                f"Sustituimos x = {x0}, y = {y0} para hallar C.",
                rf"C = {tex(valores[0])} \;\Longrightarrow\; {res.solucion_particular}",
            ))
    G = y**m - v_sol
    dydx = sp.simplify(-sp.diff(G, x) / sp.diff(G, y))
    res.verificada = sp.simplify(dydx - f) == 0
    if res.verificada:
        pasos.append(Paso(
            "Comprobar la solución",
            "Derivamos la relación implícitamente y despejamos y'. Debe salir la ecuación original.",
            rf"y' = {tex(dydx)}\;\checkmark",
        ))
    return res
