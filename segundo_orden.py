"""
EDOs LINEALES DE SEGUNDO ORDEN CON COEFICIENTES CONSTANTES, paso a paso.

    a·y'' + b·y' + c·y = g(x)

1. Se resuelve la parte homogénea (g = 0) con la ecuación característica
   a·r² + b·r + c = 0. Según sus raíces hay tres casos:
     - reales distintas  r1 ≠ r2  ->  y_h = C1 e^(r1 x) + C2 e^(r2 x)
     - una raíz doble     r       ->  y_h = (C1 + C2 x) e^(r x)
     - complejas        α ± βi    ->  y_h = e^(α x) (C1 cos βx + C2 sin βx)
2. Si g(x) ≠ 0 se busca una solución particular y_p:
     - por COEFICIENTES INDETERMINADOS cuando g es suma de términos
       polinomio · e^(ax) · cos/sen(bx);
     - por VARIACIÓN DE PARÁMETROS en los demás casos.
3. La solución general es y = y_h + y_p. Con dos condiciones iniciales
   y(x0) = y0, y'(x0) = y1 se plantea un sistema 2x2 para C1 y C2.
"""

from __future__ import annotations

import re

import sympy as sp
from sympy.parsing.sympy_parser import parse_expr

from comun import (
    x, y, Paso, Resultado, ErrorDeEntrada, tex, factor_tex, es_elemental, simplificar,
    con_valor_absoluto,
    _TRANSFORMACIONES, _LOCALES,
)

NOMBRE = "segundo_orden"

C1, C2 = sp.symbols("C_1 C_2")
r = sp.Symbol("r")
_P1, _P2 = sp.symbols("_p1 _p2")      # y' e y''

# Letras para los coeficientes indeterminados (sin C, que es de las constantes).
_LETRAS = "ABDEFGHJKLMNPQRSTUVW"


# --------------------------------------------------------------------------
# Lectura
# --------------------------------------------------------------------------

def es_segundo_orden(texto: str) -> bool:
    t = texto.replace(" ", "").replace("’", "'")
    return "''" in t or "d2y" in t or "d^2y" in t


def _normalizar(texto: str) -> str:
    if texto.count("=") != 1:
        raise ErrorDeEntrada("Escribe la ecuación con un solo signo «=».")
    t = texto.replace("’", "'").replace("″", "''").replace("′", "'")
    if "'''" in t.replace(" ", "") or "d3y" in t or "d^3y" in t:
        raise ErrorDeEntrada("Por ahora resuelvo ecuaciones hasta de segundo orden (y'').")
    t = re.sub(r"d\^?2\s*y\s*/\s*dx\s*\^?2", " _p2 ", t)
    t = t.replace("y''", " _p2 ").replace("dy/dx", " _p1 ").replace("y'", " _p1 ")
    return re.sub(r"\s+", " ", t)


def _parsear(lado: str) -> sp.Expr:
    lado = lado.strip()
    if not lado:
        raise ErrorDeEntrada("Falta uno de los lados de la ecuación.")
    try:
        return parse_expr(lado, local_dict={**_LOCALES, "_p1": _P1, "_p2": _P2},
                          transformations=_TRANSFORMACIONES)
    except Exception as exc:  # noqa: BLE001
        raise ErrorDeEntrada(f"No entendí la expresión «{lado}».") from exc


def leer(texto: str):
    """Devuelve (a, b, c, g) con a·y'' + b·y' + c·y = g(x)."""
    izq, der = _normalizar(texto).split("=")
    e = sp.expand(_parsear(izq) - _parsear(der))
    if not e.has(_P2):
        raise ErrorDeEntrada("La ecuación debe contener y''.")
    extra = e.free_symbols - {x, y, _P1, _P2}
    if extra:
        nombres = ", ".join(sorted(str(s) for s in extra))
        raise ErrorDeEntrada(f"La ecuación solo puede usar x e y (apareció: {nombres}).")
    a, b, c = e.coeff(_P2), e.coeff(_P1), e.coeff(y)
    resto = sp.expand(e - a * _P2 - b * _P1 - c * y)
    if any(s.has(_P1, _P2, y) for s in (a, b, c, resto)):
        raise ErrorDeEntrada(
            "La ecuación no es lineal: y, y' o y'' aparecen elevadas a una potencia, "
            "multiplicadas entre sí o dentro de otra función."
        )
    if a.has(x) or b.has(x) or c.has(x):
        raise ErrorDeEntrada(
            "Por ahora resuelvo ecuaciones de segundo orden con coeficientes constantes "
            "(números delante de y'', y' e y). Esta tiene coeficientes que dependen de x."
        )
    return a, b, c, sp.simplify(-resto)


# --------------------------------------------------------------------------
# Presentación
# --------------------------------------------------------------------------

def _termino(coef, simbolo: str, primero: bool) -> str:
    if coef == 0:
        return ""
    if coef == 1:
        t = simbolo
    elif coef == -1:
        t = "-" + simbolo
    else:
        t = f"{factor_tex(coef)}\\, {simbolo}"
    if primero:
        return t
    return f" - {t[1:]}" if t.startswith("-") else f" + {t}"


def _forma_tex(p, q, g) -> str:
    izq = "y''" + _termino(p, "y'", False) + _termino(q, "y", False)
    return f"{izq} = {tex(g)}"


def _caracteristica_tex(p, q) -> str:
    return "r^2" + _termino(p, "r", False) + _termino(q, "", False).rstrip("\\, ") + " = 0"


# --------------------------------------------------------------------------
# Parte homogénea
# --------------------------------------------------------------------------

def _homogenea(p, q, pasos):
    """Devuelve (y_h, [y1, y2], raices) con raices = {raíz: multiplicidad}."""
    polinomio = r**2 + p * r + q
    pasos.append(Paso(
        "Plantear la ecuación característica",
        "Probamos soluciones de la forma y = e^(r x). Al sustituirlas, y' = r e^(r x) y "
        "y'' = r² e^(r x); como e^(r x) nunca es cero, se puede dividir y queda una "
        "ecuación de segundo grado en r.",
        _caracteristica_tex(p, q),
    ))
    D = sp.simplify(p**2 - 4 * q)
    raices = sp.roots(sp.Poly(polinomio, r))
    if D > 0:
        r1, r2 = sorted(raices, key=lambda v: float(v))
        pasos.append(Paso(
            "Resolver la ecuación característica",
            "El discriminante p² − 4q es positivo, así que hay dos raíces reales distintas.",
            rf"\Delta = {tex(D)} > 0 \;\Longrightarrow\; r_1 = {tex(r1)}, \quad r_2 = {tex(r2)}",
        ))
        y1, y2 = sp.exp(r1 * x), sp.exp(r2 * x)
        caso = ("Con dos raíces reales distintas, e^(r₁x) y e^(r₂x) son dos soluciones "
                "independientes, y la solución homogénea es su combinación lineal.")
    elif D == 0:
        r0 = list(raices)[0]
        pasos.append(Paso(
            "Resolver la ecuación característica",
            "El discriminante es cero, así que hay una sola raíz (doble).",
            rf"\Delta = 0 \;\Longrightarrow\; r_1 = r_2 = {tex(r0)}",
        ))
        y1, y2 = sp.exp(r0 * x), x * sp.exp(r0 * x)
        caso = ("Con una raíz doble solo sale una exponencial, e^(rx). La segunda solución "
                "independiente se obtiene multiplicándola por x: x·e^(rx).")
    else:
        alfa = sp.simplify(-p / 2)
        beta = sp.simplify(sp.sqrt(-D) / 2)
        pasos.append(Paso(
            "Resolver la ecuación característica",
            "El discriminante es negativo, así que las raíces son complejas conjugadas "
            "α ± βi.",
            rf"\Delta = {tex(D)} < 0 \;\Longrightarrow\; r = {tex(alfa)} \pm {factor_tex(beta)}\, i",
        ))
        y1 = sp.exp(alfa * x) * sp.cos(beta * x)
        y2 = sp.exp(alfa * x) * sp.sin(beta * x)
        caso = ("Con raíces complejas α ± βi, por la fórmula de Euler las soluciones reales "
                "son e^(αx)·cos(βx) y e^(αx)·sen(βx).")
    yh = C1 * y1 + C2 * y2
    if D == 0:
        yh = (C1 + C2 * x) * sp.exp(list(raices)[0] * x)
    elif D < 0 and sp.simplify(-p / 2) != 0:
        yh = sp.exp(sp.simplify(-p / 2) * x) * (C1 * sp.cos(sp.simplify(sp.sqrt(-D) / 2) * x)
                                               + C2 * sp.sin(sp.simplify(sp.sqrt(-D) / 2) * x))
    pasos.append(Paso("Escribir la solución homogénea", caso, rf"y_h = {tex(yh)}"))
    return yh, [y1, y2], raices


# --------------------------------------------------------------------------
# Solución particular
# --------------------------------------------------------------------------

def _lineal_en_x(arg):
    """Si arg = k·x + m devuelve (k, m); si no, None."""
    if not arg.has(x):
        return None
    k = sp.diff(arg, x)
    if k.has(x):
        return None
    return k, sp.simplify(arg - k * x)


def _forma_de_termino(t):
    """Si t = cte·x^n·e^(ax)·cos/sen(bx) devuelve (a, b, n); si no, None."""
    a, b, trig, n = sp.S.Zero, sp.S.Zero, False, 0
    for f in sp.Mul.make_args(t):
        if not f.has(x):
            continue
        if isinstance(f, sp.exp):
            km = _lineal_en_x(f.args[0])
            if km is None:
                return None
            a += km[0]
        elif isinstance(f, (sp.sin, sp.cos)):
            km = _lineal_en_x(f.args[0])
            if trig or km is None or km[1] != 0:
                return None
            trig, b = True, abs(km[0])
        elif f.is_polynomial(x):
            n += sp.degree(f, x)
        else:
            return None
    return a, b, n


def _coeficientes_indeterminados(p, q, g, raices, pasos):
    if g.has(sp.sinh, sp.cosh):
        g = g.rewrite(sp.exp)
    grupos: dict[tuple, int] = {}
    for t in sp.Add.make_args(sp.expand(g)):
        forma = _forma_de_termino(t)
        if forma is None:
            return None
        a, b, n = forma
        grupos[(a, b)] = max(grupos.get((a, b), 0), n)

    letras = iter(_LETRAS)
    incognitas, prueba, notas = [], sp.S.Zero, []
    for (a, b), n in grupos.items():
        raiz = a + b * sp.I
        s = sum(m for z, m in raices.items() if sp.simplify(z - raiz) == 0)
        P = sp.S.Zero
        Q = sp.S.Zero
        for k in range(n + 1):
            A = sp.Symbol(next(letras)); incognitas.append(A); P += A * x**k
            if b != 0:
                B = sp.Symbol(next(letras)); incognitas.append(B); Q += B * x**k
        base = sp.exp(a * x) if a != 0 else sp.S.One
        parte = (P * sp.cos(b * x) + Q * sp.sin(b * x)) if b != 0 else P
        prueba += x**s * base * parte
        if s:
            notas.append(f"{tex(raiz)}")
    explicacion = ("La forma de y_p imita a g(x): para un polinomio por e^(ax) por seno o "
                   "coseno de bx se propone un polinomio del mismo grado con coeficientes "
                   "desconocidos, por e^(ax), con seno y coseno a la vez.")
    if notas:
        explicacion += (" Como " + ", ".join(notas) + " ya es raíz de la ecuación "
                        "característica, esa parte de la propuesta ya sería solución de la "
                        "homogénea; por eso se multiplica por x (o por x² si la raíz es doble).")
    pasos.append(Paso("Proponer la forma de la solución particular", explicacion,
                      rf"y_p = {tex(prueba)}"))

    residuo = sp.expand(sp.diff(prueba, x, 2) + p * sp.diff(prueba, x) + q * prueba - g)
    residuo = sp.powsimp(residuo)
    funciones = sorted(residuo.atoms(sp.exp, sp.sin, sp.cos), key=str)
    marcas = sp.symbols(f"_f0:{len(funciones)}") if funciones else ()
    reemplazado = residuo.subs(dict(zip(funciones, marcas)))
    try:
        ecuaciones = sp.Poly(reemplazado, x, *marcas).coeffs()
    except sp.PolynomialError:
        return None
    sol = sp.solve(ecuaciones, incognitas, dict=True)
    if not sol:
        return None
    sol = sol[0]
    if any(v not in sol for v in incognitas):
        return None
    yp = simplificar(prueba.subs(sol))
    valores = r", \quad ".join(f"{tex(v)} = {tex(sol[v])}" for v in incognitas)
    pasos.append(Paso(
        "Hallar los coeficientes",
        "Derivamos y_p dos veces, sustituimos en la ecuación e igualamos los coeficientes "
        "de los términos semejantes de ambos lados. Sale un sistema de ecuaciones lineales "
        "para los coeficientes desconocidos.",
        valores,
    ))
    pasos.append(Paso("Escribir la solución particular",
                      "Reemplazamos los coeficientes en la forma propuesta.",
                      rf"y_p = {tex(yp)}"))
    return yp


def _variacion_de_parametros(g, base, pasos):
    y1, y2 = base
    W = sp.simplify(y1 * sp.diff(y2, x) - sp.diff(y1, x) * y2)
    pasos.append(Paso(
        "Usar variación de parámetros",
        "g(x) no tiene la forma polinomio · exponencial · seno/coseno, así que no sirven los "
        "coeficientes indeterminados. Buscamos y_p = u₁·y₁ + u₂·y₂, donde y₁, y₂ son las "
        "soluciones de la homogénea. Primero calculamos el wronskiano, que no es cero porque "
        "y₁ e y₂ son independientes.",
        rf"y_1 = {tex(y1)}, \quad y_2 = {tex(y2)}, \quad W = y_1 y_2' - y_1' y_2 = {tex(W)}",
    ))
    du1 = sp.simplify(-y2 * g / W)
    du2 = sp.simplify(y1 * g / W)
    u1 = sp.integrate(du1, x)
    u2 = sp.integrate(du2, x)
    if not (es_elemental(u1) and es_elemental(u2)):
        pasos.append(Paso(
            "Integrar u₁' y u₂'",
            "Alguna de estas integrales no tiene primitiva elemental.",
            rf"u_1 = \int {factor_tex(du1)}\, dx, \quad u_2 = \int {factor_tex(du2)}\, dx",
        ))
        return None
    u1, u2 = simplificar(u1), simplificar(u2)
    pasos.append(Paso(
        "Integrar u₁' y u₂'",
        "Las fórmulas u₁' = −y₂·g/W y u₂' = y₁·g/W salen de resolver el sistema que imponen "
        "las condiciones del método. No se suman constantes: solo hace falta una y_p.",
        rf"u_1 = \int {factor_tex(du1)}\, dx = {tex(con_valor_absoluto(u1))}, \quad "
        rf"u_2 = \int {factor_tex(du2)}\, dx = {tex(con_valor_absoluto(u2))}",
    ))
    yp = simplificar(u1 * y1 + u2 * y2)
    pasos.append(Paso("Escribir la solución particular", "y_p = u₁·y₁ + u₂·y₂.",
                      rf"y_p = {tex(con_valor_absoluto(yp))}"))
    return yp


# --------------------------------------------------------------------------
# Resolver
# --------------------------------------------------------------------------

def _cumple(sol, p, q, g) -> bool:
    return sp.simplify(sp.diff(sol, x, 2) + p * sp.diff(sol, x) + q * sol - g) == 0


def resolver(texto: str, condicion: tuple | None = None) -> Resultado:
    res = Resultado(ecuacion=texto, metodo=NOMBRE)
    try:
        a, b, c, g = leer(texto)
    except ErrorDeEntrada as exc:
        res.error = str(exc)
        return res
    res.aplica = True
    pasos = res.pasos
    p, q, g = sp.nsimplify(b / a), sp.nsimplify(c / a), sp.simplify(g / a)

    pasos.append(Paso(
        "Escribir en forma estándar",
        "Es una ecuación lineal de segundo orden con coeficientes constantes. Dividimos "
        "entre el coeficiente de y'' para que quede y'' + p·y' + q·y = g(x).",
        _forma_tex(p, q, g),
    ))

    yh, base, raices = _homogenea(p, q, pasos)

    if g == 0:
        general = yh
        general_tex = tex(general)
    else:
        yp = _coeficientes_indeterminados(p, q, g, raices, pasos)
        if yp is None:
            yp = _variacion_de_parametros(g, base, pasos)
        if yp is None:
            res.error = "No pude hallar una solución particular con funciones elementales."
            return res
        general = yh + yp
        yp_tex = tex(con_valor_absoluto(yp)) if yp.has(sp.log) else tex(yp)
        general_tex = tex(yh) + (" " if yp_tex.startswith("-") else " + ") + yp_tex
        pasos.append(Paso(
            "Sumar homogénea y particular",
            "La solución general de la ecuación completa es la de la homogénea (con las dos "
            "constantes) más una solución particular.",
            rf"y = y_h + y_p = {general_tex}",
        ))
    res.solucion_general = rf"y = {general_tex}"

    final = general
    if condicion is not None:
        final = _aplicar_condiciones(res, general, condicion)
    objetivo = final if final is not None else general
    res.verificada = _cumple(objetivo, p, q, g)
    if res.verificada:
        pasos.append(Paso(
            "Comprobar la solución",
            "Derivamos dos veces y sustituimos en la ecuación: el lado izquierdo da "
            "exactamente g(x).",
            "y''" + _termino(p, "y'", False) + _termino(q, "y", False)
            + rf" = {tex(g)}\;\checkmark",
        ))
    return res


def _aplicar_condiciones(res: Resultado, general, condicion):
    if len(condicion) < 3 or condicion[2] in (None, ""):
        aviso = ("Una ecuación de segundo orden tiene dos constantes (C₁ y C₂), así que "
                 "hacen falta dos condiciones: y(x₀) y y'(x₀).")
        res.pasos.append(Paso("Aplicar las condiciones iniciales", aviso))
        res.aviso_condicion = aviso
        return None
    x0, y0, d0 = (sp.nsimplify(v) for v in condicion[:3])
    derivada = sp.diff(general, x)
    e1 = sp.Eq(sp.simplify(general.subs(x, x0)), y0)
    e2 = sp.Eq(sp.simplify(derivada.subs(x, x0)), d0)
    sol = sp.solve([e1, e2], [C1, C2], dict=True)
    sistema = rf"\begin{{cases}} y({tex(x0)}) = {tex(e1.lhs)} = {tex(y0)} \\ " \
              rf"y'({tex(x0)}) = {tex(e2.lhs)} = {tex(d0)} \end{{cases}}"
    if not sol:
        aviso = "El sistema para C₁ y C₂ no tiene solución con estas condiciones."
        res.pasos.append(Paso("Aplicar las condiciones iniciales", aviso, sistema))
        res.aviso_condicion = aviso
        return None
    sol = sol[0]
    res.pasos.append(Paso(
        "Plantear el sistema con las condiciones",
        f"Necesitamos y' para usar la segunda condición. Sustituimos x = {x0} en y y en y': "
        "salen dos ecuaciones lineales con las dos incógnitas C₁ y C₂.",
        rf"\begin{{gathered}} y' = {tex(derivada)} \\[4pt] {sistema} \end{{gathered}}",
    ))
    particular = simplificar(general.subs(sol))
    part_tex = rf"y = {tex(particular)}"
    res.pasos.append(Paso(
        "Resolver el sistema",
        "Con los valores de C₁ y C₂ obtenemos la única curva solución que pasa por el punto "
        "con la pendiente indicada.",
        rf"C_1 = {tex(sol.get(C1, C1))}, \quad C_2 = {tex(sol.get(C2, C2))}"
        rf"\;\Longrightarrow\; {part_tex}",
    ))
    res.solucion_particular = part_tex
    res._particular = particular      # para las pruebas (no se envía a la interfaz)
    return particular
