"""
Método del FACTOR INTEGRANTE para ecuaciones LINEALES de primer orden, paso a paso.

Una EDO de primer orden es lineal cuando y y su derivada aparecen solo a la
primera potencia y sin multiplicarse entre sí:

    y' + P(x) y = Q(x)

La idea del método es multiplicar por una función μ(x) que convierte el lado
izquierdo en la derivada de un producto, (μ y)', que se integra directamente.
"""

from __future__ import annotations

import sympy as sp

from comun import (
    x, y, C, Paso, Resultado, ErrorDeEntrada, leer_ecuacion,
    es_elemental, tex, factor_tex, absorber_constante, simplificar, aplicar_condicion, verificar_explicita,
)

NOMBRE = "lineales"


def coeficientes(f: sp.Expr):
    """
    Si y' = f(x, y) es lineal, devuelve (P, Q) con y' + P y = Q; si no, None.
    f es lineal en y cuando su derivada respecto de y no depende de y.
    """
    a = sp.simplify(sp.diff(f, y))
    if a.has(y):
        return None
    P = sp.simplify(-a)
    Q = sp.simplify(f - a * y)
    if Q.has(y):
        return None
    return P, Q


def aplica(f: sp.Expr, texto: str = "") -> bool:
    c = coeficientes(f)
    # Con P = 0 la ecuación es y' = Q(x): una integral directa, no hace falta el método.
    return c is not None and c[0] != 0


def _forma_estandar_tex(P, Q) -> str:
    if P == 0:
        izq = "y'"
    elif P == 1:
        izq = "y' + y"
    elif P == -1:
        izq = "y' - y"
    else:
        texto = tex(P)
        signo = "" if texto.startswith("-") else "+ "
        izq = f"y' {signo}{factor_tex(P)}\\, y" if signo else f"y' {texto}\\, y"
    return f"{izq} = {tex(Q)}"


def metodo_factor_integrante(P: sp.Expr, Q: sp.Expr, v: str = "y"):
    """
    Resuelve v' + P(x)·v = Q(x) con factor integrante y genera los pasos.
    `v` es el nombre que se muestra para la incógnita: "y" en una lineal, "v" cuando
    la lineal sale de un cambio de variable (Bernoulli).
    Devuelve (pasos, solución, error); la solución es None si no se pudo integrar.
    """
    pasos = []
    integral_P = sp.integrate(P, x)
    if not es_elemental(integral_P):
        return pasos, None, "La integral de P(x) no tiene primitiva elemental."
    mu = sp.simplify(sp.exp(integral_P))
    explicacion_mu = (
        f"Buscamos una función μ(x) tal que, al multiplicar la ecuación por ella, el lado "
        f"izquierdo sea la derivada de μ·{v}. Eso ocurre si μ' = P·μ, cuya solución es "
        "μ = e^(∫P dx). No hace falta sumar constante: basta un factor que funcione."
    )
    if integral_P.has(sp.log):
        explicacion_mu += (" Al integrar aparece un logaritmo; tomamos x en el intervalo "
                           "donde su argumento es positivo, así e^(ln u) = u.")
    pasos.append(Paso(
        "Calcular el factor integrante",
        explicacion_mu,
        rf"\mu(x) = e^{{\int {factor_tex(P)}\, dx}} = e^{{{tex(integral_P)}}}"
        + ("" if mu == sp.exp(integral_P) else rf" = {tex(mu)}"),
    ))

    mu_Q = sp.simplify(mu * Q)
    pasos.append(Paso(
        "Multiplicar por μ(x)",
        f"Al multiplicar toda la ecuación por μ, el lado izquierdo μ·{v}' + μ·P·{v} es "
        f"exactamente la derivada del producto μ·{v} (regla del producto). Por eso se "
        "elige así el factor.",
        rf"\frac{{d}}{{dx}}\left[{factor_tex(mu)}\, {v}\right] = {tex(mu_Q)}",
    ))

    integral_muQ = sp.integrate(mu_Q, x)
    if not es_elemental(integral_muQ):
        pasos.append(Paso(
            "Integrar ambos lados",
            "La integral del lado derecho no se puede expresar con funciones elementales.",
            rf"{factor_tex(mu)}\, {v} = \int {factor_tex(mu_Q)}\, dx + C",
        ))
        return pasos, None, ("La integral de μ(x)·Q(x) no tiene primitiva elemental; la "
                             "solución queda indicada con la integral.")
    integral_muQ = simplificar(integral_muQ)
    pasos.append(Paso(
        "Integrar ambos lados",
        f"Integrar la derivada de μ·{v} devuelve μ·{v}. A la derecha queda una integral solo "
        "en x, y aquí sí se suma la constante C: de ella sale toda la familia de soluciones.",
        rf"{factor_tex(mu)}\, {v} = \int {factor_tex(mu_Q)}\, dx = {tex(integral_muQ)} + C",
    ))

    sol = sp.expand(simplificar((integral_muQ + C) / mu))
    sol = sp.collect(sol, C)
    sol, _ = absorber_constante(sol)
    pasos.append(Paso(
        f"Despejar {v}",
        f"Dividimos entre μ(x). El término con C es la solución de la parte homogénea "
        f"({v}' + P·{v} = 0) y el resto es una solución particular de la ecuación completa.",
        rf"{v} = {tex(sol)}",
    ))
    return pasos, sol, ""


def resolver(texto: str, condicion: tuple | None = None) -> Resultado:
    res = Resultado(ecuacion=texto, metodo=NOMBRE)
    try:
        f = leer_ecuacion(texto)
    except ErrorDeEntrada as exc:
        res.error = str(exc)
        return res

    pasos = res.pasos
    coef = coeficientes(f)
    if coef is None:
        res.error = ("Esta ecuación no es lineal: y aparece elevada a una potencia, "
                     "dentro de otra función o multiplicada por y'.")
        return res
    P, Q = coef
    if P == 0:
        res.error = ("Aquí y no aparece: la ecuación es y' = Q(x) y basta con integrar "
                     "ambos lados directamente.")
        return res
    res.aplica = True

    pasos.append(Paso(
        "Escribir en forma estándar",
        "Pasamos todos los términos con y a la izquierda y dejamos solo funciones de x "
        "a la derecha. La forma y' + P(x)·y = Q(x) es la que exige el método, y el "
        "coeficiente de y' tiene que ser 1.",
        _forma_estandar_tex(P, Q),
    ))
    pasos.append(Paso(
        "Identificar P(x) y Q(x)",
        "P(x) es lo que multiplica a y; Q(x) es el término independiente. Con P(x) se "
        "construye el factor integrante.",
        rf"P(x) = {tex(P)}, \qquad Q(x) = {tex(Q)}",
    ))

    pasos_fi, sol, error = metodo_factor_integrante(P, Q)
    pasos.extend(pasos_fi)
    if sol is None:
        res.error = error
        return res
    res.solucion_general = rf"y = {tex(sol)}"

    particular = None
    if condicion is not None:
        particular = aplicar_condicion(res, [sol], C, condicion, f)
    verificar_explicita(res, f, [particular] if particular is not None else [sol])
    return res
