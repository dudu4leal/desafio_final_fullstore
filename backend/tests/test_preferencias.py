"""Preferências do gerente: leitura e checagem (FR-002 da spec 3)."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.dados import carregar_preferencias
from backend.dominio.preferencias import (
    Preferencia,
    indice_do_dia,
    preferencias_atendidas,
)
from backend.erros import ErroAplicacao
from backend.tests.apoio import DADOS, escala_entre


def _csv(linhas: str) -> Path:
    caminho = Path(tempfile.mkdtemp()) / "preferencias.csv"
    caminho.write_text("colaborador_id,dia_semana\n" + linhas, encoding="utf-8")
    return caminho


class Leitura(unittest.TestCase):
    def test_le_o_csv_real(self):
        self.assertEqual(
            carregar_preferencias(DADOS / "preferencias.csv"),
            [
                Preferencia("C0033", 0),
                Preferencia("C0037", 1),
                Preferencia("C0031", 5),
            ],
        )

    def test_dia_desconhecido(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_preferencias(_csv("C0033,feriado"))
        self.assertEqual(erro.exception.codigo, "PREFERENCIA_INVALIDA")

    def test_sem_colaborador(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_preferencias(_csv(",seg"))
        self.assertEqual(erro.exception.codigo, "PREFERENCIA_INVALIDA")

    def test_csv_so_com_cabecalho(self):
        self.assertEqual(carregar_preferencias(_csv("")), [])

    def test_indice_do_dia(self):
        self.assertEqual(indice_do_dia("seg"), 0)
        self.assertEqual(indice_do_dia("dom"), 6)
        with self.assertRaises(ValueError):
            indice_do_dia("segunda")


class Checagem(unittest.TestCase):
    def test_preferencia_violada(self):
        escala = escala_entre(
            date(2027, 3, 1), date(2027, 3, 7), {"2027-03-01": ["C0033"]}
        )
        violacoes = preferencias_atendidas(escala, [Preferencia("C0033", 0)])
        self.assertEqual(len(violacoes), 1)
        self.assertIn("01/03", violacoes[0])

    def test_preferencia_atendida(self):
        escala = escala_entre(
            date(2027, 3, 2), date(2027, 3, 2), {"2027-03-02": ["C0033"]}
        )
        self.assertEqual(preferencias_atendidas(escala, [Preferencia("C0033", 0)]), [])

    def test_pessoa_fora_da_escala(self):
        escala = escala_entre(date(2027, 3, 1), date(2027, 3, 1), {})
        self.assertEqual(preferencias_atendidas(escala, [Preferencia("C0033", 0)]), [])


if __name__ == "__main__":
    unittest.main()
