# Calculadora de ecuaciones diferenciales

Motor en Python que resuelve EDOs paso a paso, con explicaciones en español.

Acepta la ecuación como `y' = ...`, `dy/dx = ...` o en la forma `M dx + N dy = 0`.

## Archivos

| Archivo | Qué hace |
| --- | --- |
| `comun.py` | Piezas compartidas: lectura de la ecuación, formato de pasos, LaTeX, condición inicial y comprobación |
| `separables.py` | Método de variables separables |
| `lineales.py` | Método del factor integrante (lineales de primer orden) |
| `exactas.py` | Ecuaciones exactas, con factor integrante μ(x) o μ(y) si hace falta |
| `bernoulli.py` | Ecuaciones de Bernoulli: cambio v = y^(1−n) y luego lineal |
| `homogeneas.py` | Ecuaciones homogéneas: cambio y = v·x y luego separable |
| `segundo_orden.py` | Lineales de segundo orden con coeficientes constantes: ecuación característica, coeficientes indeterminados, variación de parámetros y dos condiciones iniciales |
| `resolver.py` | Despachador: elige el método adecuado |
| `test_*.py` | Pruebas de cada método |
| `generar_vista.py` | Genera `vista_previa.html` |
| `vista_previa.html` | Vista previa de cómo se ven los pasos (ábrela con el navegador) |

## Cómo usarlo en Windows

1. Abre una terminal (PowerShell) en esta carpeta.
2. Instala SymPy (solo la primera vez):

   ```
   pip install -r requirements.txt
   ```

3. Ejecuta las pruebas:

   ```
   python test_separables.py
   python test_lineales.py
   python test_exactas.py
   python test_bernoulli_homogeneas.py
   python -m pytest test_segundo_orden.py
   ```

   (La última necesita `pip install pytest`.)

4. Prueba el despachador:

   ```
   python resolver.py
   ```

5. Regenera la vista previa después de cambiar algo:

   ```
   python generar_vista.py
   ```

## La app

La carpeta `app/` contiene la interfaz para el teléfono. Sus instrucciones están en `app/README.md`.

## Chat con IA

La carpeta `servidor-ia/` contiene el servidor intermedio para el chat **"Pregúntale a la IA"** (Gemini).
Sus instrucciones están en `servidor-ia/README.md`.

## Agregar un método nuevo

1. Crea `nombre_metodo.py` con `NOMBRE`, `aplica(f)` y `resolver(texto, condicion)`.
2. Impórtalo en `resolver.py` y agrégalo a la lista `METODOS` y a `NOMBRES_BONITOS`.
3. Escribe su archivo de pruebas.
4. Añade el archivo a la lista `MOTOR` en `app/scripts/preparar.mjs` y en `app/src/motor.worker.js`.
