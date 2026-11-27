"""Pruebas de Bernoulli y homogéneas:  python3 test_bernoulli_homogeneas.py"""

import bernoulli
import homogeneas
from resolver import resolver

BERNOULLI = [
    # (ecuación, condición inicial, ¿aplica?)
    ("y' + y = x y^2", None, True),
    ("y' - y = e^x y^2", (0, 1), True),
    ("x y' + y = x^2 y^2", None, True),
    ("y' + y/x = y^3", None, True),
    ("y' = y - y^3", None, True),
    ("y' + 2y = y^(1/2)", None, True),
    ("y' + y = x", None, False),
    ("y' = y^2 + x", None, False),
]

HOMOGENEAS = [
    ("y' = (x + y)/x", (1, 2), True),
    ("y' = (x^2 + y^2)/(x y)", None, True),
    ("y' = (y - x)/(y + x)", None, True),
    ("x y' = y + sqrt(x^2 + y^2)", None, True),
    ("x y' = y + sqrt(x^2 + y^2)", (1, 0), True),   # hay que elegir el signo correcto de K
    ("y' = y/x + x/y", (1, 1), True),
    ("y' = (y^2 + 2x y)/x^2", None, True),
    ("y' = x + y", None, False),
    ("y' = y/x", None, False),
]

DESPACHO = [
    ("y' = y^2 + x", "", []),
    ("y' - y = e^x y^2", "bernoulli", []),
    ("y' = (x^2 + y^2)/(x y)", "bernoulli", ["homogeneas"]),
    ("y' = (y - x)/(y + x)", "homogeneas", []),
]


def revisar(modulo, casos):
    fallos = 0
    for ecuacion, condicion, esperado in casos:
        r = modulo.resolver(ecuacion, condicion)
        ok = r.aplica == esperado
        if esperado:
            ok = ok and r.verificada is True
            if condicion:
                ok = ok and r.solucion_particular != ""
        fallos += not ok
        print(f"[{'OK ' if ok else 'FALLO'}] {ecuacion:28} -> {r.solucion_general or r.error[:50]}")
        if r.solucion_particular:
            print(f"{'':37} particular: {r.solucion_particular}")
    return fallos


def revisar_despacho():
    fallos = 0
    for ecuacion, metodo, otros in DESPACHO:
        r = resolver(ecuacion)
        ok = r.metodo == metodo and set(otros) <= set(r.otros_metodos)
        fallos += not ok
        print(f"[{'OK ' if ok else 'FALLO'}] despacho {ecuacion:24} -> {r.metodo or '—'}, otros {r.otros_metodos}")
    return fallos


if __name__ == "__main__":
    total = revisar(bernoulli, BERNOULLI) + revisar(homogeneas, HOMOGENEAS) + revisar_despacho()
    print(f"\n{'Todo correcto' if total == 0 else f'{total} fallos'}")
    raise SystemExit(1 if total else 0)
