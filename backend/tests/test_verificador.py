"""As cinco regras do briefing, uma por vez (spec 1, T3)."""

from __future__ import annotations

import unittest
from datetime import date

from backend.dominio.disponibilidade import Disponibilidade
from backend.dominio.modelo import Ferias
from backend.dominio.verificador import verificar
from backend.tests.apoio import cobertura, colaborador, de_tipo, escala_entre, tipos

PRIMEIRO = date(2027, 3, 1)  # segunda-feira


class Caso(unittest.TestCase):
    def verificar(self, quadro, trabalham, inicio, fim, minimos=None, ferias=()):
        return verificar(
            escala_entre(inicio, fim, trabalham),
            quadro,
            Disponibilidade(quadro, list(ferias)),
            minimos if minimos is not None else cobertura(),
        )


class EscalaPerfeita(Caso):
    def test_escala_sem_problemas_devolve_lista_vazia(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {
                "2027-03-02": ["C0001"],
                "2027-03-03": ["C0001"],
                "2027-03-04": ["C0001"],
                "2027-03-05": ["C0001"],
                "2027-03-06": ["C0001"],
            },
            PRIMEIRO,
            date(2027, 3, 7),
        )
        self.assertEqual(pontos, [])


class Regra1FolgasNaSemana(Caso):
    def test_acusa_semana_com_menos_dias_que_a_carga(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {
                "2027-03-02": ["C0001"],
                "2027-03-03": ["C0001"],
                "2027-03-04": ["C0001"],
                "2027-03-05": ["C0001"],
            },
            PRIMEIRO,
            date(2027, 3, 7),
        )
        (folga,) = de_tipo(pontos, "folgas_semana")
        self.assertEqual(folga.data, PRIMEIRO)
        self.assertEqual(folga.colaborador, "C0001")

    def test_semana_com_ferias_nao_e_verificada(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {
                "2027-03-01": ["C0001"],
                "2027-03-02": ["C0001"],
                "2027-03-04": ["C0001"],
                "2027-03-05": ["C0001"],
                "2027-03-06": ["C0001"],
                "2027-03-07": ["C0001"],
            },
            PRIMEIRO,
            date(2027, 3, 7),
            ferias=[Ferias("C0001", date(2027, 3, 3), date(2027, 3, 3))],
        )
        self.assertNotIn("folgas_semana", tipos(pontos))

    def test_usa_a_carga_de_cada_pessoa(self):
        otavio = colaborador("C0040", carga=4)
        quatro_dias = self.verificar(
            [otavio],
            {
                "2027-03-01": ["C0040"],
                "2027-03-02": ["C0040"],
                "2027-03-03": ["C0040"],
                "2027-03-04": ["C0040"],
            },
            PRIMEIRO,
            date(2027, 3, 7),
        )
        self.assertNotIn("folgas_semana", tipos(quatro_dias))

        cinco_dias = self.verificar(
            [otavio],
            {f"2027-03-0{dia}": ["C0040"] for dia in range(1, 6)},
            PRIMEIRO,
            date(2027, 3, 7),
        )
        self.assertIn("folgas_semana", tipos(cinco_dias))


class Regra2DiasSeguidos(Caso):
    def test_acusa_o_sexto_dia(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {f"2027-03-0{dia}": ["C0001"] for dia in range(1, 7)},
            PRIMEIRO,
            date(2027, 3, 7),
        )
        (seguidos,) = de_tipo(pontos, "dias_seguidos")
        self.assertEqual(seguidos.data, date(2027, 3, 6))

    def test_atravessa_a_virada_de_semana(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {
                "2027-03-03": ["C0001"],
                "2027-03-04": ["C0001"],
                "2027-03-05": ["C0001"],
                "2027-03-06": ["C0001"],
                "2027-03-07": ["C0001"],
                "2027-03-08": ["C0001"],
            },
            PRIMEIRO,
            date(2027, 3, 14),
        )
        (seguidos,) = de_tipo(pontos, "dias_seguidos")
        self.assertEqual(seguidos.data, date(2027, 3, 8))

    def test_sequencia_longa_gera_um_item_so(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {f"2027-03-{dia:02d}": ["C0001"] for dia in range(1, 11)},
            PRIMEIRO,
            date(2027, 3, 14),
        )
        self.assertEqual(len(de_tipo(pontos, "dias_seguidos")), 1)

    def test_ferias_zeram_a_sequencia(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {f"2027-03-0{dia}": ["C0001"] for dia in range(1, 7)},
            PRIMEIRO,
            date(2027, 3, 7),
            ferias=[Ferias("C0001", date(2027, 3, 3), date(2027, 3, 3))],
        )
        self.assertNotIn("dias_seguidos", tipos(pontos))


class Regra3DomingoNoMes(Caso):
    def test_acusa_quem_trabalhou_todos_os_domingos(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {"2027-03-07": ["C0001"], "2027-03-14": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 14),
        )
        (domingo,) = de_tipo(pontos, "domingo_no_mes")
        self.assertIsNone(domingo.data)
        self.assertEqual(domingo.colaborador, "C0001")

    def test_domingo_de_ferias_conta_como_folga(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {"2027-03-14": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 14),
            ferias=[Ferias("C0001", date(2027, 3, 7), date(2027, 3, 7))],
        )
        self.assertNotIn("domingo_no_mes", tipos(pontos))


class Regra4CoberturaMinima(Caso):
    def test_acusa_dia_abaixo_do_minimo(self):
        ana = colaborador("C0001")
        bia = colaborador("C0002")
        pontos = self.verificar(
            [ana, bia],
            {"2027-03-01": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 7),
            minimos=cobertura(seg=2),
        )
        (cobertura_baixa,) = de_tipo(pontos, "cobertura_minima")
        self.assertEqual(cobertura_baixa.data, PRIMEIRO)
        self.assertIsNone(cobertura_baixa.colaborador)

    def test_dia_exatamente_no_minimo_nao_e_acusado(self):
        ana = colaborador("C0001")
        bia = colaborador("C0002")
        pontos = self.verificar(
            [ana, bia],
            {"2027-03-01": ["C0001", "C0002"]},
            PRIMEIRO,
            date(2027, 3, 7),
            minimos=cobertura(seg=2),
        )
        self.assertNotIn("cobertura_minima", tipos(pontos))

    def test_gerente_nao_conta_para_a_cobertura(self):
        gerente = colaborador("C0030", cargo="gerente")
        ana = colaborador("C0001")
        pontos = self.verificar(
            [gerente, ana],
            {"2027-03-01": ["C0030"], "2027-03-02": ["C0030"]},
            PRIMEIRO,
            date(2027, 3, 7),
            minimos=cobertura(seg=1, ter=1),
        )
        self.assertEqual(len(de_tipo(pontos, "colaborador_desconhecido")), 2)
        self.assertEqual(len(de_tipo(pontos, "cobertura_minima")), 2)

    def test_escalado_de_ferias_nao_esconde_o_buraco(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {"2027-03-01": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 7),
            minimos=cobertura(seg=1),
            ferias=[Ferias("C0001", PRIMEIRO, PRIMEIRO)],
        )
        self.assertIn("indisponivel", tipos(pontos))
        self.assertIn("cobertura_minima", tipos(pontos))


class Regra5Indisponivel(Caso):
    def test_escalado_em_ferias(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {"2027-03-04": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 7),
            ferias=[Ferias("C0001", date(2027, 3, 3), date(2027, 3, 5))],
        )
        (indisponivel,) = de_tipo(pontos, "indisponivel")
        self.assertEqual(indisponivel.data, date(2027, 3, 4))

    def test_escalado_antes_da_admissao(self):
        ana = colaborador("C0001", admissao=date(2027, 3, 4))
        pontos = self.verificar(
            [ana],
            {"2027-03-03": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 7),
        )
        self.assertEqual(len(de_tipo(pontos, "indisponivel")), 1)

    def test_escalado_depois_do_desligamento(self):
        ana = colaborador("C0001", desligamento=date(2027, 3, 5))
        pontos = self.verificar(
            [ana],
            {"2027-03-06": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 7),
        )
        self.assertEqual(len(de_tipo(pontos, "indisponivel")), 1)

    def test_ultimo_dia_de_trabalho_e_valido(self):
        ana = colaborador("C0001", desligamento=date(2027, 3, 5))
        pontos = self.verificar(
            [ana],
            {"2027-03-05": ["C0001"]},
            PRIMEIRO,
            date(2027, 3, 7),
        )
        self.assertNotIn("indisponivel", tipos(pontos))


class ColaboradorDesconhecido(Caso):
    def test_id_fora_do_cadastro(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {"2027-03-01": ["C9999"]},
            PRIMEIRO,
            date(2027, 3, 7),
        )
        (desconhecido,) = de_tipo(pontos, "colaborador_desconhecido")
        self.assertEqual(desconhecido.colaborador, "C9999")
        self.assertEqual(desconhecido.data, PRIMEIRO)


class FormatoDosPontos(Caso):
    def test_cada_ponto_tem_tipo_data_e_colaborador(self):
        ana = colaborador("C0001")
        pontos = self.verificar(
            [ana],
            {"2027-03-01": ["C9999"]},
            PRIMEIRO,
            date(2027, 3, 7),
            minimos=cobertura(seg=3),
        )
        for ponto in pontos:
            como_dict = ponto.como_dict()
            self.assertIn("tipo", como_dict)
            self.assertIn("data", como_dict)
            self.assertIn("colaborador", como_dict)
            self.assertIsInstance(como_dict["mensagem"], str)
            if como_dict["data"] is not None:
                self.assertRegex(como_dict["data"], r"^\d{4}-\d{2}-\d{2}$")

    def test_ordem_e_estavel(self):
        ana = colaborador("C0001")
        trabalham = {"2027-03-01": ["C9999"], "2027-03-02": ["C9998"]}
        primeira = self.verificar([ana], trabalham, PRIMEIRO, date(2027, 3, 7))
        segunda = self.verificar([ana], trabalham, PRIMEIRO, date(2027, 3, 7))
        self.assertEqual(
            [p.como_dict() for p in primeira], [p.como_dict() for p in segunda]
        )


if __name__ == "__main__":
    unittest.main()
