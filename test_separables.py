"""Pruebas del motor de variables separables. Ejecutar con:  python3 test_separables.py"""

import sympy as sp
from separables import resolver, leer_ecuacion, x, y

CASOS = [
    # (ecuación, condición inicial, ¿separable?)
    ("y' = x*y", (0, 2), True),
    ("y' = y^2", None, True),
    ("dy/dx = e^(x - y)", None, True),
    ("y' = -x/y", (0, 3), True),
    ("y' = y*(1 - y)", None, True),
    ("y' = 1 + y^2", (0, 0), True),
    ("(1 + x^2) y' = 2x y", (1, 4), True),
    ("dy/dx = x^2/(1 - y^2)", (0, 0), True),
    ("y' = cos(x)/sin(y)", None, True),
    ("x y' = y ln(x)", None, True),
    ("y' + 2y = y^(1/2)", (0, 1), True),   # e^C y e^(2C) deben quedar como K y K²
    ("y' = x + y", None, False),
    ("y' = sin(x*y)", None, False),
]


def revisar():
    fallos = 0
    for ecuacion, condicion, esperado in CASOS:
        r = resolver(ecuacion, condicion)
        ok = r.aplica == esperado
        if esperado:
            ok = ok and r.verificada is True and r.solucion_general != ""
            if condicion:
                ok = ok and r.solucion_particular != ""
        marca = "OK " if ok else "FALLO"
        fallos += not ok
        print(f"[{marca}] {ecuacion:28} -> general: {r.solucion_general or r.error[:50]}")
        if r.solucion_particular:
            print(f"{'':37} particular: {r.solucion_particular}")
    return fallos


def revisar_errores_de_entrada():
    for texto in ["y = x", "y' = x + z", "y' == x"]:
        r = resolver(texto)
        assert r.error, texto
        print(f"[OK ] entrada inválida «{texto}» -> {r.error}")


if __name__ == "__main__":
    assert leer_ecuacion("(1 + x^2) y' = 2x y") == sp.simplify(2 * x * y / (1 + x**2))
    fallos = revisar()
    revisar_errores_de_entrada()
    print(f"\n{len(CASOS) - fallos}/{len(CASOS)} casos correctos")
    raise SystemExit(1 if fallos else 0)
