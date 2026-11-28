"""Pruebas del método de segundo orden (coeficientes constantes)."""
import sympy as sp
import pytest

from resolver import resolver
from segundo_orden import leer, C1, C2
from comun import x, ErrorDeEntrada


def ok(ecuacion, condicion=None):
    r = resolver(ecuacion, condicion)
    assert not r.error, r.error
    assert r.metodo == "segundo_orden"
    assert r.verificada is True
    return r


@pytest.mark.parametrize("ecuacion, esperado", [
    ("y'' - 3y' + 2y = 0", "C_{1} e^{x} + C_{2} e^{2 x}"),                 # reales distintas
    ("y'' - 4y' + 4y = 0", r"\left(C_{1} + C_{2} x\right) e^{2 x}"),       # raíz doble
    ("y'' + 4y = 0", r"C_{1} \cos{\left(2 x \right)} + C_{2} \sin{\left(2 x \right)}"),  # complejas
])
def test_tres_casos(ecuacion, esperado):
    assert esperado in ok(ecuacion).solucion_general


def test_complejas_con_parte_real():
    r = ok("y'' + 2y' + 5y = 0")
    assert "e^{- x}" in r.solucion_general


@pytest.mark.parametrize("ecuacion", [
    "y'' - 3y' + 2y = e^(3x)",
    "y'' - 3y' + 2y = e^x",                 # resonancia simple: x·e^x
    "y'' - 2y' + y = e^x",                  # resonancia doble: x²·e^x
    "y'' + y = sin(x)",                     # resonancia trigonométrica
    "y'' + y = x^2",
    "y'' + y' = x",                         # r = 0 es raíz
    "y'' - y = x e^x + cos(x)",             # suma de términos
    "2y'' + 8y = 4cos(2x)",                 # coeficiente delante de y''
    "y'' = 6x",
    "y'' + 4y = sinh(x)",
])
def test_coeficientes_indeterminados(ecuacion):
    r = ok(ecuacion)
    assert any(p.titulo == "Proponer la forma de la solución particular" for p in r.pasos)


@pytest.mark.parametrize("ecuacion", ["y'' + y = sec(x)", "y'' + y = tan(x)",
                                      "y'' + 2y' + y = e^(-x)/x"])
def test_variacion_de_parametros(ecuacion):
    r = ok(ecuacion)
    assert any(p.titulo == "Usar variación de parámetros" for p in r.pasos)


@pytest.mark.parametrize("ecuacion, condicion, esperado", [
    ("y'' + 4y = 0", (0, 1, 2), sp.sin(2 * x) + sp.cos(2 * x)),
    ("y'' - 3y' + 2y = e^x", (0, 1, 0), (1 - x) * sp.exp(x)),
    ("y'' = 6x", (0, 1, 2), x**3 + 2 * x + 1),
    ("d2y/dx2 + 9y = 0", (0, 0, 3), sp.sin(3 * x)),
    ("y'' + y = x^2", (0, 0, 0), x**2 + 2 * sp.cos(x) - 2),
])
def test_dos_condiciones(ecuacion, condicion, esperado):
    r = ok(ecuacion, condicion)
    assert r.solucion_particular.startswith("y = ")
    assert sp.simplify(r._particular - esperado) == 0


def test_condiciones_valores_exactos():
    # Comprobación numérica directa de la particular.
    import segundo_orden as so
    a, b, c, g = leer("y'' - 3y' + 2y = e^x")
    general = C1 * sp.exp(x) + C2 * sp.exp(2 * x) - x * sp.exp(x)
    res = so.Resultado(ecuacion="", metodo="")
    part = so._aplicar_condiciones(res, general, (0, 1, 0))
    assert sp.simplify(part - (1 - x) * sp.exp(x)) == 0


def test_falta_una_condicion():
    r = resolver("y'' + 4y = 0", (0, 1))
    assert r.aviso_condicion and "dos condiciones" in r.aviso_condicion
    assert r.solucion_general


def test_coeficientes_variables():
    r = resolver("x^2 y'' + x y' - y = 0")
    assert "coeficientes constantes" in r.error


def test_tercer_orden():
    assert "segundo orden" in resolver("y''' = y").error


def test_no_lineal():
    with pytest.raises(ErrorDeEntrada):
        leer("y'' + y^2 = 0")


def test_primer_orden_sigue_igual():
    r = resolver("y' + 2y = e^x", (0, 1))
    assert r.metodo == "lineales" and r.verificada
