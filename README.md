# Reducción polinómica de 3-SAT a SUBSET-SUM

Implementación en Python de la reducción clásica (Sipser) de **3-SAT** a
**SUBSET-SUM**. Muestra que SUBSET-SUM es NP-completo. El código busca ser lo
más fácil de leer posible: cada paso de la reducción está comentado y las dos
direcciones de la demostración están escritas como funciones.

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

Solo necesita Python 3.10 o superior, sin dependencias externas.

```bash
python reduccion_3sat_subset_sum.py
```

Ejecuta dos ejemplos (una fórmula satisfacible y otra que no lo es), imprime la
tabla de la reducción y comprueba que los dos problemas dan la misma respuesta:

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

### Usarlo con tu propia fórmula

Los literales se escriben como enteros: `3` es `x3` y `-3` es `¬x3`.

```python
from reduccion_3sat_subset_sum import Formula3SAT, reducir_3sat_a_subset_sum

formula = Formula3SAT(
    num_variables=3,
    clausulas=[(1, 2, -3), (-1, 2, 3)],
)
instancia = reducir_3sat_a_subset_sum(formula)
print(instancia.numeros)   # {'y1': 10010, 'z1': 10001, ...}
print(instancia.objetivo)  # 11133
```

## Estructura del código

| Función                       | Qué hace                                                      |
|-------------------------------|---------------------------------------------------------------|
| `reducir_3sat_a_subset_sum`   | La reducción, en tres pasos: variables, rellenos y objetivo.  |
| `asignacion_a_subconjunto`    | Dirección (⇒): de una asignación válida al subconjunto.       |
| `subconjunto_a_asignacion`    | Dirección (⇐): de un subconjunto válido a la asignación.      |
| `resolver_3sat`, `resolver_subset_sum` | Fuerza bruta, solo para comprobar ejemplos pequeños. |
| `mostrar_tabla`               | Imprime la tabla de la reducción como en los apuntes.         |

El código sigue PEP 8 y PEP 257.

## Referencias

- M. Sipser, *Introduction to the Theory of Computation*, capítulo 7
  (demostración de que SUBSET-SUM es NP-completo).
