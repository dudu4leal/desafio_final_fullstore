"""Casos de uso de ponta a ponta, sobre uma cópia temporária de dados/."""

from __future__ import annotations

import unittest
from datetime import date

from backend.dominio.modelo import Escala, Periodo
from backend.erros import ErroAplicacao
from backend.servico import (
    Caminhos,
    cadastrar_colaborador,
    carregar_escala_da_loja,
    contexto,
    listar_colaboradores,
    salvar_escala_da_loja,
    verificar_escala,
)
from backend.tests.apoio import ULTIMO, escala_entre, repositorio_temporario


def _repositorio() -> Caminhos:
    return Caminhos(repositorio_temporario())


class Listar(unittest.TestCase):
    def test_quadro_tem_11_pessoas_sem_o_gerente(self):
        colaboradores = listar_colaboradores(_repositorio())
        self.assertEqual(len(colaboradores), 11)
        self.assertNotIn("C0030", [c.id for c in colaboradores])

    def test_ordenado_por_id(self):
        ids = [c.id for c in listar_colaboradores(_repositorio())]
        self.assertEqual(ids, sorted(ids))


class Cadastrar(unittest.TestCase):
    def setUp(self):
        self.caminhos = _repositorio()

    def test_cadastra_e_aparece_na_lista(self):
        criado = cadastrar_colaborador(
            self.caminhos,
            {
                "id": "C0041",
                "nome": "Nova Pessoa",
                "cargo": "vendedor",
                "data_admissao": "2027-03-01",
                "dias_trabalho_semana": 4,
            },
        )
        self.assertEqual(criado.loja_id, "L004")
        self.assertEqual(len(listar_colaboradores(self.caminhos)), 12)

    def test_id_repetido_e_recusado(self):
        with self.assertRaises(ErroAplicacao) as erro:
            cadastrar_colaborador(
                self.caminhos,
                {
                    "id": "C0031",
                    "nome": "Outra",
                    "cargo": "vendedor",
                    "data_admissao": "2027-03-01",
                },
            )
        self.assertEqual(erro.exception.codigo, "ID_REPETIDO")
        self.assertEqual(erro.exception.status, 422)

    def test_data_invalida_e_recusada(self):
        with self.assertRaises(ErroAplicacao) as erro:
            cadastrar_colaborador(
                self.caminhos,
                {
                    "id": "C0042",
                    "nome": "Outra",
                    "cargo": "vendedor",
                    "data_admissao": "01/03/2027",
                },
            )
        self.assertEqual(erro.exception.codigo, "DATA_INVALIDA")

    def test_campo_obrigatorio(self):
        with self.assertRaises(ErroAplicacao) as erro:
            cadastrar_colaborador(self.caminhos, {"id": "C0043"})
        self.assertEqual(erro.exception.codigo, "CAMPO_OBRIGATORIO")

    def test_carga_padrao_e_5(self):
        criado = cadastrar_colaborador(
            self.caminhos,
            {
                "id": "C0044",
                "nome": "Sem Carga",
                "cargo": "vendedor",
                "data_admissao": "2027-03-01",
            },
        )
        self.assertEqual(criado.dias_trabalho_semana, 5)

    def test_carga_booleana_e_recusada(self):
        # `int(True)` vale 1: sem guarda, um booleano viraria carga de 1 dia.
        with self.assertRaises(ErroAplicacao) as erro:
            cadastrar_colaborador(
                self.caminhos,
                {
                    "id": "C0045",
                    "nome": "Booleana",
                    "cargo": "vendedor",
                    "data_admissao": "2027-03-01",
                    "dias_trabalho_semana": True,
                },
            )
        self.assertEqual(erro.exception.codigo, "CARGA_INVALIDA")


class EscalaSalva(unittest.TestCase):
    def setUp(self):
        self.caminhos = _repositorio()

    def test_sem_escala_salva(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala_da_loja(self.caminhos)
        self.assertEqual(erro.exception.codigo, "ESCALA_NAO_ENCONTRADA")

    def test_salvar_e_carregar(self):
        escala = escala_entre(
            date(2027, 3, 1), ULTIMO, {"2027-03-01": ["C0031", "C0032"]}
        )
        salvar_escala_da_loja(self.caminhos, escala)
        lida = carregar_escala_da_loja(self.caminhos)
        self.assertEqual(lida.periodo, Periodo(inicio=date(2027, 3, 1), fim=ULTIMO))
        self.assertEqual(lida.escalados(date(2027, 3, 1)), ("C0031", "C0032"))

    def test_escala_vazia_acusa_falta_de_cobertura(self):
        pontos = verificar_escala(
            self.caminhos, escala_entre(date(2027, 3, 1), ULTIMO, {})
        )
        self.assertTrue(any(p.tipo == "cobertura_minima" for p in pontos))
        # 28 dias menos 26/03, que é feriado e não tem cobertura mínima cobrada.
        self.assertEqual(
            len([p for p in pontos if p.tipo == "cobertura_minima"]), 27
        )

    def test_loja_desconhecida(self):
        escala = Escala(
            loja="L999", periodo=Periodo(inicio=date(2027, 3, 1), fim=ULTIMO), trabalham={}
        )
        with self.assertRaises(ErroAplicacao) as erro:
            verificar_escala(self.caminhos, escala)
        self.assertEqual(erro.exception.codigo, "LOJA_DESCONHECIDA")


class Contexto(unittest.TestCase):
    def test_traz_loja_periodo_e_cobertura(self):
        dados = contexto(_repositorio())
        self.assertEqual(dados["loja"]["id"], "L004")
        self.assertEqual(dados["loja"]["nome"], "Aurora Shopping Centro")
        self.assertEqual(dados["periodo"], {"inicio": "2027-03-01", "fim": "2027-03-28"})
        self.assertEqual(dados["cobertura"]["sab"], 8)

    def test_traz_feriados(self):
        dados = contexto(_repositorio())
        self.assertEqual(
            dados["feriados"], [{"data": "2027-03-26", "nome": "Sexta-feira Santa"}]
        )


if __name__ == "__main__":
    unittest.main()
