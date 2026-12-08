"""O gerador determinístico: capacidade, domingo de folga e busca."""

from __future__ import annotations

import unittest
from collections import Counter
from datetime import date

from backend.dominio.gerador import (
    ORCAMENTO_PADRAO,
    Falha,
    _Contagem,
    _atribuir,
    _cota_proporcional,
    _preparar_semana,
    atribuir_domingos_de_folga,
    capacidade_folga,
    gerar_escala,
)
from backend.dominio.modelo import (
    Disponibilidade,
    Escala,
    Feriado,
    Feriados,
    Ferias,
    Periodo,
)
from backend.dominio.preferencias import Preferencia, preferencias_atendidas
from backend.dominio.regras import verificar
from backend.servico import PERIODO
from backend.tests.apoio import PRIMEIRO, cenario_real, cobertura, colaborador

UMA_SEMANA = Periodo(inicio=PRIMEIRO, fim=date(2027, 3, 7))


def _gerar(quadro, periodo=UMA_SEMANA, minimos=None, feriados=(), ferias=(), prefs=(), orcamento=ORCAMENTO_PADRAO):
    disponibilidade = Disponibilidade(list(quadro), list(ferias))
    cobertura_ = minimos if minimos is not None else cobertura()
    feriados_ = Feriados(list(feriados))
    return gerar_escala(
        "L004", list(quadro), disponibilidade, cobertura_, feriados_, list(prefs), periodo, orcamento
    )


class Capacidade(unittest.TestCase):
    def test_capacidade_e_disponiveis_menos_minimo(self):
        ana = colaborador("C0001")
        disponibilidade = Disponibilidade([ana], [])
        capacidade = capacidade_folga(disponibilidade, cobertura(seg=0), Feriados(), UMA_SEMANA)
        self.assertEqual(capacidade[PRIMEIRO], 1)

    def test_feriado_fica_fora_da_capacidade(self):
        ana = colaborador("C0001")
        disponibilidade = Disponibilidade([ana], [])
        feriados = Feriados([Feriado(PRIMEIRO, "Feriado")])
        capacidade = capacidade_folga(disponibilidade, cobertura(), feriados, UMA_SEMANA)
        self.assertNotIn(PRIMEIRO, capacidade)


class DomingoDeFolga(unittest.TestCase):
    def setUp(self):
        self.ana = colaborador("C0001")
        self.bia = colaborador("C0002")
        self.disponibilidade = Disponibilidade([self.ana, self.bia], [])

    def test_quem_tem_domingo_indisponivel_nao_recebe_atribuicao(self):
        ferias = [Ferias("C0002", date(2027, 3, 7), date(2027, 3, 7))]
        disponibilidade = Disponibilidade([self.ana, self.bia], ferias)
        atribuido = atribuir_domingos_de_folga(
            [self.ana, self.bia], disponibilidade, cobertura(), Feriados(), UMA_SEMANA
        )
        self.assertIn("C0001", atribuido)
        self.assertNotIn("C0002", atribuido)

    def test_domingo_de_feriado_nao_consome_vaga(self):
        feriados = Feriados([Feriado(date(2027, 3, 7), "Domingo fechado")])
        atribuido = atribuir_domingos_de_folga(
            [self.ana, self.bia], self.disponibilidade, cobertura(), feriados, UMA_SEMANA
        )
        self.assertEqual(atribuido, {})

    def test_sem_vaga_devolve_falha(self):
        quadro = [colaborador(f"C000{i}") for i in range(1, 5)]
        disponibilidade = Disponibilidade(quadro, [])
        resultado = atribuir_domingos_de_folga(
            quadro, disponibilidade, cobertura(dom=4), Feriados(), UMA_SEMANA
        )
        self.assertIsInstance(resultado, Falha)
        self.assertEqual(resultado.codigo, "SOLVER_SEM_SOLUCAO")


class AtribuicaoComCotas(unittest.TestCase):
    """O contrato do Passo 4 do design: cada dia fecha exatamente a cota pedida.

    Testa as funções internas de propósito: o design nomeia esse contrato, e é ele que garante
    que a cobertura mínima sai do gerador sem depender de sorte na escolha das pessoas.
    """

    def test_cotas_fixas_sao_respeitadas(self):
        quadro = [colaborador("C0001"), colaborador("C0002"), colaborador("C0003")]
        semana = UMA_SEMANA.semanas()[0]
        disponibilidade = Disponibilidade(quadro, [])
        sequencia = {pessoa.id: 0 for pessoa in quadro}
        preparada = _preparar_semana(
            semana, quadro, disponibilidade, cobertura(), Feriados(), {}, {}, sequencia
        )
        self.assertNotIsInstance(preparada, Falha)
        cota = {0: 2, 1: 2, 2: 2, 3: 2, 4: 2, 5: 2, 6: 3}
        self.assertEqual(sum(cota.values()), preparada.total_maximo)

        resultado = _atribuir(
            preparada, cota, sequencia, _Contagem(ORCAMENTO_PADRAO), 0, None
        )
        self.assertIsNotNone(resultado)
        combinacao, _ = resultado

        por_dia = dict.fromkeys(preparada.abertos, 0)
        for dias in combinacao.values():
            for indice in dias:
                por_dia[indice] += 1
        self.assertEqual(por_dia, cota)


class Busca(unittest.TestCase):
    def test_uma_pessoa_uma_semana(self):
        ana = colaborador("C0001")
        resultado = _gerar([ana])
        self.assertNotIsInstance(resultado, Falha)
        ana_disp = Disponibilidade([ana], [])
        self.assertEqual(verificar(resultado, [ana], ana_disp, cobertura(), Feriados()), [])

    def test_determinismo(self):
        quadro = [colaborador("C0001"), colaborador("C0002"), colaborador("C0003")]
        primeira = _gerar(quadro)
        segunda = _gerar(quadro)
        self.assertEqual(primeira.trabalham, segunda.trabalham)

    def test_orcamento_de_um_no_devolve_falha(self):
        resultado = _gerar([colaborador("C0001")], orcamento=1)
        self.assertIsInstance(resultado, Falha)
        self.assertEqual(resultado.codigo, "SOLVER_SEM_SOLUCAO")
        # FR-004: o diagnóstico diz onde a busca parou, não uma mensagem genérica.
        self.assertIn("semana de", resultado.detalhe)

    def test_instancia_impossivel_devolve_falha(self):
        resultado = _gerar([colaborador("C0001")], minimos=cobertura(seg=3))
        self.assertIsInstance(resultado, Falha)

    def test_gerente_nunca_aparece(self):
        gerente = colaborador("C0030", cargo="gerente")
        ana = colaborador("C0001")
        resultado = _gerar([gerente, ana])
        self.assertNotIsInstance(resultado, Falha)
        escalados = {identificador for ids in resultado.trabalham.values() for identificador in ids}
        self.assertNotIn("C0030", escalados)

    def test_preferencia_e_respeitada(self):
        quadro = [colaborador("C0001"), colaborador("C0002"), colaborador("C0003")]
        prefs = [Preferencia("C0001", 0)]  # segunda
        resultado = _gerar(quadro, prefs=prefs)
        self.assertNotIsInstance(resultado, Falha)
        self.assertEqual(preferencias_atendidas(resultado, prefs), [])

    def test_todos_pedem_o_mesmo_dia_e_a_escala_fecha(self):
        # O pedido é "todos podem pedir o mesmo e temos que fazer isso dar certo": três
        # pessoas pedindo a mesma segunda, com gente suficiente para cobrir o dia.
        quadro = [colaborador(f"C000{i}") for i in range(1, 6)]
        prefs = [Preferencia(f"C000{i}", 0) for i in range(1, 4)]
        minimos = cobertura(seg=1)
        resultado = _gerar(quadro, minimos=minimos, prefs=prefs)
        self.assertNotIsInstance(resultado, Falha, msg=getattr(resultado, "detalhe", ""))
        self.assertEqual(preferencias_atendidas(resultado, prefs), [])
        self.assertEqual(
            verificar(resultado, quadro, Disponibilidade(quadro, []), minimos, Feriados()), []
        )

    def test_preferencia_que_estoura_a_cobertura_diz_qual_dia(self):
        # Todo mundo pede segunda e a segunda precisa de 1: o dia não comporta o mínimo.
        quadro = [colaborador(f"C000{i}") for i in range(1, 4)]
        prefs = [Preferencia(f"C000{i}", 0) for i in range(1, 4)]
        resultado = _gerar(quadro, minimos=cobertura(seg=1), prefs=prefs)
        self.assertIsInstance(resultado, Falha)
        # C3 da spec 4: o diagnóstico diz onde parou; "nenhuma combinação fecha o período" não serve.
        self.assertIn("semana de", resultado.detalhe)
        self.assertIn("não comporta o mínimo", resultado.detalhe)

    def test_feriado_reduz_a_carga_da_semana(self):
        ana = colaborador("C0001")
        feriados = [Feriado(PRIMEIRO, "Feriado")]
        resultado = _gerar([ana], feriados=feriados)
        self.assertNotIsInstance(resultado, Falha)
        self.assertNotIn(PRIMEIRO, resultado.trabalham)


class AceiteL004(unittest.TestCase):
    """O aceite da spec 4: o gerador resolve a instância real sozinho.

    O teste roda **sem** passar orçamento, que é o que a borda usa. Ele mede a escala, não o
    relógio: o tempo é aferido por `curl` no `POST /api/escala/sugerir` (NFR-003).
    """

    def test_gera_escala_valida_da_loja_real(self):
        todos, disponibilidade, cobertura, feriados, preferencias = cenario_real()

        resultado = gerar_escala(
            "L004", todos, disponibilidade, cobertura, feriados, preferencias, PERIODO
        )
        self.assertNotIsInstance(resultado, Falha, msg=getattr(resultado, "detalhe", ""))
        self.assertIsInstance(resultado, Escala)
        self.assertEqual(verificar(resultado, todos, disponibilidade, cobertura, feriados), [])
        self.assertEqual(preferencias_atendidas(resultado, preferencias), [])


class InstanciaReal(unittest.TestCase):
    """As afirmações numéricas das Tasks 1 e 2 da spec 4, sobre os dados de verdade."""

    def test_domingo_nao_enche_os_domingos_das_semanas_apertadas(self):
        # FR-002: encher o domingo das semanas 2 e 3 tira a folga que elas precisam.
        todos, disponibilidade, cobertura, feriados, _ = cenario_real()
        pessoas = sorted((pessoa for pessoa in todos if not pessoa.eh_gerente), key=lambda p: p.id)
        atribuido = atribuir_domingos_de_folga(
            pessoas, disponibilidade, cobertura, feriados, PERIODO
        )
        self.assertNotIsInstance(atribuido, Falha)
        por_domingo = Counter(atribuido.values())
        self.assertLessEqual(por_domingo[date(2027, 3, 14)], 1)
        self.assertLessEqual(por_domingo[date(2027, 3, 21)], 1)

    def test_os_alvos_da_semana_2_somam_44(self):
        todos, disponibilidade, cobertura, feriados, preferencias = cenario_real()
        pessoas = sorted((pessoa for pessoa in todos if not pessoa.eh_gerente), key=lambda p: p.id)
        domingos = atribuir_domingos_de_folga(
            pessoas, disponibilidade, cobertura, feriados, PERIODO
        )
        self.assertNotIsInstance(domingos, Falha)
        preferidas = {
            preferencia.colaborador_id: preferencia.dia_semana for preferencia in preferencias
        }
        semana = [s for s in PERIODO.semanas() if PERIODO.contem_semana_inteira(s)][1]
        preparada = _preparar_semana(
            semana, pessoas, disponibilidade, cobertura, feriados, preferidas, domingos,
            {pessoa.id: 0 for pessoa in pessoas},
        )
        self.assertNotIsInstance(preparada, Falha)
        # A soma dos mínimos dos 7 dias é 43. Com a C0032 de atestado em 10, 11 e 12/03, ela fica
        # isenta da regra 1 na semana 2 e o alvo dela vira faixa: 39 no piso, 43 no teto. Ou seja,
        # a semana fica exatamente na cobertura mínima — qualquer ausência a mais a torna impossível.
        self.assertEqual(sum(preparada.minimo.values()), 43)
        self.assertEqual(preparada.total_minimo, 39)
        self.assertEqual(preparada.total_maximo, 43)

        cota = _cota_proporcional(preparada, 43)
        self.assertNotIsInstance(cota, Falha)
        self.assertEqual(sum(cota.values()), 43)
        for indice in preparada.abertos:
            self.assertGreaterEqual(cota[indice], preparada.minimo[indice])
            self.assertLessEqual(cota[indice], preparada.superior[indice])


if __name__ == "__main__":
    unittest.main()
