"""A regra de feriado: leitura do calendário e efeito nas cinco regras."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from backend.dados import carregar_feriados
from backend.dominio.modelo import Disponibilidade, Feriado, Feriados, Ferias
from backend.dominio.regras import verificar
from backend.erros import ErroAplicacao
from backend.tests.apoio import DADOS, cobertura, colaborador, de_tipo, escala_entre, tipos

SEXTA_SANTA = Feriado(date(2027, 3, 26), "Sexta-feira Santa")


def _csv(linhas: str) -> Path:
    caminho = Path(tempfile.mkdtemp()) / "feriados.csv"
    caminho.write_text("data,nome\n" + linhas, encoding="utf-8")
    return caminho


def _verificar(quadro, trabalham, inicio, fim, minimos=None, feriados=(), ferias=()):
    return verificar(
        escala_entre(inicio, fim, trabalham),
        quadro,
        Disponibilidade(quadro, list(ferias)),
        minimos if minimos is not None else cobertura(),
        Feriados(list(feriados)),
    )


class LeituraDoCalendario(unittest.TestCase):
    def test_le_o_csv_real(self):
        (feriado,) = carregar_feriados(DADOS / "feriados.csv")
        self.assertEqual(feriado.data, date(2027, 3, 26))
        self.assertEqual(feriado.nome, "Sexta-feira Santa")

    def test_data_fora_do_padrao(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_feriados(_csv("26/03/2027,Sexta-feira Santa"))
        self.assertEqual(erro.exception.codigo, "DATA_INVALIDA")

    def test_csv_so_com_cabecalho(self):
        self.assertEqual(carregar_feriados(_csv("")), [])

    def test_csv_ausente(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_feriados(Path(tempfile.mkdtemp()) / "nao_existe.csv")
        self.assertEqual(erro.exception.codigo, "ARQUIVO_AUSENTE")

    def test_nome_vazio(self):
        with self.assertRaises(ErroAplicacao) as erro:
            carregar_feriados(_csv("2027-03-26,"))
        self.assertEqual(erro.exception.codigo, "FERIADO_INVALIDO")
        self.assertIn("26/03", erro.exception.detalhe)

    def test_data_repetida_usa_o_ultimo_nome(self):
        calendario = Feriados(
            carregar_feriados(_csv("2027-03-26,Primeiro nome\n2027-03-26,Ultimo nome"))
        )
        self.assertEqual(calendario.nome(date(2027, 3, 26)), "Ultimo nome")


class EfeitoNasRegras(unittest.TestCase):
    def test_alguem_escalado_no_feriado(self):
        ana = colaborador("C0001")
        pontos = _verificar(
            [ana],
            {"2027-03-26": ["C0001"]},
            date(2027, 3, 22),
            date(2027, 3, 28),
            feriados=[SEXTA_SANTA],
        )
        (ponto,) = de_tipo(pontos, "feriado")
        self.assertEqual(ponto.data, date(2027, 3, 26))
        self.assertEqual(ponto.colaborador, "C0001")
        self.assertEqual(
            ponto.mensagem,
            "C0001 está escalado em 26/03 (Sexta-feira Santa), mas a loja não abre em feriado.",
        )

    def test_id_desconhecido_no_feriado(self):
        ana = colaborador("C0001")
        pontos = _verificar(
            [ana],
            {"2027-03-26": ["C9999"]},
            date(2027, 3, 22),
            date(2027, 3, 28),
            feriados=[SEXTA_SANTA],
        )
        self.assertIn("colaborador_desconhecido", tipos(pontos))
        (ponto,) = de_tipo(pontos, "feriado")
        self.assertEqual(ponto.colaborador, "C9999")
        self.assertIn("C9999", ponto.mensagem)

    def test_feriado_nao_cobra_cobertura(self):
        ana = colaborador("C0001")
        pontos = _verificar(
            [ana],
            {},
            date(2027, 3, 26),
            date(2027, 3, 26),
            minimos=cobertura(sex=7),
            feriados=[SEXTA_SANTA],
        )
        self.assertEqual(pontos, [])

    def test_feriado_quebra_sequencia(self):
        ana = colaborador("C0001")
        pontos = _verificar(
            [ana],
            {f"2027-03-{dia:02d}": ["C0001"] for dia in (22, 23, 24, 25, 27, 28)},
            date(2027, 3, 22),
            date(2027, 3, 28),
            feriados=[SEXTA_SANTA],
        )
        self.assertNotIn("dias_seguidos", tipos(pontos))

    def test_domingo_de_feriado_conta_como_folga(self):
        ana = colaborador("C0001")
        pascoa = Feriado(date(2027, 3, 28), "Domingo de Páscoa")
        pontos = _verificar(
            [ana],
            {f"2027-03-{dia:02d}": ["C0001"] for dia in range(22, 29)},
            date(2027, 3, 22),
            date(2027, 3, 28),
            feriados=[SEXTA_SANTA, pascoa],
        )
        self.assertNotIn("domingo_no_mes", tipos(pontos))

    def test_semana_com_feriados_isenta_a_regra1(self):
        ana = colaborador("C0001")
        trabalham = {f"2027-03-{dia:02d}": ["C0001"] for dia in (25, 26, 27)}
        periodo = (date(2027, 3, 22), date(2027, 3, 28))

        tres_feriados = [
            Feriado(date(2027, 3, 22), "A"),
            Feriado(date(2027, 3, 23), "B"),
            Feriado(date(2027, 3, 24), "C"),
        ]
        isenta = _verificar([ana], trabalham, *periodo, feriados=tres_feriados)
        self.assertNotIn("folgas_semana", tipos(isenta))

        dois_feriados = tres_feriados[:2]
        cobra = _verificar([ana], trabalham, *periodo, feriados=dois_feriados)
        (folga,) = de_tipo(cobra, "folgas_semana")
        self.assertEqual(folga.colaborador, "C0001")

    def test_semana_valida_com_um_feriado_nao_acusa_nada(self):
        ana = colaborador("C0001")
        pontos = _verificar(
            [ana],
            {f"2027-03-{dia:02d}": ["C0001"] for dia in (22, 23, 24, 25, 27)},
            date(2027, 3, 22),
            date(2027, 3, 28),
            feriados=[SEXTA_SANTA],
        )
        self.assertEqual(pontos, [])

    def test_escalado_no_feriado_nao_esconde_outros_pontos(self):
        ana = colaborador("C0001")
        pontos = _verificar(
            [ana],
            {"2027-03-26": ["C0001"]},
            date(2027, 3, 26),
            date(2027, 3, 26),
            feriados=[SEXTA_SANTA],
            ferias=[Ferias("C0001", date(2027, 3, 26), date(2027, 3, 26))],
        )
        self.assertEqual([ponto.tipo for ponto in pontos], ["feriado", "indisponivel"])

    def test_escalado_no_feriado_conta_como_dia_sem_trabalho(self):
        ana = colaborador("C0001")
        pontos = _verificar(
            [ana],
            {f"2027-03-{dia:02d}": ["C0001"] for dia in (22, 23, 24, 25, 26)},
            date(2027, 3, 22),
            date(2027, 3, 28),
            feriados=[SEXTA_SANTA],
        )
        self.assertIn("feriado", tipos(pontos))
        self.assertIn("folgas_semana", tipos(pontos))


if __name__ == "__main__":
    unittest.main()
