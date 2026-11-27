"""
Método de ECUACIONES EXACTAS, paso a paso.

Una ecuación escrita como

    M(x, y) dx + N(x, y) dy = 0

es exacta cuando existe una función F(x, y) con ∂F/∂x = M y ∂F/∂y = N.
Entonces la ecuación dice dF = 0, y la solución es simplemente F(x, y) = C.

La prueba de exactitud es ∂M/∂y = ∂N/∂x (igualdad de las derivadas cruzadas).
Si no se cumple, a veces un factor integrante μ(x) o μ(y) la vuelve exacta.
"""

from __future__ import annotations

import sympy as sp

from comun import (
    x, y, C, Paso, Resultado, ErrorDeEntrada, leer_M_N, leer_ecuacion,
    es_elemental, tex, factor_tex, simplificar, con_valor_absoluto,
)

NOMBRE = "exactas"


def _es_cero(expr) -> bool:
    return sp.simplify(expr) == 0


def factor_integrante(M: sp.Expr, N: sp.Expr):
    """
    Devuelve (μ, variable, razón) si la ecuación ya es exacta (μ = 1) o se vuelve
    exacta con un factor que dependa solo de x o solo de y; si no, None.
    """
    My, Nx = sp.diff(M, y), sp.diff(N, x)
    if _es_cero(My - Nx):
        return sp.Integer(1), None, None
    razon_x = sp.simplify((My - Nx) / N)
    if not razon_x.has(y):
        integral = sp.integrate(razon_x, x)
        if es_elemental(integral):
            return sp.simplify(sp.exp(integral)), x, razon_x
    razon_y = sp.simplify((Nx - My) / M) if M != 0 else None
    if razon_y is not None and not razon_y.has(x):
        integral = sp.integrate(razon_y, y)
        if es_elemental(integral):
            return sp.simplify(sp.exp(integral)), y, razon_y
    return None


def aplica(f: sp.Expr, texto: str = "") -> bool:
    try:
        M, N = leer_M_N(texto)
    except ErrorDeEntrada:
        return False
    if factor_integrante(M, N) is None:
        return False
    # Hay factor integrante, pero además las integrales deben ser elementales.
    return resolver(texto).aplica


def resolver(texto: str, condicion: tuple | None = None) -> Resultado:
    res = Resultado(ecuacion=texto, metodo=NOMBRE)
    try:
        M, N = leer_M_N(texto)
        f = leer_ecuacion(texto)
    except ErrorDeEntrada as exc:
        res.error = str(exc)
        return res

    pasos = res.pasos
    pasos.append(Paso(
        "Escribir en la forma M dx + N dy = 0",
        "Ordenamos la ecuación para identificar M, lo que acompaña a dx, y N, lo que "
        "acompaña a dy. Si viene con y', basta recordar que y' = dy/dx y multiplicar por dx.",
        rf"\underbrace{{{tex(M)}}}_{{M}}\, dx + \underbrace{{{tex(N)}}}_{{N}}\, dy = 0",
    ))

    # --- Prueba de exactitud ---------------------------------------------
    My, Nx = sp.simplify(sp.diff(M, y)), sp.simplify(sp.diff(N, x))
    exacta = _es_cero(My - Nx)
    pasos.append(Paso(
        "Comprobar si es exacta",
        "Si existiera F con ∂F/∂x = M y ∂F/∂y = N, sus derivadas cruzadas serían iguales: "
        "∂M/∂y = ∂²F/∂y∂x = ∂N/∂x. Por eso comparamos esas dos derivadas.",
        rf"\frac{{\partial M}}{{\partial y}} = {tex(My)}, \qquad "
        rf"\frac{{\partial N}}{{\partial x}} = {tex(Nx)}"
        + (r"\quad\Longrightarrow\quad \text{son iguales: es exacta}" if exacta
           else r"\quad\Longrightarrow\quad \text{no son iguales}"),
    ))

    # --- Factor integrante si hace falta ---------------------------------
    if not exacta:
        encontrado = factor_integrante(M, N)
        if encontrado is None:
            res.error = ("La ecuación no es exacta y no encontré un factor integrante que "
                         "dependa solo de x o solo de y. Prueba con otro método.")
            return res
        mu, variable, razon = encontrado
        if variable == x:
            explicacion = (
                "Probamos un factor integrante que dependa solo de x. Esto funciona cuando "
                "(∂M/∂y − ∂N/∂x)/N depende solo de x, y aquí se cumple. Entonces "
                "μ(x) = e^(∫ de esa expresión dx)."
            )
            formula = (rf"\frac{{M_y - N_x}}{{N}} = {tex(razon)} \;\Longrightarrow\; "
                       rf"\mu(x) = e^{{\int {factor_tex(razon)}\, dx}} = {tex(mu)}")
        else:
            explicacion = (
                "Probamos un factor integrante que dependa solo de y. Esto funciona cuando "
                "(∂N/∂x − ∂M/∂y)/M depende solo de y, y aquí se cumple. Entonces "
                "μ(y) = e^(∫ de esa expresión dy)."
            )
            formula = (rf"\frac{{N_x - M_y}}{{M}} = {tex(razon)} \;\Longrightarrow\; "
                       rf"\mu(y) = e^{{\int {factor_tex(razon)}\, dy}} = {tex(mu)}")
        pasos.append(Paso("Buscar un factor integrante", explicacion, formula))

        M, N = sp.simplify(mu * M), sp.simplify(mu * N)
        My, Nx = sp.simplify(sp.diff(M, y)), sp.simplify(sp.diff(N, x))
        pasos.append(Paso(
            "Multiplicar por el factor integrante",
            "Multiplicar toda la ecuación por μ no cambia sus soluciones, pero ahora las "
            "derivadas cruzadas sí coinciden: la nueva ecuación es exacta.",
            rf"{factor_tex(M)}\, dx + {factor_tex(N)}\, dy = 0, \qquad "
            rf"M_y = {tex(My)} = N_x",
        ))

    # --- Construir F(x, y) -----------------------------------------------
    int_M = sp.integrate(M, x)
    if not es_elemental(int_M):
        res.error = "La integral de M respecto de x no tiene primitiva elemental."
        return res
    int_M = simplificar(int_M)
    pasos.append(Paso(
        "Integrar M respecto de x",
        "Como ∂F/∂x = M, integramos M tratando a y como constante. En lugar de una "
        "constante de integración aparece una función g(y), porque cualquier cosa que "
        "dependa solo de y desaparece al derivar respecto de x.",
        rf"F(x, y) = \int {factor_tex(M)}\, dx = {tex(int_M)} + g(y)",
    ))

    g_prima = sp.simplify(N - sp.diff(int_M, y))
    pasos.append(Paso(
        "Derivar respecto de y e igualar a N",
        "Ahora usamos la otra condición, ∂F/∂y = N, para encontrar g(y). Al despejar g'(y) "
        "tienen que cancelarse todos los términos con x; si no, la ecuación no sería exacta.",
        rf"\frac{{\partial F}}{{\partial y}} = {tex(sp.diff(int_M, y))} + g'(y) = {tex(N)}"
        rf"\;\Longrightarrow\; g'(y) = {tex(g_prima)}",
    ))

    g = sp.integrate(g_prima, y)
    if not es_elemental(g):
        res.error = "La integral de g'(y) no tiene primitiva elemental."
        return res
    g = simplificar(g)
    pasos.append(Paso(
        "Integrar g'(y)",
        "Integramos respecto de y. No hace falta constante aquí: se añade una sola al final.",
        rf"g(y) = \int {factor_tex(g_prima)}\, dy = {tex(g)}" if g_prima != 0
        else r"g'(y) = 0 \;\Longrightarrow\; g(y) = 0",
    ))

    F = sp.expand(simplificar(int_M + g))
    res.aplica = True
    F_tex = tex(con_valor_absoluto(F))
    pasos.append(Paso(
        "Escribir la solución",
        "La ecuación dice que dF = 0, es decir, F no cambia a lo largo de una solución. "
        "Por eso las soluciones son las curvas de nivel F(x, y) = C.",
        rf"{F_tex} = C",
    ))
    res.solucion_general = rf"{F_tex} = C"

    # --- Condición inicial -----------------------------------------------
    if condicion is not None:
        x0, y0 = (sp.nsimplify(v) for v in condicion)
        valor = simplificar(F.subs({x: x0, y: y0}))
        part_tex = rf"{F_tex} = {tex(valor)}"
        pasos.append(Paso(
            "Aplicar la condición inicial",
            f"Sustituimos x = {x0}, y = {y0} en F para saber en qué curva de nivel está "
            "el punto. Ese valor es la C de esta solución.",
            rf"C = F({tex(x0)}, {tex(y0)}) = {tex(valor)} \;\Longrightarrow\; {part_tex}",
        ))
        res.solucion_particular = part_tex

    # --- Verificación ----------------------------------------------------
    Fx, Fy = sp.diff(F, x), sp.diff(F, y)
    res.verificada = (_es_cero(Fx - M) and _es_cero(Fy - N)
                      and _es_cero(sp.simplify(-Fx / Fy) - f))
    if res.verificada:
        pasos.append(Paso(
            "Comprobar la solución",
            "Derivamos F: su derivada respecto de x debe ser M y respecto de y debe ser N. "
            "Así dF = M dx + N dy, que es justo la ecuación.",
            rf"F_x = {tex(simplificar(Fx))} = M, \qquad F_y = {tex(simplificar(Fy))} = N"
            r"\;\checkmark",
        ))
    return res
