"""Reducción polinómica de 3-SAT a SUBSET-SUM.

Problemas
---------
* 3-SAT: dada una fórmula en forma normal conjuntiva donde cada cláusula
  tiene exactamente 3 literales, ¿existe una asignación de verdad que la
  haga verdadera?
* SUBSET-SUM: dado un conjunto de números naturales S y un objetivo t,
  ¿existe un subconjunto de S cuya suma sea exactamente t?

Idea de la reducción (la clásica de Sipser)
-------------------------------------------
Sea una fórmula con n variables (x1..xn) y m cláusulas (C1..Cm).
Construimos números en base 10 con n + m dígitos. Cada dígito es una
"columna" de una tabla:

    columnas de variables  | columnas de cláusulas
         x1 ... xn         |      C1 ... Cm

1. Para cada variable xi creamos dos números:
   - y_i (representa "xi = verdadero"): un 1 en la columna xi y un 1 en la
     columna de cada cláusula donde aparece el literal xi.
   - z_i (representa "xi = falso"): un 1 en la columna xi y un 1 en la
     columna de cada cláusula donde aparece el literal ¬xi.

2. Para cada cláusula Cj creamos dos números de "relleno" g_j y h_j, que
   solo tienen un 1 en la columna Cj.

3. El objetivo t tiene un 1 en cada columna de variable y un 3 en cada
   columna de cláusula:  t = 1...1 3...3

¿Por qué funciona?
* Columna xi = 1  ->  hay que elegir exactamente uno de y_i o z_i, es
  decir, darle exactamente un valor de verdad a xi.
* Columna Cj = 3  ->  los literales verdaderos de Cj aportan entre 0 y 3.
  Los dos rellenos solo pueden aportar como mucho 2, así que para llegar
  a 3 hace falta al menos un literal verdadero: la cláusula se satisface.
* En ninguna columna la suma pasa de 5 (3 literales + 2 rellenos), que es
  menor que 10, así que en base 10 nunca hay acarreos y cada columna se
  puede analizar por separado.

Uso
---
    python reduccion_3sat_subset_sum.py entrada.json -o salida.json

Coste
-----
Se generan 2n + 2m números de n + m dígitos cada uno, así que el tamaño de
la salida es O((n + m)^2): la reducción es polinómica.
"""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import redirect_stdout
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path

# Un literal se representa con un entero distinto de cero (estilo DIMACS):
#   3  -> x3        -3 -> ¬x3
Literal = int
Clausula = tuple[Literal, Literal, Literal]
Asignacion = dict[int, bool]

# Valor que debe alcanzar cada columna de cláusula en el objetivo.
OBJETIVO_COLUMNA_CLAUSULA = 3


# ---------------------------------------------------------------------------
# Estructuras de datos
# ---------------------------------------------------------------------------

@dataclass
class Formula3SAT:
    """Fórmula 3-CNF con variables numeradas de 1 a ``num_variables``."""

    num_variables: int
    clausulas: list[Clausula]

    def __post_init__(self) -> None:
        """Comprueba que la fórmula esté bien formada."""
        for clausula in self.clausulas:
            if len(clausula) != 3:
                raise ValueError(
                    f"La cláusula {clausula} no tiene 3 literales")
            for literal in clausula:
                if literal == 0 or abs(literal) > self.num_variables:
                    raise ValueError(f"Literal fuera de rango: {literal}")

    def __str__(self) -> str:
        """Devuelve la fórmula en formato legible, p. ej. (x1 ∨ ¬x2 ∨ x3)."""
        def literal_a_texto(literal: Literal) -> str:
            signo = "" if literal > 0 else "¬"
            return f"{signo}x{abs(literal)}"

        return " ∧ ".join(
            "(" + " ∨ ".join(literal_a_texto(lit) for lit in clausula) + ")"
            for clausula in self.clausulas
        )


@dataclass
class InstanciaSubsetSum:
    """Instancia de SUBSET-SUM.

    Los números se guardan con una etiqueta (``y1``, ``z1``, ``g1``...) para
    poder ver de qué parte de la reducción sale cada uno.
    """

    numeros: dict[str, int]
    objetivo: int


# ---------------------------------------------------------------------------
# La reducción
# ---------------------------------------------------------------------------

def digitos_a_numero(digitos: list[int]) -> int:
    """Convierte una lista de dígitos decimales en un entero.

    Ejemplo: [1, 0, 3] -> 103
    """
    numero = 0
    for digito in digitos:
        numero = numero * 10 + digito
    return numero


def reducir_3sat_a_subset_sum(formula: Formula3SAT) -> InstanciaSubsetSum:
    """Transforma una fórmula 3-SAT en una instancia equivalente de SUBSET-SUM.

    La fórmula es satisfacible si y solo si la instancia devuelta tiene un
    subconjunto que suma exactamente el objetivo.
    """
    n = formula.num_variables
    m = len(formula.clausulas)
    total_digitos = n + m

    # Posición (índice) de cada columna dentro de la lista de dígitos.
    # Las variables van de 1 a n y las cláusulas de 1 a m.
    def columna_variable(i: int) -> int:
        return i - 1

    def columna_clausula(j: int) -> int:
        return n + (j - 1)

    numeros: dict[str, int] = {}

    # Paso 1: dos números por variable (y_i = verdadero, z_i = falso).
    for i in range(1, n + 1):
        digitos_y = [0] * total_digitos
        digitos_z = [0] * total_digitos

        # Ambos tienen un 1 en la columna de su variable: así el objetivo
        # (un 1 en esa columna) obliga a escoger exactamente uno de los dos.
        digitos_y[columna_variable(i)] = 1
        digitos_z[columna_variable(i)] = 1

        # Marcamos las cláusulas que cada uno haría verdaderas.
        for j, clausula in enumerate(formula.clausulas, start=1):
            for literal in clausula:
                if literal == i:       # aparece xi  -> lo satisface y_i
                    digitos_y[columna_clausula(j)] += 1
                elif literal == -i:    # aparece ¬xi -> lo satisface z_i
                    digitos_z[columna_clausula(j)] += 1

        numeros[f"y{i}"] = digitos_a_numero(digitos_y)
        numeros[f"z{i}"] = digitos_a_numero(digitos_z)

    # Paso 2: dos números de relleno por cláusula (g_j y h_j).
    # Sirven para completar la columna de la cláusula hasta 3 cuando
    # la cláusula tiene solo 1 o 2 literales verdaderos.
    for j in range(1, m + 1):
        digitos_relleno = [0] * total_digitos
        digitos_relleno[columna_clausula(j)] = 1
        numeros[f"g{j}"] = digitos_a_numero(digitos_relleno)
        numeros[f"h{j}"] = digitos_a_numero(digitos_relleno)

    # Paso 3: el objetivo, 1 en cada columna de variable y 3 en cada
    # columna de cláusula.
    digitos_objetivo = [1] * n + [OBJETIVO_COLUMNA_CLAUSULA] * m
    objetivo = digitos_a_numero(digitos_objetivo)

    return InstanciaSubsetSum(numeros=numeros, objetivo=objetivo)


# ---------------------------------------------------------------------------
# Las dos direcciones de la demostración, convertidas en código
# ---------------------------------------------------------------------------

def asignacion_a_subconjunto(formula: Formula3SAT,
                             asignacion: Asignacion) -> list[str]:
    """Dirección (=>): de una asignación válida obtiene el subconjunto.

    Recibe una asignación que satisface la fórmula y construye el
    subconjunto de números que suma exactamente el objetivo.
    """
    subconjunto: list[str] = []

    # Para cada variable, elegimos y_i si es verdadera o z_i si es falsa.
    for i in range(1, formula.num_variables + 1):
        subconjunto.append(f"y{i}" if asignacion[i] else f"z{i}")

    # Para cada cláusula, contamos cuántos literales son verdaderos (de 1 a 3)
    # y añadimos los rellenos que falten para llegar a 3.
    for j, clausula in enumerate(formula.clausulas, start=1):
        verdaderos = sum(
            1 for lit in clausula if asignacion[abs(lit)] == (lit > 0))
        faltan = OBJETIVO_COLUMNA_CLAUSULA - verdaderos
        subconjunto.extend([f"g{j}", f"h{j}"][:faltan])

    return subconjunto


def subconjunto_a_asignacion(formula: Formula3SAT,
                             subconjunto: list[str]) -> Asignacion:
    """Dirección (<=): de un subconjunto válido obtiene la asignación.

    Recibe un subconjunto que suma el objetivo y recupera una asignación
    que satisface la fórmula: xi es verdadera si y_i está elegido.
    """
    elegidos = set(subconjunto)
    variables = range(1, formula.num_variables + 1)
    return {i: f"y{i}" in elegidos for i in variables}


# ---------------------------------------------------------------------------
# Resolutores por fuerza bruta (solo para comprobar ejemplos pequeños)
# ---------------------------------------------------------------------------

def satisface(formula: Formula3SAT, asignacion: Asignacion) -> bool:
    """Indica si la asignación hace verdaderas todas las cláusulas."""
    return all(
        any(asignacion[abs(lit)] == (lit > 0) for lit in clausula)
        for clausula in formula.clausulas
    )


def resolver_3sat(formula: Formula3SAT) -> Asignacion | None:
    """Prueba las 2^n asignaciones y devuelve una que funcione, o None."""
    variables = range(1, formula.num_variables + 1)
    for valores in product([False, True], repeat=formula.num_variables):
        asignacion = dict(zip(variables, valores, strict=True))
        if satisface(formula, asignacion):
            return asignacion
    return None


def resolver_subset_sum(instancia: InstanciaSubsetSum) -> list[str] | None:
    """Prueba todos los subconjuntos y devuelve uno que sume el objetivo."""
    etiquetas = list(instancia.numeros)
    for tamano in range(len(etiquetas) + 1):
        for subconjunto in combinations(etiquetas, tamano):
            suma = sum(instancia.numeros[e] for e in subconjunto)
            if suma == instancia.objetivo:
                return list(subconjunto)
    return None


# ---------------------------------------------------------------------------
# Presentación
# ---------------------------------------------------------------------------

def mostrar_tabla(formula: Formula3SAT, instancia: InstanciaSubsetSum) -> None:
    """Imprime la tabla de la reducción.

    Una fila por número y una columna por dígito, igual que se dibuja en
    los apuntes.
    """
    n = formula.num_variables
    m = len(formula.clausulas)
    cabeceras = ([f"x{i}" for i in range(1, n + 1)]
                 + [f"C{j}" for j in range(1, m + 1)])
    ancho = max(len(c) for c in cabeceras) + 1

    def fila(etiqueta: str, numero: int) -> str:
        digitos = str(numero).zfill(n + m)
        celdas = "".join(d.rjust(ancho) for d in digitos)
        return f"{etiqueta:>4} |{celdas}"

    print("     |" + "".join(c.rjust(ancho) for c in cabeceras))
    print("-" * (6 + ancho * (n + m)))
    for etiqueta, numero in instancia.numeros.items():
        print(fila(etiqueta, numero))
    print("-" * (6 + ancho * (n + m)))
    print(fila("t", instancia.objetivo))


def demostrar(formula: Formula3SAT) -> None:
    """Aplica la reducción y comprueba que ambos problemas coinciden."""
    print(f"Fórmula: {formula}\n")
    instancia = reducir_3sat_a_subset_sum(formula)
    mostrar_tabla(formula, instancia)

    asignacion = resolver_3sat(formula)
    subconjunto = resolver_subset_sum(instancia)

    if asignacion is None:
        print("\n3-SAT: la fórmula NO es satisfacible.")
    else:
        texto = ", ".join(
            f"x{i}={'V' if v else 'F'}" for i, v in asignacion.items())
        print(f"\n3-SAT: satisfacible con {texto}")
        # Dirección (=>): de la asignación sacamos el subconjunto.
        construido = asignacion_a_subconjunto(formula, asignacion)
        suma = sum(instancia.numeros[e] for e in construido)
        print(f"  Subconjunto construido: {construido}")
        print(f"  Suma = {suma}  (objetivo = {instancia.objetivo})")

    if subconjunto is None:
        print("SUBSET-SUM: ningún subconjunto suma el objetivo.")
    else:
        print(f"SUBSET-SUM: el subconjunto {subconjunto} suma el objetivo.")
        # Dirección (<=): del subconjunto recuperamos la asignación.
        recuperada = subconjunto_a_asignacion(formula, subconjunto)
        print(f"  Asignación recuperada satisface la fórmula: "
              f"{satisface(formula, recuperada)}")

    # La reducción es correcta si las dos respuestas coinciden.
    assert (asignacion is None) == (subconjunto is None)
    print("\nAmbos problemas dan la misma respuesta. ✓")


# ---------------------------------------------------------------------------
# Entrada y salida en JSON
# ---------------------------------------------------------------------------

def formula_desde_json(datos: dict) -> Formula3SAT:
    """Construye una fórmula a partir del JSON de entrada.

    Formato esperado (``num_variables`` es opcional; si falta se toma la
    variable de mayor índice que aparezca)::

        {
          "num_variables": 3,
          "clausulas": [[1, 2, -3], [-1, 2, 3]]
        }
    """
    if "clausulas" not in datos:
        raise ValueError('El JSON de entrada necesita la clave "clausulas"')

    clausulas = []
    for clausula in datos["clausulas"]:
        if not all(isinstance(lit, int) for lit in clausula):
            raise ValueError(f"Los literales deben ser enteros: {clausula}")
        clausulas.append(tuple(clausula))

    variable_mayor = max((abs(lit) for c in clausulas for lit in c), default=0)
    num_variables = datos.get("num_variables", variable_mayor)
    return Formula3SAT(num_variables=num_variables, clausulas=clausulas)


def instancia_a_json(instancia: InstanciaSubsetSum) -> dict:
    """Convierte la instancia de SUBSET-SUM en un diccionario para el JSON.

    ``numeros`` y ``etiquetas`` van en el mismo orden: la etiqueta i-ésima
    indica de qué parte de la reducción sale el número i-ésimo.
    """
    return {
        "numeros": list(instancia.numeros.values()),
        "objetivo": instancia.objetivo,
        "etiquetas": list(instancia.numeros.keys()),
    }


def leer_argumentos() -> argparse.Namespace:
    """Define y lee los argumentos de la línea de comandos."""
    parser = argparse.ArgumentParser(
        description="Reduce una fórmula 3-SAT (JSON) a una instancia "
                    "de SUBSET-SUM (JSON).")
    parser.add_argument(
        "entrada", type=Path,
        help="fichero JSON con la fórmula 3-SAT")
    parser.add_argument(
        "-o", "--salida", type=Path,
        help="fichero JSON donde guardar SUBSET-SUM "
             "(si se omite, se escribe por pantalla)")
    parser.add_argument(
        "--mostrar", action="store_true",
        help="muestra la tabla de la reducción y comprueba por fuerza "
             "bruta que ambos problemas coinciden (solo fórmulas pequeñas)")
    return parser.parse_args()


def main() -> None:
    """Lee el JSON de 3-SAT, aplica la reducción y escribe el de SUBSET-SUM."""
    argumentos = leer_argumentos()

    # 1. Leer la fórmula 3-SAT (JSONDecodeError es un tipo de ValueError).
    try:
        datos = json.loads(argumentos.entrada.read_text(encoding="utf-8"))
        formula = formula_desde_json(datos)
    except (OSError, ValueError) as error:
        sys.exit(f"Error al leer {argumentos.entrada}: {error}")

    # 2. Aplicar la reducción.
    instancia = reducir_3sat_a_subset_sum(formula)

    # 3. Escribir la instancia de SUBSET-SUM.
    texto_json = json.dumps(instancia_a_json(instancia), indent=2)
    if argumentos.salida is None:
        print(texto_json)
    else:
        argumentos.salida.write_text(texto_json + "\n", encoding="utf-8")
        print(f"SUBSET-SUM guardado en {argumentos.salida}", file=sys.stderr)

    # Opcional: explicación paso a paso. Va por la salida de errores para
    # no mezclarse con el JSON cuando este se escribe por pantalla.
    if argumentos.mostrar:
        with redirect_stdout(sys.stderr):
            print()
            demostrar(formula)


if __name__ == "__main__":
    main()
