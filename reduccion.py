"""Reducción 3-SAT -> SUBSET-SUM. Uso: python reduccion_compacta.py entrada.json [-o salida.json]"""

import argparse
import sys
from pathlib import Path

from pydantic import BaseModel, Field, model_validator


class Formula3SAT(BaseModel):
    num_variables: int = Field(gt=0)
    clausulas: list[tuple[int, int, int]]

    @model_validator(mode="after")
    def comprobar(self):
        if not self.clausulas:
            raise ValueError("Tiene que existir al menos una cláusula")
        if len(self.clausulas) != len({frozenset(c) for c in self.clausulas}):
            raise ValueError("Las cláusulas no se pueden repetir")
        for c in self.clausulas:
            if len({abs(x) for x in c}) != 3:
                raise ValueError(
                    "En cada cláusula tienen que haber tres variables distintas"
                )
            for var in c:
                abs_var = abs(var)
                if abs_var == 0 or abs_var > self.num_variables:
                    raise ValueError(f"Variable no válida: {var}")
        return self

    def __str__(self):
        return " ∧ ".join(
            "(" + " ∨ ".join(f"{'' if x > 0 else '¬'}x{abs(x)}" for x in c) + ")"
            for c in self.clausulas
        )


class InstanciaSubsetSum(BaseModel):
    numeros: list[int]
    objetivo: int


def list_to_int(l: list[int]):
    return int("".join(map(str, l)))


def reducir(f: Formula3SAT):
    n, m, nums = f.num_variables, len(f.clausulas), []
    for var_index in range(n):
        n_part = [0] * n
        n_part[var_index] = 1
        m_part_true = [0] * m
        m_part_false = [0] * m
        for i, c in enumerate(f.clausulas):
            for var in c:
                if abs(var) == var_index + 1:
                    if var < 0:
                        m_part_false[i] = 1
                    else:
                        m_part_true[i] = 1
        nums.append(list_to_int(n_part + m_part_true))
        nums.append(list_to_int(n_part + m_part_false))
    for c in range(m - 1, -1, -1):
        nums.append(10**c)
        nums.append(10**c)
    return InstanciaSubsetSum(
        numeros=nums,
        objetivo=int("1" * n + "3" * m),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Reduce una fórmula 3-SAT (JSON) a una instancia de SUBSET-SUM (JSON)."
    )
    p.add_argument("entrada", type=Path, help="fichero JSON con la fórmula 3-SAT")
    p.add_argument(
        "-o",
        "--salida",
        type=Path,
        help="fichero JSON de salida (por defecto, la pantalla)",
    )
    args = p.parse_args()
    try:
        formula = Formula3SAT.model_validate_json(
            args.entrada.read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as error:
        sys.exit(f"Error al leer {args.entrada}: {error}")
    instancia, texto = (i := reducir(formula)), i.model_dump_json(indent=2)
    print(texto) if args.salida is None else (
        args.salida.write_text(texto + "\n", encoding="utf-8"),
    )
