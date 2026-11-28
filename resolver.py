"""
Despachador: recibe la ecuación y elige el método para resolverla.

Uso desde la app (Pyodide) o desde Python:

    from resolver import resolver
    resolver("y' + 2y = e^x")                      # detección automática
    resolver("y' = x*y", metodo="lineales")        # método elegido por el usuario
    resolver("y' = x*y", condicion=(0, 2))         # con y(0) = 2
    resolver("(2xy + 3) dx + (x^2 - 1) dy = 0")    # forma M dx + N dy = 0
"""

from __future__ import annotations

import separables
import lineales
import exactas
import bernoulli
import homogeneas
import segundo_orden
from comun import Resultado, ErrorDeEntrada, leer_ecuacion

# Orden en que se prueban: primero el método más sencillo de aplicar a mano.
METODOS = [separables, lineales, exactas, bernoulli, homogeneas]
MODULOS = {m.NOMBRE: m for m in METODOS}

NOMBRES_BONITOS = {
    "separables": "Variables separables",
    "lineales": "Lineal (factor integrante)",
    "exactas": "Exacta",
    "bernoulli": "Bernoulli",
    "homogeneas": "Homogénea",
    "segundo_orden": "Segundo orden (coeficientes constantes)",
}


def metodos_aplicables(texto: str) -> list[str]:
    """Lista de métodos que sirven para la ecuación, sin resolverla."""
    f = leer_ecuacion(texto)
    return [m.NOMBRE for m in METODOS if m.aplica(f, texto)]


def resolver(texto: str, condicion: tuple | None = None,
             metodo: str | None = None) -> Resultado:
    # Las de segundo orden (con y'') tienen su propio módulo.
    if segundo_orden.es_segundo_orden(texto):
        return segundo_orden.resolver(texto, condicion)
    if condicion is not None and len(condicion) > 2:
        condicion = tuple(condicion[:2])
    try:
        aplicables = metodos_aplicables(texto)
    except ErrorDeEntrada as exc:
        return Resultado(ecuacion=texto, metodo=metodo or "", error=str(exc))

    if metodo is not None:
        if metodo not in MODULOS:
            return Resultado(ecuacion=texto, metodo=metodo,
                             error=f"Método desconocido: {metodo}.")
        res = MODULOS[metodo].resolver(texto, condicion)
    elif aplicables:
        res = MODULOS[aplicables[0]].resolver(texto, condicion)
    else:
        return Resultado(
            ecuacion=texto, metodo="",
            error=("Todavía no tengo un método para esta ecuación. Por ahora resuelvo "
                   "ecuaciones separables, lineales, exactas, de Bernoulli y homogéneas de primer orden, y lineales de segundo orden con coeficientes constantes."),
        )

    # La interfaz puede ofrecer: «También puedes resolverla por…»
    res.otros_metodos = [m for m in aplicables if m != res.metodo]
    return res


if __name__ == "__main__":
    for ecuacion in ["y' = x*y", "y' + 2y = e^x", "y' = x + y", "y' = y^2 + x"]:
        r = resolver(ecuacion)
        print(f"{ecuacion:16} -> {r.metodo or '—':11} {r.solucion_general or r.error}"
              f"   otros: {r.otros_metodos}")
