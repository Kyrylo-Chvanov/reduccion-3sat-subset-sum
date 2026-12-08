"""Tests for reducir() in reduccion_compacta.py."""

import pytest
from pydantic import ValidationError

from reduccion import Formula3SAT, InstanciaSubsetSum, reducir


def has_subset_sum(numeros: list[int], objetivo: int) -> bool:
    """Exact SUBSET-SUM solver for small test instances."""
    reachable = {0}
    for num in numeros:
        reachable |= {s + num for s in reachable if s + num <= objetivo}
        if objetivo in reachable:
            return True
    return False


class TestFormula3SATValidator:
    def test_formula_valida_basica(self):
        f = Formula3SAT(num_variables=3, clausulas=[(1, -2, 3), (-1, 2, -3)])
        assert f.num_variables == 3
        assert len(f.clausulas) == 2

    def test_permite_variables_sin_usar(self):
        f = Formula3SAT(num_variables=5, clausulas=[(1, 2, 3)])
        assert f.num_variables == 5

    @pytest.mark.parametrize("num_variables", [0, -1, -10])
    def test_num_variables_no_positivo(self, num_variables):
        with pytest.raises(ValidationError):
            Formula3SAT(num_variables=num_variables, clausulas=[(1, 2, 3)])

    def test_no_permite_mismas_variables_en_distinto_orden(self):
        with pytest.raises(ValidationError):
            Formula3SAT(num_variables=3, clausulas=[(1, 2, 3), (3, 2, 1)])

    def test_no_permite_variable_y_su_negacion_en_misma_clausula(self):
        with pytest.raises(ValidationError):
            Formula3SAT(num_variables=2, clausulas=[(1, -1, 2)])

    @pytest.mark.parametrize("clausula", [(1, 2), (1, 2, 3, 4), ()])
    def test_clausula_con_longitud_distinta_de_tres(self, clausula):
        with pytest.raises(ValidationError):
            Formula3SAT(num_variables=4, clausulas=[clausula])

    def test_sin_clausulas(self):
        with pytest.raises(
            ValidationError, match="Tiene que existir al menos una cláusula"
        ):
            Formula3SAT(num_variables=3, clausulas=[])

    def test_clausulas_repetidas(self):
        with pytest.raises(ValidationError, match="Las cláusulas no se pueden repetir"):
            Formula3SAT(num_variables=3, clausulas=[(1, -2, 3), (1, -2, 3)])

    @pytest.mark.parametrize(
        "clausula",
        [
            (1, 1, 2),
            (-1, -1, 2),
            (2, 2, 2),
        ],
    )
    def test_literales_repetidos_en_clausula(self, clausula):
        with pytest.raises(
            ValidationError,
            match="En cada cláusula tienen que haber tres variables distintas",
        ):
            Formula3SAT(num_variables=3, clausulas=[clausula])

    @pytest.mark.parametrize(
        "clausula, var_invalida",
        [
            ((0, 1, 2), 0),
            ((1, 2, 4), 4),
            ((1, 2, -4), -4),
            ((-5, 1, 2), -5),
        ],
    )
    def test_variable_fuera_de_rango_o_cero(self, clausula, var_invalida):
        with pytest.raises(
            ValidationError, match=f"Variable no válida: {var_invalida}"
        ):
            Formula3SAT(num_variables=3, clausulas=[clausula])


class TestEstructuraYSalidaExacta:
    def test_tipo_y_dimensiones(self):
        formula = Formula3SAT(num_variables=4, clausulas=[(1, -2, 3), (-1, 2, -4)])
        resultado = reducir(formula)

        assert isinstance(resultado, InstanciaSubsetSum)
        assert len(resultado.numeros) == 2 * 4 + 2 * 2
        assert resultado.objetivo == 111133

    def test_una_clausula_todos_positivos(self):
        formula = Formula3SAT(num_variables=3, clausulas=[(1, 2, 3)])
        resultado = reducir(formula)

        assert resultado.numeros == [1001, 1000, 101, 100, 11, 10, 1, 1]
        assert resultado.objetivo == 1113

    def test_una_clausula_todos_negativos(self):
        formula = Formula3SAT(num_variables=3, clausulas=[(-1, -2, -3)])
        resultado = reducir(formula)

        assert resultado.numeros == [1000, 1001, 100, 101, 10, 11, 1, 1]
        assert resultado.objetivo == 1113

    def test_multiples_clausulas_signos_mixtos(self):
        formula = Formula3SAT(
            num_variables=3,
            clausulas=[(1, -2, 3), (-1, 2, -3)],
        )
        resultado = reducir(formula)

        assert resultado.numeros == [10010, 10001, 1001, 1010, 110, 101, 10, 10, 1, 1]
        assert resultado.objetivo == 11133

    def test_variables_no_usadas(self):
        formula = Formula3SAT(num_variables=4, clausulas=[(1, 2, 3)])
        resultado = reducir(formula)

        assert resultado.numeros[6:8] == [10, 10]
        assert resultado.objetivo == 11113

    def test_numeros_de_holgura_en_orden_descendente(self):
        formula = Formula3SAT(
            num_variables=3,
            clausulas=[(1, 2, 3), (-1, 2, 3), (1, -2, 3)],
        )
        resultado = reducir(formula)
        assert resultado.numeros[-6:] == [100, 100, 10, 10, 1, 1]


class TestEquivalenciaReduccion:
    @pytest.mark.parametrize(
        "clausulas",
        [
            [(1, 2, 3)],
            [(1, -2, 3), (-1, 2, -3)],
            [
                (1, 2, 3),
                (1, 2, -3),
                (1, -2, 3),
                (-1, 2, 3),
                (1, -2, -3),
                (-1, 2, -3),
                (-1, -2, 3),
            ],
        ],
    )
    def test_formulas_satisfacibles_tienen_subconjunto(self, clausulas):
        formula = Formula3SAT(num_variables=3, clausulas=clausulas)
        instancia = reducir(formula)

        assert has_subset_sum(instancia.numeros, instancia.objetivo) is True

    def test_formula_insatisfacible_no_tiene_subconjunto(self):
        clausulas = [
            (s1 * 1, s2 * 2, s3 * 3)
            for s1 in (1, -1)
            for s2 in (1, -1)
            for s3 in (1, -1)
        ]
        formula = Formula3SAT(num_variables=3, clausulas=clausulas)
        instancia = reducir(formula)

        assert has_subset_sum(instancia.numeros, instancia.objetivo) is False


class TestCasosLimite:
    def test_instancia_grande_sin_desbordamiento(self):
        clausulas = [(i, (i % 10) + 1, ((i + 1) % 10) + 1) for i in range(1, 11)]
        formula = Formula3SAT(num_variables=10, clausulas=clausulas)
        resultado = reducir(formula)

        assert len(resultado.numeros) == 40
        assert resultado.objetivo == int("1" * 10 + "3" * 10)
        assert resultado.numeros[-2:] == [1, 1]
        assert resultado.numeros[-20:-18] == [10**9, 10**9]
