"""Pruebas del método de ecuaciones exactas:  python3 test_exactas.py"""

import exactas
from resolver import resolver

CASOS = [
    # (ecuación, condición inicial, ¿aplica?)
    ("(2x y + 3) dx + (x^2 - 1) dy = 0", None, True),
    ("(2x y + 3) + (x^2 - 1) y' = 0", (0, 1), True),
    ("(y cos(x) + 2x e^y) dx + (sin(x) + x^2 e^y - 1) dy = 0", None, True),
    ("(3x^2 + y) dx + (x + 3y^2) dy = 0", (1, 1), True),
    ("(e^x + y) dx + (x + 2y) dy = 0", None, True),
    # No exactas, pero con factor integrante:
    ("(x y - 1) dx + (x^2 - x y) dy = 0", None, True),        # μ(x) = 1/x
    ("y dx + (2x - y e^y) dy = 0", None, True),               # μ(y) = y
    ("(2y^2 + 3x) dx + 2x y dy = 0", None, True),             # μ(x) = x
    # dx y dy pegados, sin espacios:
    ("ydx + xdy = 0", (1, 2), True),
    ("(2xy+3)dx+(x^2-1)dy=0", None, True),
    # Sin factor integrante simple:
    ("(x^2 + y^2) dx + (x^3 y) dy = 0", None, False),
]


def revisar():
    fallos = 0
    for ecuacion, condicion, esperado in CASOS:
        r = exactas.resolver(ecuacion, condicion)
        ok = r.aplica == esperado
        if esperado:
            ok = ok and r.verificada is True
            if condicion:
                ok = ok and r.solucion_particular != ""
        fallos += not ok
        print(f"[{'OK ' if ok else 'FALLO'}] {ecuacion[:46]:46} -> {r.solucion_general or r.error[:40]}")
        if r.solucion_particular:
            print(f"{'':55} particular: {r.solucion_particular}")
    return fallos


def revisar_despacho():
    fallos = 0
    for ecuacion, metodo, otros in [
        ("(2x y + 3) dx + (x^2 - 1) dy = 0", "lineales", ["exactas"]),
        ("(y cos(x) + 2x e^y) dx + (sin(x) + x^2 e^y - 1) dy = 0", "exactas", []),
        ("y' = x + y", "lineales", ["exactas"]),
    ]:
        r = resolver(ecuacion)
        ok = r.metodo == metodo and r.otros_metodos == otros
        fallos += not ok
        print(f"[{'OK ' if ok else 'FALLO'}] despacho {ecuacion[:40]:40} -> {r.metodo}, otros {r.otros_metodos}")
    return fallos


if __name__ == "__main__":
    total = revisar() + revisar_despacho()
    print(f"\n{'Todo correcto' if total == 0 else f'{total} fallos'}")
    raise SystemExit(1 if total else 0)
