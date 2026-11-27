"""
Método de VARIABLES SEPARABLES, paso a paso.

Una EDO de primer orden es separable cuando puede escribirse como

    dy/dx = g(x) * h(y)

es decir, el lado derecho se factoriza en una parte que solo depende de x
y otra que solo depende de y.
"""

from __future__ import annotations

import sympy as sp

from comun import (
    x, y, C, K, Paso, Resultado, ErrorDeEntrada, leer_ecuacion,
    es_elemental, tex, factor_tex, con_valor_absoluto, es_legible, absorber_constante,
    aplicar_condicion, verificar_explicita, renombrar_exponencial,
)

NOMBRE = "separables"


def separar(f: sp.Expr):
    """Devuelve (g(x), h(y)) si f = g(x)*h(y); si no, None."""
    partes = sp.separatevars(f, symbols=[x, y], dict=True, force=True)
    if partes is None:
        return None
    return sp.simplify(partes["coeff"] * partes[x]), sp.simplify(partes[y])


def aplica(f: sp.Expr, texto: str = "") -> bool:
    return separar(f) is not None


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
        "Despejamos la derivada para ver qué función de x e y queda del lado derecho.",
        rf"\frac{{dy}}{{dx}} = {tex(f)}",
    ))

    separacion = separar(f)
    if separacion is None:
        res.error = ("Esta ecuación no es separable: el lado derecho no se puede "
                     "escribir como un producto g(x)·h(y).")
        return res
    g, h = separacion
    res.aplica = True

    pasos.append(Paso(
        "Identificar g(x) y h(y)",
        "La ecuación es separable porque el lado derecho se factoriza en una parte que "
        "solo depende de x y otra que solo depende de y. Esto permite llevar cada "
        "variable a un lado distinto del igual.",
        rf"g(x) = {tex(g)}, \qquad h(y) = {tex(h)}",
    ))

    # --- Soluciones constantes (de equilibrio) ---------------------------
    constantes = []
    if h.has(y):
        constantes = [r for r in sp.solve(sp.Eq(h, 0), y) if r.is_real is not False]
    if constantes:
        res.soluciones_constantes = [rf"y = {tex(c)}" for c in constantes]
        pasos.append(Paso(
            "Buscar soluciones constantes",
            "Antes de dividir entre h(y) hay que ver dónde vale cero, porque ahí no se "
            "puede dividir. Si h(y₀) = 0, la función constante y = y₀ cumple la ecuación "
            "(su derivada es 0 y el lado derecho también). Las guardamos para no perderlas.",
            r",\quad ".join(res.soluciones_constantes),
        ))

    # --- Separar e integrar ----------------------------------------------
    inversa = sp.simplify(1 / h)
    pasos.append(Paso(
        "Separar las variables",
        "Dividimos entre h(y) y multiplicamos por dx. Así todo lo que tiene y queda a "
        "la izquierda junto a dy, y todo lo que tiene x a la derecha junto a dx.",
        rf"{factor_tex(inversa)}\, dy = {factor_tex(g)}\, dx",
    ))

    H = sp.integrate(inversa, y)
    G = sp.integrate(g, x)
    integral_tex = rf"\int {factor_tex(inversa)}\, dy = \int {factor_tex(g)}\, dx"
    if not es_elemental(H) or not es_elemental(G):
        res.error = ("Las integrales de este caso no tienen una primitiva elemental; "
                     "la solución solo puede dejarse indicada con integrales.")
        pasos.append(Paso(
            "Integrar ambos lados",
            "Al menos una de las integrales no se puede expresar con funciones "
            "elementales, así que la solución queda indicada.",
            integral_tex + " + C",
        ))
        return res

    pasos.append(Paso(
        "Integrar ambos lados",
        "Como cada lado depende de una sola variable, integramos el izquierdo respecto "
        "de y y el derecho respecto de x. Basta una constante C: las dos constantes de "
        "integración se juntan en una sola.",
        rf"{integral_tex}\;\Longrightarrow\; {tex(con_valor_absoluto(H))} = {tex(G)} + C",
    ))
    implicita = sp.Eq(H, G + C)

    # --- Despejar y ------------------------------------------------------
    try:
        candidatas = sp.solve(implicita, y)
    except NotImplementedError:
        candidatas = []
    explicitas = []
    # Con más de dos ramas, o alguna ilegible, la forma implícita es más clara.
    if 0 < len(candidatas) <= 2 and all(es_legible(c) for c in candidatas):
        explicitas = list(candidatas)

    if explicitas:
        hubo_exp = hubo_multiplo = False
        limpias = []
        for cand in explicitas:
            cand, r1 = renombrar_exponencial(cand)
            cand, r2 = absorber_constante(cand)
            hubo_exp |= r1
            hubo_multiplo |= r2
            limpias.append(cand)
        explicitas = list(dict.fromkeys(limpias))   # quitar repetidas
        constante = K if hubo_exp else C

        explicacion = "Despejamos y para tener la solución en forma explícita."
        if hubo_exp:
            explicacion += (
                " Al aplicar la exponencial aparece una potencia de e con C en el exponente, que es solo otra constante; "
                "la llamamos K. Como ln|y| permite y positiva o negativa, K puede ser "
                "cualquier número real distinto de cero"
            )
            if any(c == 0 for c in constantes):
                explicacion += (", y si tomamos K = 0 recuperamos la solución "
                                "constante y = 0, así que K puede ser cualquier real.")
            else:
                explicacion += "."
        if hubo_multiplo:
            explicacion += (" Un múltiplo de la constante (por ejemplo 2C) sigue siendo "
                            "una constante cualquiera, así que lo llamamos de nuevo C.")
        sol_tex = r",\quad ".join(rf"y = {tex(s)}" for s in explicitas)
        pasos.append(Paso("Despejar y", explicacion, sol_tex))
        res.solucion_general = sol_tex

        particular = None
        if condicion is not None:
            x0, y0 = (sp.nsimplify(v) for v in condicion)
            if y0 in constantes and not any(
                    sp.solve(sp.Eq(s.subs(x, x0), y0), constante) for s in explicitas):
                pasos.append(Paso(
                    "Aplicar la condición inicial",
                    f"La condición y({x0}) = {y0} coincide con la solución constante, "
                    "así que la solución del problema es esa recta horizontal.",
                    rf"y = {tex(y0)}",
                ))
                res.solucion_particular = rf"y = {tex(y0)}"
                particular = sp.Integer(y0)
            else:
                particular = aplicar_condicion(res, explicitas, constante, condicion, f)
        verificar_explicita(res, f, [particular] if particular is not None else explicitas)
        return res

    # --- Forma implícita -------------------------------------------------
    H_tex = tex(con_valor_absoluto(H))
    res.solucion_general = rf"{H_tex} = {tex(G)} + C"
    pasos.append(Paso(
        "Dejar la solución en forma implícita",
        "Despejar y no es posible o daría una fórmula complicada o con varias ramas, así "
        "que la solución se deja como una relación entre x e y. Es igual de válida.",
        res.solucion_general,
    ))

    if condicion is not None:
        x0, y0 = (sp.nsimplify(v) for v in condicion)
        valores = sp.solve(sp.Eq(con_valor_absoluto(H).subs(y, y0), G.subs(x, x0) + C), C)
        if valores:
            part_tex = rf"{H_tex} = {tex(G + valores[0])}"
            pasos.append(Paso(
                "Aplicar la condición inicial",
                f"Sustituimos x = {x0}, y = {y0} en la relación para hallar C.",
                rf"C = {tex(valores[0])} \;\Longrightarrow\; {part_tex}",
            ))
            res.solucion_particular = part_tex

    # Verificación por derivación implícita.
    F = H - G
    dydx = sp.simplify(-sp.diff(F, x) / sp.diff(F, y))
    res.verificada = sp.simplify(dydx - f) == 0
    if res.verificada:
        pasos.append(Paso(
            "Comprobar la solución",
            "Derivamos la relación implícitamente respecto de x y despejamos y'. "
            "Debe salir de nuevo la ecuación original.",
            rf"y' = {tex(dydx)}\;\checkmark",
        ))
    return res
