"""Pruebas del método de factor integrante y del despachador:  python3 test_lineales.py"""

import lineales
from resolver import resolver

CASOS = [
    # (ecuación, condición inicial, ¿lineal?)
    ("y' + 2y = e^x", None, True),
    ("y' + y = x", (0, 1), True),
    ("y' - y/x = x^2", (1, 2), True),
    ("x y' + 2y = 4x^2", None, True),
    ("y' + y tan(x) = cos(x)", None, True),
    ("y' = x + y", (0, 0), True),
    ("(1 + x^2) y' + 2x y = 1", None, True),
    ("y' + 2x y = x", None, True),
    ("y' + y = sin(x)", None, True),
    ("y' = y^2 + x", None, False),
    ("y' + y = y^3", None, False),
]

DESPACHO = [
    # (ecuación, método esperado, otros métodos esperados)
    ("y' = x*y", "separables", ["lineales", "exactas"]),
    ("y' + 2y = e^x", "lineales", ["exactas"]),
    ("y' = y^2", "separables", ["exactas"]),
    ("y' = y^2 + x", "", []),
]


def revisar_lineales():
    fallos = 0
    for ecuacion, condicion, esperado in CASOS:
        r = lineales.resolver(ecuacion, condicion)
        ok = r.aplica == esperado
        if esperado:
            ok = ok and r.verificada is True
            if condicion:
                ok = ok and r.solucion_particular != ""
        fallos += not ok
        print(f"[{'OK ' if ok else 'FALLO'}] {ecuacion:26} -> {r.solucion_general or r.error[:55]}")
        if r.solucion_particular:
            print(f"{'':35} particular: {r.solucion_particular}")
    return fallos


def revisar_despacho():
    fallos = 0
    for ecuacion, metodo, otros in DESPACHO:
        r = resolver(ecuacion)
        ok = r.metodo == metodo and r.otros_metodos == otros
        fallos += not ok
        print(f"[{'OK ' if ok else 'FALLO'}] despacho {ecuacion:14} -> {r.metodo or '—'}, otros {r.otros_metodos}")
    # El usuario puede forzar el método:
    r = resolver("y' = x*y", condicion=(0, 2), metodo="lineales")
    ok = r.metodo == "lineales" and r.verificada and r.otros_metodos == ["separables", "exactas"]
    fallos += not ok
    print(f"[{'OK ' if ok else 'FALLO'}] forzar lineales en y' = x*y -> {r.solucion_particular}")
    return fallos


if __name__ == "__main__":
    total = revisar_lineales() + revisar_despacho()
    print(f"\n{'Todo correcto' if total == 0 else f'{total} fallos'}")
    raise SystemExit(1 if total else 0)
