"""Leitura dos CSV reais e validação dos dados (spec 1, T2 e E7)."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.dominio.disponibilidade import Disponibilidade
from backend.dominio.erros import ErroAplicacao
from backend.dominio.modelo import Ferias
from backend.infra.dados_csv import (
    COLUNAS_COLABORADOR,
    carregar_cobertura,
    carregar_colaboradores,
    carregar_ferias,
    carregar_lojas,
)
from backend.tests.apoio import DADOS, colaborador

CABECALHO = ",".join(COLUNAS_COLABORADOR)


def _csv_em_branco(conteudo: str) -> Path:
    pasta = tempfile.mkdtemp()
    caminho = Path(pasta) / "colaboradores.csv"
    caminho.write_text(CABECALHO + "\n" + conteudo, encoding="utf-8")
    return caminho


class LeituraDosDadosReais(unittest.TestCase):
    def test_arquivo_tem_12_linhas_e_o_quadro_tem_11(self):
        colaboradores = carregar_colaboradores(DADOS / "colaboradores.csv")
        self.assertEqual(len(colaboradores), 12)
        quadro = [c for c in colaboradores if not c.eh_gerente]
        self.assertEqual(len(quadro), 11)
        self.assertEqual([c.id for c in quadro if c.eh_gerente], [])

    def test_ids_do_quadro(self):
        quadro = [
            c.id
            for c in carregar_colaboradores(DADOS / "colaboradores.csv")
            if not c.eh_gerente
        ]
        self.assertEqual(
            sorted(quadro),
            [
                "C0031", "C0032", "C0033", "C0034", "C0035", "C0036",
                "C0037", "C0038", "C0039", "C0040", "C1203",
            ],
        )

    def test_otavio_tem_carga_4_e_os_demais_5(self):
        colaboradores = carregar_colaboradores(DADOS / "colaboradores.csv")
        por_id = {c.id: c for c in colaboradores}
        self.assertEqual(por_id["C0040"].dias_trabalho_semana, 4)
        self.assertEqual(por_id["C0031"].dias_trabalho_semana, 5)

    def test_ferias_e_cobertura_da_L004(self):
        ferias = carregar_ferias(DADOS / "ferias.csv")
        self.assertEqual(len(ferias), 2)
        cobertura = carregar_cobertura(DADOS / "cobertura_minima.csv", "L004")
        self.assertEqual(cobertura.por_dia_semana["seg"], 5)
        self.assertEqual(cobertura.por_dia_semana["dom"], 7)
        self.assertIn("L004", carregar_lojas(DADOS / "lojas.csv"))

    def test_todo_texto_com_acento_foi_lido_em_utf8(self):
        por_id = {c.id: c for c in carregar_colaboradores(DADOS / "colaboradores.csv")}
        self.assertEqual(por_id["C0040"].nome, "Otávio")


class ValidacaoDosDados(unittest.TestCase):
    def test_data_fora_do_padrao_e_rejeitada(self):
        caminho = _csv_em_branco("C0001,Ana,L004,vendedor,03/08/2023,,,5")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_colaboradores(caminho)
        self.assertEqual(erro.exception.codigo, "DATA_INVALIDA")

    def test_data_inexistente_e_rejeitada(self):
        caminho = _csv_em_branco("C0001,Ana,L004,vendedor,2023-02-30,,,5")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_colaboradores(caminho)
        self.assertEqual(erro.exception.codigo, "DATA_INVALIDA")

    def test_carga_vazia_vale_5(self):
        caminho = _csv_em_branco("C0001,Ana,L004,vendedor,2023-08-14,,,")
        (colaborador_lido,) = carregar_colaboradores(caminho)
        self.assertEqual(colaborador_lido.dias_trabalho_semana, 5)

    def test_carga_fora_da_faixa_e_rejeitada(self):
        caminho = _csv_em_branco("C0001,Ana,L004,vendedor,2023-08-14,,,7")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_colaboradores(caminho)
        self.assertEqual(erro.exception.codigo, "CARGA_INVALIDA")

    def test_loja_sem_cobertura(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_cobertura(DADOS / "cobertura_minima.csv", "L999")
        self.assertEqual(erro.exception.codigo, "LOJA_SEM_COBERTURA")


class ReconhecimentoDoGerente(unittest.TestCase):
    def test_cargo_gerente_sem_diferenca_de_caixa_nem_espacos(self):
        for cargo in ("gerente", "Gerente", "GERENTE", " Gerente "):
            with self.subTest(cargo=cargo):
                self.assertTrue(colaborador(cargo=cargo).eh_gerente)

    def test_vendedora_continua_no_quadro(self):
        self.assertFalse(colaborador(cargo="Vendedora").eh_gerente)


class DisponibilidadeTest(unittest.TestCase):
    def setUp(self):
        self.ana = colaborador("C0001", admissao=date(2027, 3, 10))
        self.bia = colaborador("C0002", desligamento=date(2027, 3, 19))
        self.caio = colaborador("C0003")
        self.disponibilidade = Disponibilidade(
            [self.ana, self.bia, self.caio],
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

    def test_id_fora_do_quadro_nao_esta_disponivel(self):
        self.assertFalse(self.disponibilidade.conhece("C0030"))
        self.assertFalse(self.disponibilidade.disponivel("C0030", date(2027, 3, 1)))


if __name__ == "__main__":
    unittest.main()
