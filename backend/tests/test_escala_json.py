"""Leitura e escrita do escala.json no formato do CONTRATO.md (spec 1, FR-04)."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.dominio.erros import ErroAplicacao
from backend.infra.escala_json import carregar_escala, salvar_escala
from backend.tests.apoio import escala_entre


class ArquivoTemporario(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.caminho = self.pasta / "saida" / "escala.json"

    def escrever(self, texto: str) -> Path:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.caminho.write_text(texto, encoding="utf-8")
        return self.caminho


class IdaEVolta(ArquivoTemporario):
    def setUp(self):
        super().setUp()
        self.escala = escala_entre(
            date(2027, 3, 1),
            date(2027, 3, 3),
            {"2027-03-01": ["C0001", "C0002"], "2027-03-03": ["C0002"]},
        )
        salvar_escala(self.caminho, self.escala)

    def test_arquivo_salvo_tem_os_campos_do_contrato(self):
        bruto = json.loads(self.caminho.read_text(encoding="utf-8"))
        self.assertEqual(set(bruto), {"loja", "inicio", "fim", "trabalham"})
        self.assertEqual(bruto["loja"], "L004")
        self.assertEqual(bruto["inicio"], "2027-03-01")
        self.assertEqual(bruto["fim"], "2027-03-03")
        self.assertEqual(bruto["trabalham"]["2027-03-01"], ["C0001", "C0002"])

    def test_ler_de_volta_sem_perda(self):
        lida = carregar_escala(self.caminho)
        self.assertEqual(lida.loja, "L004")
        self.assertEqual(lida.inicio, date(2027, 3, 1))
        self.assertEqual(lida.fim, date(2027, 3, 3))
        self.assertEqual(lida.escalados(date(2027, 3, 1)), ("C0001", "C0002"))
        self.assertEqual(lida.escalados(date(2027, 3, 2)), ())

    def test_dia_sem_ninguem_nao_aparece_no_arquivo(self):
        bruto = json.loads(self.caminho.read_text(encoding="utf-8"))
        self.assertNotIn("2027-03-02", bruto["trabalham"])


class ArquivosInvalidos(ArquivoTemporario):
    def test_arquivo_ausente(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala(self.caminho)
        self.assertEqual(erro.exception.codigo, "ESCALA_NAO_ENCONTRADA")
        self.assertEqual(erro.exception.status, 404)

    def test_json_invalido(self):
        self.escrever("{isso não é json")
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala(self.caminho)
        self.assertEqual(erro.exception.codigo, "ESCALA_INVALIDA")
        self.assertEqual(erro.exception.status, 400)

    def test_sem_loja(self):
        self.escrever('{"inicio": "2027-03-01", "fim": "2027-03-28"}')
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala(self.caminho)
        self.assertEqual(erro.exception.codigo, "ESCALA_INVALIDA")

    def test_data_fora_do_padrao(self):
        self.escrever(
            '{"loja": "L004", "inicio": "01/03/2027", "fim": "2027-03-28", "trabalham": {}}'
        )
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala(self.caminho)
        self.assertEqual(erro.exception.codigo, "ESCALA_INVALIDA")

    def test_fim_antes_do_inicio(self):
        self.escrever(
            '{"loja": "L004", "inicio": "2027-03-28", "fim": "2027-03-01", "trabalham": {}}'
        )
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_escala(self.caminho)
        self.assertEqual(erro.exception.codigo, "ESCALA_INVALIDA")


class CasosDeBordaDoContrato(ArquivoTemporario):
    def test_data_fora_do_periodo_e_tratada_como_dia_sem_ninguem(self):
        self.escrever(
            '{"loja": "L004", "inicio": "2027-03-01", "fim": "2027-03-02",'
            ' "trabalham": {"2027-05-01": ["C0001"]}}'
        )
        escala = carregar_escala(self.caminho)
        self.assertNotIn(date(2027, 5, 1), escala.dias())

    def test_valor_sem_lista_e_tratado_como_dia_sem_ninguem(self):
        self.escrever(
            '{"loja": "L004", "inicio": "2027-03-01", "fim": "2027-03-02",'
            ' "trabalham": {"2027-03-01": "C0001"}}'
        )
        escala = carregar_escala(self.caminho)
        self.assertEqual(escala.escalados(date(2027, 3, 1)), ())

    def test_chave_de_data_invalida_e_ignorada(self):
        self.escrever(
            '{"loja": "L004", "inicio": "2027-03-01", "fim": "2027-03-02",'
            ' "trabalham": {"ontem": ["C0001"]}}'
        )
        escala = carregar_escala(self.caminho)
        self.assertEqual(escala.trabalham, {})


if __name__ == "__main__":
    unittest.main()
