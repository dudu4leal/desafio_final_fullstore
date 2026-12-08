"""Leitura dos CSV, escrita no cadastro e ida e volta do escala.json."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.dados import (
    COLUNAS_COLABORADOR,
    acrescentar_colaborador,
    carregar_cobertura,
    carregar_colaboradores,
    carregar_escala,
    carregar_ferias,
    carregar_lojas,
    escala_de_dict,
    salvar_escala,
)
from backend.erros import ErroAplicacao
from backend.tests.apoio import DADOS, colaborador, escala_entre

CABECALHO = ",".join(COLUNAS_COLABORADOR)


def _csv_solto(conteudo: str) -> Path:
    caminho = Path(tempfile.mkdtemp()) / "colaboradores.csv"
    caminho.write_text(CABECALHO + "\n" + conteudo, encoding="utf-8")
    return caminho


class DadosReais(unittest.TestCase):
    def test_cadastro_tem_12_linhas(self):
        colaboradores = carregar_colaboradores(DADOS / "colaboradores.csv")
        self.assertEqual(len(colaboradores), 12)
        self.assertEqual(sum(1 for c in colaboradores if c.eh_gerente), 1)

    def test_ids_e_cargas(self):
        por_id = {
            c.id: c for c in carregar_colaboradores(DADOS / "colaboradores.csv")
        }
        self.assertEqual(
            sorted(por_id),
            [
                "C0030", "C0031", "C0032", "C0033", "C0034", "C0035",
                "C0036", "C0037", "C0038", "C0039", "C0040", "C1203",
            ],
        )
        self.assertEqual(por_id["C0040"].dias_trabalho_semana, 4)
        self.assertEqual(por_id["C0031"].dias_trabalho_semana, 5)

    def test_acentos_lidos_em_utf8(self):
        por_id = {c.id: c for c in carregar_colaboradores(DADOS / "colaboradores.csv")}
        self.assertEqual(por_id["C0040"].nome, "Otávio")

    def test_ferias_lojas_e_cobertura(self):
        # C0035 (férias), C0036 (férias) e C0032 (atestado de 10 a 12/03).
        self.assertEqual(len(carregar_ferias(DADOS / "ferias.csv")), 3)
        self.assertIn("L004", carregar_lojas(DADOS / "lojas.csv"))
        tabela = carregar_cobertura(DADOS / "cobertura_minima.csv", "L004")
        self.assertEqual(tabela.por_dia_semana["seg"], 5)
        self.assertEqual(tabela.por_dia_semana["dom"], 7)


class ValidacaoDosArquivos(unittest.TestCase):
    def test_data_fora_do_padrao(self):
        caminho = _csv_solto("C0001,Ana,L004,vendedor,03/08/2023,,,5")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_colaboradores(caminho)
        self.assertEqual(erro.exception.codigo, "DATA_INVALIDA")

    def test_data_inexistente(self):
        caminho = _csv_solto("C0001,Ana,L004,vendedor,2023-02-30,,,5")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_colaboradores(caminho)
        self.assertEqual(erro.exception.codigo, "DATA_INVALIDA")

    def test_carga_vazia_vale_5(self):
        caminho = _csv_solto("C0001,Ana,L004,vendedor,2023-08-14,,,")
        (lido,) = carregar_colaboradores(caminho)
        self.assertEqual(lido.dias_trabalho_semana, 5)

    def test_carga_fora_da_faixa(self):
        caminho = _csv_solto("C0001,Ana,L004,vendedor,2023-08-14,,,7")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_colaboradores(caminho)
        self.assertEqual(erro.exception.codigo, "CARGA_INVALIDA")

    def test_loja_sem_cobertura(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_cobertura(DADOS / "cobertura_minima.csv", "L999")
        self.assertEqual(erro.exception.codigo, "LOJA_SEM_COBERTURA")


class AcrescimoNoCadastro(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.caminho = self.pasta / "colaboradores.csv"
        shutil.copy(DADOS / "colaboradores.csv", self.caminho)

    def test_acrescenta_uma_linha_sem_tocar_nas_outras(self):
        antes = carregar_colaboradores(self.caminho)
        novo = colaborador("C0041", nome="Nova Pessoa", carga=4)
        acrescentar_colaborador(self.caminho, novo)
        depois = carregar_colaboradores(self.caminho)
        self.assertEqual(len(depois), len(antes) + 1)
        self.assertEqual(depois[-1].id, "C0041")
        self.assertEqual(depois[-1].dias_trabalho_semana, 4)
        self.assertEqual(depois[:-1], antes)

    def test_nome_preserva_acento_e_virgula(self):
        acrescentar_colaborador(self.caminho, colaborador("C0042", nome="Ana, de Souza"))
        (lido,) = [c for c in carregar_colaboradores(self.caminho) if c.id == "C0042"]
        self.assertEqual(lido.nome, "Ana, de Souza")


class EscalaJson(unittest.TestCase):
    def setUp(self):
        self.caminho = Path(tempfile.mkdtemp()) / "saida" / "escala.json"
        self.escala = escala_entre(
            date(2027, 3, 1),
            date(2027, 3, 3),
            {"2027-03-01": ["C0001", "C0002"], "2027-03-03": ["C0002"]},
        )
        salvar_escala(self.caminho, self.escala)

    def test_arquivo_tem_os_campos_do_contrato(self):
        bruto = json.loads(self.caminho.read_text(encoding="utf-8"))
        self.assertEqual(set(bruto), {"loja", "inicio", "fim", "trabalham"})
        self.assertEqual(bruto["inicio"], "2027-03-01")
        self.assertEqual(bruto["trabalham"]["2027-03-01"], ["C0001", "C0002"])

    def test_dia_sem_ninguem_nao_aparece(self):
        bruto = json.loads(self.caminho.read_text(encoding="utf-8"))
        self.assertNotIn("2027-03-02", bruto["trabalham"])

    def test_ida_e_volta(self):
        lida = carregar_escala(self.caminho)
        self.assertEqual(lida.loja, "L004")
        self.assertEqual(lida.periodo.inicio, date(2027, 3, 1))
        self.assertEqual(lida.periodo.fim, date(2027, 3, 3))
        self.assertEqual(lida.escalados(date(2027, 3, 1)), ("C0001", "C0002"))
        self.assertEqual(lida.escalados(date(2027, 3, 2)), ())

    def test_arquivo_ausente(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala(self.caminho.parent / "nao_existe.json")
        self.assertEqual(erro.exception.codigo, "ESCALA_NAO_ENCONTRADA")
        self.assertEqual(erro.exception.status, 404)

    def test_json_invalido(self):
        self.caminho.write_text("{isso", encoding="utf-8")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala(self.caminho)
        self.assertEqual(erro.exception.codigo, "ESCALA_INVALIDA")
        self.assertEqual(erro.exception.status, 400)


class ToleranciaDoContrato(unittest.TestCase):
    def test_data_fora_do_periodo_fica_fora_dos_dias(self):
        escala = escala_de_dict(
            {
                "loja": "L004",
                "inicio": "2027-03-01",
                "fim": "2027-03-02",
                "trabalham": {"2027-05-01": ["C0001"]},
            },
            "teste",
        )
        self.assertNotIn(date(2027, 5, 1), escala.periodo.dias())

    def test_valor_sem_lista_vira_dia_sem_ninguem(self):
        escala = escala_de_dict(
            {
                "loja": "L004",
                "inicio": "2027-03-01",
                "fim": "2027-03-02",
                "trabalham": {"2027-03-01": "C0001"},
            },
            "teste",
        )
        self.assertEqual(escala.escalados(date(2027, 3, 1)), ())

    def test_chave_de_data_invalida_e_ignorada(self):
        escala = escala_de_dict(
            {
                "loja": "L004",
                "inicio": "2027-03-01",
                "fim": "2027-03-02",
                "trabalham": {"ontem": ["C0001"]},
            },
            "teste",
        )
        self.assertEqual(dict(escala.trabalham), {})

    def test_sem_loja(self):
        with self.assertRaises(ErroAplicacao) as erro:
            escala_de_dict({"inicio": "2027-03-01", "fim": "2027-03-02"}, "teste")
        self.assertEqual(erro.exception.codigo, "ESCALA_INVALIDA")


if __name__ == "__main__":
    unittest.main()
