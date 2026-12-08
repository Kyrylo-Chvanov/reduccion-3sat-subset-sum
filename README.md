# Reducción polinómica de 3-SAT a SUBSET-SUM

Implementación en Python de la reducción clásica (Sipser) de **3-SAT** a
**SUBSET-SUM**. Muestra que SUBSET-SUM es NP-completo. 

## Los problemas

- **3-SAT**: dada una fórmula en forma normal conjuntiva con exactamente 3
  literales por cláusula, ¿existe una asignación de verdad que la satisfaga?
- **SUBSET-SUM**: dado un conjunto de números naturales `S` y un objetivo `t`,
  ¿existe un subconjunto de `S` que sume exactamente `t`?

## La reducción

Dada una fórmula con `n` variables y `m` cláusulas, se construyen números en
base 10 de `n + m` dígitos. Cada dígito es una columna: primero una por
variable (`x1 … xn`) y después una por cláusula (`C1 … Cm`).

| Número      | Columna de `xi` | Columnas de cláusula                          |
|-------------|-----------------|-----------------------------------------------|
| `y_i`       | 1               | 1 en cada cláusula que contiene `xi`          |
| `z_i`       | 1               | 1 en cada cláusula que contiene `¬xi`         |
| `g_j`, `h_j`| 0               | 1 solo en la columna de `Cj` (relleno)        |
| objetivo `t`| 1               | 3                                             |

- El **1** de cada columna de variable obliga a elegir exactamente uno de
  `y_i` (xi verdadera) o `z_i` (xi falsa).
- El **3** de cada columna de cláusula solo se alcanza si al menos un literal
  de la cláusula es verdadero, porque los rellenos aportan como mucho 2.
- Ninguna columna suma más de 5 (3 literales + 2 rellenos), así que en base 10
  **no hay acarreos** y cada columna se analiza por separado.

Se generan `2n + 2m` números de `n + m` dígitos, por lo que el tamaño de la
salida es `O((n + m)²)`: la reducción es **polinómica**.

## Uso

Necesita Python 3.10 o superior. Las dependencias (solo
[pydantic](https://docs.pydantic.dev/), que valida el JSON) están en
`requirements.txt`:

```bash
pip install -r requirements.txt
```

El programa recibe un **JSON con la fórmula 3-SAT** y genera un **JSON con la
instancia de SUBSET-SUM**:

```bash
python reduccion_3sat_subset_sum.py ejemplos/satisfacible.json -o salida.json
```

Si se omite `-o`, el JSON resultante se escribe por pantalla.

### JSON de entrada (3-SAT)

Cada cláusula es una lista de 3 literales. Un literal es un entero: `3` es
`x3` y `-3` es `¬x3`. `num_variables` es opcional; si falta, se usa la
variable de mayor índice que aparezca.

La entrada se valida con pydantic: si una cláusula no tiene 3 literales, un
literal no es un entero, vale 0 o se sale de rango, o hay claves
desconocidas, el programa lo indica y termina sin generar nada.

```json
{
  "num_variables": 3,
  "clausulas": [
    [1, 2, -3],
    [-1, 2, 3],
    [-1, -2, 3]
  ]
}
```

Esto representa `(x1 ∨ x2 ∨ ¬x3) ∧ (¬x1 ∨ x2 ∨ x3) ∧ (¬x1 ∨ ¬x2 ∨ x3)`.

### JSON de salida (SUBSET-SUM)

`numeros` es el conjunto `S` y `objetivo` es `t`. `etiquetas` va en el mismo
orden que `numeros` e indica de qué parte de la reducción sale cada número
(`y`/`z` para variables, `g`/`h` para rellenos de cláusula).

```json
{
  "numeros": [100100, 100011, 10110, 10001, 1011, 1100, 100, 100, 10, 10, 1, 1],
  "objetivo": 111333,
  "etiquetas": ["y1", "z1", "y2", "z2", "y3", "z3", "g1", "h1", "g2", "h2", "g3", "h3"]
}
```

### Ver la reducción paso a paso

Con `--mostrar` se imprime además la tabla de la reducción y se comprueba por
fuerza bruta que 3-SAT y SUBSET-SUM dan la misma respuesta (solo para
fórmulas pequeñas):

```bash
python reduccion_3sat_subset_sum.py ejemplos/satisfacible.json --mostrar
```

```text
Fórmula: (x1 ∨ x2 ∨ ¬x3) ∧ (¬x1 ∨ x2 ∨ x3) ∧ (¬x1 ∨ ¬x2 ∨ x3)

     | x1 x2 x3 C1 C2 C3
------------------------
  y1 |  1  0  0  1  0  0
  z1 |  1  0  0  0  1  1
  y2 |  0  1  0  1  1  0
  z2 |  0  1  0  0  0  1
  y3 |  0  0  1  0  1  1
  z3 |  0  0  1  1  0  0
  g1 |  0  0  0  1  0  0
  h1 |  0  0  0  1  0  0
  g2 |  0  0  0  0  1  0
  h2 |  0  0  0  0  1  0
  g3 |  0  0  0  0  0  1
  h3 |  0  0  0  0  0  1
------------------------
   t |  1  1  1  3  3  3
```

En la carpeta [`ejemplos/`](ejemplos) hay una fórmula satisfacible y otra
insatisfacible, cada una con su JSON de SUBSET-SUM ya generado.

## Estructura del código

| Función                       | Qué hace                                                      |
|-------------------------------|---------------------------------------------------------------|
| `reducir_3sat_a_subset_sum`   | La reducción, en tres pasos: variables, rellenos y objetivo.  |
| `asignacion_a_subconjunto`    | Dirección (⇒): de una asignación válida al subconjunto.       |
| `subconjunto_a_asignacion`    | Dirección (⇐): de un subconjunto válido a la asignación.      |
| `resolver_3sat`, `resolver_subset_sum` | Fuerza bruta, solo para comprobar ejemplos pequeños. |
| `mostrar_tabla`               | Imprime la tabla de la reducción como en los apuntes.         |
| `Formula3SAT`, `InstanciaSubsetSum` | Modelos de pydantic: validan el JSON de entrada y generan el de salida. |

El código sigue PEP 8 y PEP 257.

## Referencias

- M. Sipser, *Introduction to the Theory of Computation*, capítulo 7
  (demostración de que SUBSET-SUM es NP-completo).
