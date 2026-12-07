"""As cinco regras do briefing, em funções puras.

A API e o ``verificar.cmd`` chamam ``verificar`` — a mesma função. Não existe segunda
fonte da verdade sobre o que é uma escala válida.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from .modelo import Cobertura, Colaborador, Disponibilidade, Escala, Periodo, Ponto


def verificar(
    escala: Escala,
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
) -> list[Ponto]:
    """Devolve os pontos de atenção da escala. Lista vazia: escala sem problemas."""
    periodo = escala.periodo
    escalados = {dia: set(escala.escalados(dia)) for dia in periodo.dias()}
    # O gerente pode chegar aqui; ele nunca entra na conta.
    quadro = [colaborador for colaborador in quadro if not colaborador.eh_gerente]
    pontos = [
        *_regra5_indisponivel(periodo, escalados, disponibilidade),
        *_desconhecido(periodo, escalados, disponibilidade),
        *_regra1_folgas_na_semana(periodo, escalados, quadro, disponibilidade),
        *_regra2_dias_seguidos(periodo, escalados, quadro, disponibilidade),
        *_regra3_domingo_de_folga(periodo, escalados, quadro, disponibilidade),
        *_regra4_cobertura_minima(periodo, escalados, disponibilidade, cobertura),
    ]
    return sorted(pontos, key=Ponto.ordem)


def trabalhou(
    escalados: dict[date, set[str]],
    dia: date,
    colaborador_id: str,
    disponibilidade: Disponibilidade,
) -> bool:
    """Trabalho de fato: escalado **e** disponível.

    Para as regras 2 e 3, dia indisponível conta como dia sem trabalho, mesmo que a
    escala erre e escale a pessoa em férias. Nesse caso o erro aparece como
    ``indisponivel``, e não some com o buraco de cobertura.
    """
    return colaborador_id in escalados[dia] and disponibilidade.disponivel(colaborador_id, dia)


def _regra1_folgas_na_semana(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Regra 1: em cada semana, N dias de trabalho, sendo N a carga da pessoa.

    A regra não vale na semana em que a pessoa não está disponível nos 7 dias
    (férias, admissão ou desligamento no meio da semana).
    """
    pontos = []
    for semana in periodo.semanas():
        if not periodo.contem_semana_inteira(semana):
            continue
        for colaborador in quadro:
            if not all(disponibilidade.disponivel(colaborador.id, dia) for dia in semana):
                continue
            trabalhados = sum(1 for dia in semana if colaborador.id in escalados[dia])
            if trabalhados != colaborador.dias_trabalho_semana:
                pontos.append(
                    Ponto(
                        "folgas_semana",
                        semana[0],
                        colaborador.id,
                        f"{colaborador.nome} trabalhou {trabalhados} dia(s) na semana de "
                        f"{semana[0]:%d/%m}, mas a carga é {colaborador.dias_trabalho_semana}.",
                    )
                )
    return pontos


def _regra2_dias_seguidos(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Regra 2: no máximo 5 dias seguidos, inclusive na virada de semana.

    Um item por sequência, na data do 6º dia. Sequência de 7 dias ou mais continua
    gerando um item só.
    """
    pontos = []
    for colaborador in quadro:
        sequencia = 0
        for dia in periodo.dias():
            if not trabalhou(escalados, dia, colaborador.id, disponibilidade):
                sequencia = 0
                continue
            sequencia += 1
            if sequencia == 6:
                pontos.append(
                    Ponto(
                        "dias_seguidos",
                        dia,
                        colaborador.id,
                        f"{colaborador.nome} chegou a 6 dias seguidos de trabalho em {dia:%d/%m}.",
                    )
                )
    return pontos


def _regra3_domingo_de_folga(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Regra 3: pelo menos um domingo sem trabalhar no período."""
    domingos = periodo.domingos()
    if not domingos:
        return []
    pontos = []
    for colaborador in quadro:
        trabalhou_todos = all(
            trabalhou(escalados, domingo, colaborador.id, disponibilidade)
            for domingo in domingos
        )
        if trabalhou_todos:
            pontos.append(
                Ponto(
                    "domingo_no_mes",
                    None,
                    colaborador.id,
                    f"{colaborador.nome} não tem nenhum domingo de folga no período.",
                )
            )
    return pontos


def _regra4_cobertura_minima(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
) -> list[Ponto]:
    """Regra 4: gente trabalhando >= mínimo do dia da semana.

    Conta só quem está no quadro e disponível: escalar alguém de férias não fecha a
    cobertura.
    """
    pontos = []
    for dia in periodo.dias():
        trabalhando = sum(
            1
            for colaborador_id in escalados[dia]
            if disponibilidade.conhece(colaborador_id)
            and disponibilidade.disponivel(colaborador_id, dia)
        )
        minimo = cobertura.minimo(dia)
        if trabalhando < minimo:
            pontos.append(
                Ponto(
                    "cobertura_minima",
                    dia,
                    None,
                    f"{dia:%d/%m} tem {trabalhando} pessoa(s) trabalhando, abaixo do mínimo de {minimo}.",
                )
            )
    return pontos


def _regra5_indisponivel(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Regra 5: ninguém escalado em férias, antes da admissão ou depois do desligamento."""
    pontos = []
    for dia in periodo.dias():
        for colaborador_id in sorted(escalados[dia]):
            if not disponibilidade.conhece(colaborador_id):
                continue
            if disponibilidade.disponivel(colaborador_id, dia):
                continue
            colaborador = disponibilidade.colaborador(colaborador_id)
            pontos.append(
                Ponto(
                    "indisponivel",
                    dia,
                    colaborador_id,
                    f"{colaborador.nome} está escalado em {dia:%d/%m}, mas não está disponível nesse dia.",
                )
            )
    return pontos


def _desconhecido(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Tipo novo: ID fora do quadro, incluindo o do gerente."""
    pontos = []
    for dia in periodo.dias():
        for colaborador_id in sorted(escalados[dia]):
            if disponibilidade.conhece(colaborador_id):
                continue
            pontos.append(
                Ponto(
                    "colaborador_desconhecido",
                    dia,
                    colaborador_id,
                    f"O ID {colaborador_id} não faz parte do quadro da loja.",
                )
            )
    return pontos
