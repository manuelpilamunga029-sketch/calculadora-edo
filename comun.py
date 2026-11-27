"""
Piezas compartidas por todos los métodos de resolución.

Cada módulo de método (separables.py, lineales.py, ...) expone una función

    resolver(texto, condicion=None) -> Resultado

y devuelve siempre la misma estructura: una lista de Paso con título,
explicación y fórmula LaTeX. Así la interfaz los muestra todos igual.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor,
)

x, y = sp.symbols("x y")
C = sp.Symbol("C")          # constante de integración
K = sp.Symbol("K")          # constante renombrada (K = ±e^C)
_P = sp.Symbol("_p")        # símbolo auxiliar que representa y'
_DX, _DY = sp.symbols("_dx _dy")   # diferenciales en la forma M dx + N dy = 0

_TRANSFORMACIONES = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)
_LOCALES = {"x": x, "y": y, "e": sp.E, "ln": sp.log, "sen": sp.sin, "tg": sp.tan}

# Una solución explícita más larga que esto se deja en forma implícita.
MAX_OPERACIONES_EXPLICITA = 25


# --------------------------------------------------------------------------
# Estructuras de datos
# --------------------------------------------------------------------------

@dataclass
class Paso:
    titulo: str
    explicacion: str
    latex: str = ""


@dataclass
class Resultado:
    ecuacion: str
    metodo: str                         # "separables", "lineales", ...
    aplica: bool = False                # ¿el método sirve para esta ecuación?
    pasos: list[Paso] = field(default_factory=list)
    solucion_general: str = ""          # LaTeX
    solucion_particular: str = ""       # LaTeX (si hay condición inicial)
    soluciones_constantes: list[str] = field(default_factory=list)
    verificada: bool | None = None
    otros_metodos: list[str] = field(default_factory=list)
    aviso_condicion: str = ""           # la condición inicial no se pudo cumplir
    error: str = ""

    def a_dict(self) -> dict:
        """Formato JSON para enviar a la interfaz."""
        return asdict(self)


class ErrorDeEntrada(ValueError):
    """La ecuación escrita no se pudo interpretar."""


# --------------------------------------------------------------------------
# Lectura de la ecuación
# --------------------------------------------------------------------------

def _parsear_lado(texto: str) -> sp.Expr:
    texto = texto.strip()
    if not texto:
        raise ErrorDeEntrada("Falta uno de los lados de la ecuación.")
    try:
        return parse_expr(texto, local_dict={**_LOCALES, "_p": _P, "_dx": _DX, "_dy": _DY},
                          transformations=_TRANSFORMACIONES)
    except Exception as exc:  # noqa: BLE001
        raise ErrorDeEntrada(f"No entendí la expresión «{texto}».") from exc


def _normalizar(texto: str) -> str:
    """Unifica las notaciones: y' y dy/dx -> _p ; dx, dy sueltos -> _dx, _dy."""
    if texto.count("=") != 1:
        raise ErrorDeEntrada("Escribe la ecuación con un solo signo «=».")
    normal = texto.replace("dy/dx", " _p ").replace("y'", " _p ")
    # dx y dy también pegados a lo anterior: "ydx + xdy", "2x y dx", "(x+y)dy".
    # No se toca un dx/dy seguido de letras, números o paréntesis (sería otra cosa).
    normal = re.sub(r"(?<!_)d([xy])(?![A-Za-z0-9_(])", r" _d\1 ", normal)
    return re.sub(r"\s+", " ", normal)


def leer_M_N(texto: str) -> tuple[sp.Expr, sp.Expr]:
    """
    Lee la ecuación tal como está escrita y la pone en la forma M dx + N dy = 0,
    sin simplificar (para las exactas importa cómo se escribió).

    Acepta:  (2xy + 3) dx + (x^2 - 1) dy = 0   o   2xy + 3 + (x^2 - 1) y' = 0
    """
    izq, der = _normalizar(texto).split("=")
    ecuacion = sp.expand(_parsear_lado(izq) - _parsear_lado(der))

    if ecuacion.has(_DX) or ecuacion.has(_DY):
        if ecuacion.has(_P):
            raise ErrorDeEntrada("Usa la forma con dx y dy o la forma con y', no ambas.")
        M = sp.factor_terms(ecuacion.coeff(_DX))
        N = sp.factor_terms(ecuacion.coeff(_DY))
        if sp.expand(ecuacion - M * _DX - N * _DY) != 0:
            raise ErrorDeEntrada("Cada término debe ir acompañado de dx o de dy.")
    else:
        if not ecuacion.has(_P):
            raise ErrorDeEntrada("La ecuación debe contener la derivada (y' o dy/dx).")
        if sp.degree(ecuacion, _P) != 1:
            raise ErrorDeEntrada("La derivada debe aparecer a la primera potencia.")
        # N y' + M = 0  equivale a  M dx + N dy = 0
        N = sp.factor_terms(ecuacion.coeff(_P))
        M = sp.factor_terms(sp.expand(ecuacion - N * _P))
    if N == 0:
        raise ErrorDeEntrada("Falta el término con dy (o con y').")

    extra = (M.free_symbols | N.free_symbols) - {x, y}
    if extra:
        nombres = ", ".join(sorted(str(s) for s in extra))
        raise ErrorDeEntrada(f"La ecuación solo puede usar x e y (apareció: {nombres}).")
    return M, N


def leer_ecuacion(texto: str) -> sp.Expr:
    """
    Convierte el texto del usuario en f(x, y) tal que y' = f(x, y).

    Acepta formas como:  y' = x*y,  dy/dx = x^2 y,  (1+x^2) y' = 2x y,
    y también  M dx + N dy = 0.
    """
    normal = _normalizar(texto)
    if "_dx" in normal or "_dy" in normal:
        M, N = leer_M_N(texto)
        return sp.simplify(-M / N)

    izq, der = normal.split("=")
    ecuacion = _parsear_lado(izq) - _parsear_lado(der)

    if not ecuacion.has(_P):
        raise ErrorDeEntrada("La ecuación debe contener la derivada (y' o dy/dx).")

    despejes = sp.solve(ecuacion, _P)
    if len(despejes) != 1:
        raise ErrorDeEntrada(
            "No pude despejar y' de forma única; escríbela como y' = f(x, y)."
        )
    f = sp.simplify(despejes[0])

    extra = f.free_symbols - {x, y}
    if extra:
        nombres = ", ".join(sorted(str(s) for s in extra))
        raise ErrorDeEntrada(f"La ecuación solo puede usar x e y (apareció: {nombres}).")
    return f


# --------------------------------------------------------------------------
# Presentación
# --------------------------------------------------------------------------

def tex(expr) -> str:
    texto = sp.latex(expr, ln_notation=True)
    # \ln{\left(\left|{y}\right| \right)}  ->  \ln\left|y\right|
    return re.sub(r"\\ln\{\\left\(\\left\|\{(.+?)\}\\right\| \\right\)\}",
                  r"\\ln\\left|\1\\right|", texto)


def factor_tex(expr) -> str:
    """LaTeX de un factor: con paréntesis si es una suma, p. ej. (y^2 - 1) dy."""
    if isinstance(expr, sp.Add):
        return rf"\left({tex(expr)}\right)"
    return tex(expr)


def con_valor_absoluto(expr: sp.Expr) -> sp.Expr:
    """SymPy escribe log(y); en clase se escribe ln|y|. Solo para MOSTRAR."""
    return expr.replace(sp.log, lambda arg: sp.log(sp.Abs(arg)))


def es_legible(expr) -> bool:
    """Descarta fórmulas largas, con raíces cúbicas o con funciones trigonométricas inversas
    de varias ramas (arccos, arcsin): en esos casos la forma implícita es más clara."""
    if sp.count_ops(expr) > MAX_OPERACIONES_EXPLICITA:
        return False
    if expr.has(sp.acos, sp.asin):
        return False
    for potencia in expr.atoms(sp.Pow):
        exp = potencia.exp
        if exp.is_Rational and exp.q >= 3:
            return False
    return True


_NO_ELEMENTALES = (
    sp.Integral, sp.Ei, sp.expint, sp.li, sp.Li, sp.Si, sp.Ci, sp.Shi, sp.Chi,
    sp.erf, sp.erfc, sp.erfi, sp.fresnels, sp.fresnelc, sp.gamma, sp.uppergamma,
    sp.lowergamma, sp.polylog, sp.LambertW, sp.hyper, sp.meijerg,
)


def es_elemental(expr) -> bool:
    """False si la expresión tiene integrales sin resolver o funciones especiales
    (Ei, erf, ...), que no se ven en un curso de EDOs."""
    return not expr.has(*_NO_ELEMENTALES)


def simplificar(expr: sp.Expr) -> sp.Expr:
    """
    sp.simplify, salvo cuando junta senos y cosenos en un coseno desfasado
    (p. ej. sin x - cos x  ->  sqrt(2) cos(x + pi/4)), que no es como se escribe en clase.
    """
    simple = sp.simplify(expr)
    if simple.has(sp.pi) and not expr.has(sp.pi):
        return sp.expand(expr)
    return simple


def absorber_constante(expr: sp.Expr, c: sp.Symbol = C) -> tuple[sp.Expr, bool]:
    """
    Si la constante aparece siempre multiplicada por el mismo número (2C, -C, K/2),
    ese producto sigue siendo una constante arbitraria y se renombra con la misma letra.
    Solo se aplica si la expresión queda igual o más simple. Devuelve (expresión, si hubo cambio).
    """
    productos = [m for m in expr.atoms(sp.Mul) if c in m.args]
    coeficientes = {m.as_coeff_Mul()[0] for m in productos}
    if len(coeficientes) != 1:
        return expr, False
    k = coeficientes.pop()
    if not k.is_Number or k == 1 or k == 0:
        return expr, False
    nueva = expr.subs(c, c / k)
    if sp.count_ops(nueva) > sp.count_ops(expr):
        return expr, False
    return nueva, True


def renombrar_exponencial(sol: sp.Expr) -> tuple[sp.Expr, bool]:
    """Cambia e^C por K (y múltiplos como K/2 también por K) para dejar la solución limpia."""
    expandida = sp.expand(sol, power_exp=True)
    # Cualquier e^(k·C) con k un número (e^C, e^(-2C), ...) es otra constante arbitraria.
    exponenciales = [e for e in expandida.atoms(sp.exp)
                     if e.args[0].free_symbols == {C} and (e.args[0] / C).is_Number]
    if not exponenciales:
        return sol, False
    # Si aparecen varias (e^C y e^(2C)), K = e^(k0·C) con el menor exponente y las demás
    # son potencias de K: e^(2C) = K². Si no son múltiplos enteros, no se renombra.
    ks = {e: e.args[0] / C for e in exponenciales}
    k0 = min(ks.values(), key=abs)
    cambios = {}
    for e, k in ks.items():
        razon = k / k0
        if not razon.is_Integer:
            return sol, False
        cambios[e] = K ** razon
    nueva = expandida.subs(cambios)
    nueva, _ = absorber_constante(nueva, K)
    if nueva.has(C):            # C sigue apareciendo de otra forma: no se renombra
        return sol, False
    return nueva, True


# --------------------------------------------------------------------------
# Pasos finales compartidos
# --------------------------------------------------------------------------

def aplicar_condicion(res: Resultado, explicitas: list, constante: sp.Symbol,
                      condicion: tuple, f: sp.Expr | None = None) -> sp.Expr | None:
    """
    Halla el valor de la constante con y(x0) = y0 y añade el paso. Si se da f, entre
    varios valores posibles (p. ej. ±) se elige uno cuya solución cumpla la ecuación.
    """
    x0, y0 = (sp.nsimplify(v) for v in condicion)
    for cand in explicitas:
        valores = sp.solve(sp.Eq(cand.subs(x, x0), y0), constante)
        if f is not None:
            valores = [k for k in valores if satisface(f, cand.subs(constante, k))]
        if valores:
            particular = simplificar(cand.subs(constante, valores[0]))
            part_tex = rf"y = {tex(particular)}"
            res.pasos.append(Paso(
                "Aplicar la condición inicial",
                f"Sustituimos x = {x0}, y = {y0} en la solución general para hallar el "
                "valor de la constante. Así elegimos, de toda la familia de curvas, la "
                "única que pasa por ese punto.",
                rf"{tex(constante)} = {tex(valores[0])} \;\Longrightarrow\; {part_tex}",
            ))
            res.solucion_particular = part_tex
            return particular
    indefinida = any(sp.simplify(cand.subs(x, x0)).has(sp.zoo, sp.nan, sp.oo, -sp.oo)
                     or cand.subs(x, x0).is_finite is False for cand in explicitas)
    explicacion = ("Ningún valor de la constante hace que la solución pase por el punto "
                   f"({x0}, {y0}), así que este problema de valor inicial no tiene solución "
                   "en esta familia de curvas.")
    if indefinida:
        explicacion += (f" La razón es que la solución general no está definida en x = {x0} "
                        "(aparece una división entre cero). Prueba con otro valor de x₀.")
    res.pasos.append(Paso("Aplicar la condición inicial", explicacion))
    res.solucion_particular = ""
    res.aviso_condicion = explicacion
    return None


def satisface(f: sp.Expr, s: sp.Expr) -> bool:
    """¿y = s cumple y' = f(x, y)?"""
    diferencia = sp.diff(s, x) - f.subs(y, s)
    if sp.simplify(diferencia) == 0:
        return True
    # Con raíces, la igualdad vale donde la solución está definida: se comprueba con las
    # variables positivas y factorizando dentro de las raíces (sqrt(u²) = u).
    positiva = sp.posify(diferencia)[0]
    positiva = positiva.replace(lambda e: e.is_Pow and e.exp == sp.S.Half,
                                lambda e: sp.sqrt(sp.factor(e.base)))
    return sp.simplify(positiva) == 0


def verificar_explicita(res: Resultado, f: sp.Expr, soluciones: list) -> None:
    """Sustituye cada solución en y' = f(x, y) y añade el paso de comprobación."""
    res.verificada = all(satisface(f, s) for s in soluciones)
    if res.verificada:
        s = soluciones[0]
        res.pasos.append(Paso(
            "Comprobar la solución",
            "Derivamos la solución y la sustituimos en la ecuación original. Si ambos "
            "lados coinciden, la solución es correcta.",
            rf"y' = {tex(sp.simplify(sp.diff(s, x)))} = {tex(f)}"
            rf"\Big|_{{y = {tex(s)}}}\;\checkmark",
        ))
