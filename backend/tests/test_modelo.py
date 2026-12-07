"""Periodo, colaborador, cobertura e disponibilidade."""

from __future__ import annotations

import unittest
from datetime import date

from backend.dominio.modelo import (
    Cobertura,
    Disponibilidade,
    Ferias,
    Periodo,
    data_iso,
)
from backend.tests.apoio import PRIMEIRO, ULTIMO, cobertura, colaborador


class DataIso(unittest.TestCase):
    def test_aceita_aaaa_mm_dd(self):
        self.assertEqual(data_iso("2027-03-01"), date(2027, 3, 1))

    def test_recusa_outros_formatos(self):
        for texto in ("01/03/2027", "2027-3-1", "20270301", "", "ontem"):
            with self.subTest(texto=texto):
                with self.assertRaises(ValueError):
                    data_iso(texto)

    def test_recusa_data_inexistente(self):
        with self.assertRaises(ValueError):
            data_iso("2027-02-30")


class PeriodoTest(unittest.TestCase):
    def setUp(self):
        self.periodo = Periodo(inicio=PRIMEIRO, fim=ULTIMO)

    def test_tem_28_dias(self):
        dias = self.periodo.dias()
        self.assertEqual(len(dias), 28)
        self.assertEqual(dias[0], PRIMEIRO)
        self.assertEqual(dias[-1], ULTIMO)

    def test_periodo_vazio_nao_tem_dias(self):
        self.assertEqual(Periodo(inicio=ULTIMO, fim=PRIMEIRO).dias(), [])

    def test_tem_quatro_semanas_de_segunda_a_domingo(self):
        semanas = self.periodo.semanas()
        self.assertEqual(len(semanas), 4)
        for semana in semanas:
            self.assertEqual(len(semana), 7)
            self.assertEqual(semana[0].weekday(), 0)
            self.assertEqual(semana[-1].weekday(), 6)

    def test_semana_parcial_nao_esta_contida(self):
        periodo = Periodo(inicio=date(2027, 3, 3), fim=date(2027, 3, 9))
        (primeira, _segunda) = periodo.semanas()
        self.assertEqual(primeira[0], PRIMEIRO)
        for semana in periodo.semanas():
            with self.subTest(semana=semana[0]):
                self.assertFalse(periodo.contem_semana_inteira(semana))

    def test_semana_inteira_esta_contida(self):
        periodo = Periodo(inicio=PRIMEIRO, fim=date(2027, 3, 14))
        self.assertEqual(len(periodo.semanas()), 2)
        for semana in periodo.semanas():
            self.assertTrue(periodo.contem_semana_inteira(semana))

    def test_tem_quatro_domingos(self):
        self.assertEqual(
            [d.isoformat() for d in self.periodo.domingos()],
            ["2027-03-07", "2027-03-14", "2027-03-21", "2027-03-28"],
        )


class CoberturaTest(unittest.TestCase):
    def test_minimo_por_dia_da_semana(self):
        tabela = cobertura(seg=5, dom=7)
        self.assertEqual(tabela.minimo(PRIMEIRO), 5)  # segunda
        self.assertEqual(tabela.minimo(date(2027, 3, 7)), 7)  # domingo

    def test_cobertura_real_da_loja(self):
        from backend.dados import carregar_cobertura
        from backend.tests.apoio import DADOS

        tabela = carregar_cobertura(DADOS / "cobertura_minima.csv", "L004")
        self.assertEqual(tabela.minimo(date(2027, 3, 4)), 6)  # quinta
        self.assertEqual(tabela.minimo(date(2027, 3, 6)), 8)  # sábado


class GerenteTest(unittest.TestCase):
    def test_cargo_gerente_sem_caixa_nem_espacos(self):
        for cargo in ("gerente", "Gerente", "GERENTE", " Gerente "):
            with self.subTest(cargo=cargo):
                self.assertTrue(colaborador(cargo=cargo).eh_gerente)

    def test_vendedora_continua_no_quadro(self):
        self.assertFalse(colaborador(cargo="Vendedora").eh_gerente)


class DisponibilidadeTest(unittest.TestCase):
    def setUp(self):
        ana = colaborador("C0001", admissao=date(2027, 3, 10))
        bia = colaborador("C0002", desligamento=date(2027, 3, 19))
        caio = colaborador("C0003")
        gerente = colaborador("C0030", cargo="gerente")
        self.disponibilidade = Disponibilidade(
            [ana, bia, caio, gerente],
            [Ferias("C0003", date(2027, 3, 8), date(2027, 3, 14))],
        )

    def test_antes_da_admissao_nao_esta_disponivel(self):
        self.assertFalse(self.disponibilidade.disponivel("C0001", date(2027, 3, 9)))
        self.assertTrue(self.disponibilidade.disponivel("C0001", date(2027, 3, 10)))

    def test_desligamento_inclui_o_ultimo_dia(self):
        self.assertTrue(self.disponibilidade.disponivel("C0002", date(2027, 3, 19)))
        self.assertFalse(self.disponibilidade.disponivel("C0002", date(2027, 3, 20)))

    def test_ferias_incluem_primeiro_e_ultimo_dia(self):
        self.assertTrue(self.disponibilidade.disponivel("C0003", date(2027, 3, 7)))
        self.assertFalse(self.disponibilidade.disponivel("C0003", date(2027, 3, 8)))
        self.assertFalse(self.disponibilidade.disponivel("C0003", date(2027, 3, 14)))
        self.assertTrue(self.disponibilidade.disponivel("C0003", date(2027, 3, 15)))

    def test_gerente_e_id_fora_do_quadro_nao_sao_conhecidos(self):
        self.assertFalse(self.disponibilidade.conhece("C0030"))
        self.assertFalse(self.disponibilidade.conhece("C9999"))
        self.assertFalse(self.disponibilidade.disponivel("C0030", PRIMEIRO))


if __name__ == "__main__":
    unittest.main()
