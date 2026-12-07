"""As cinco regras do briefing, em funções puras.

A API e o ``verificar.cmd`` chamam ``verificar`` — a mesma função. Não existe segunda
fonte da verdade sobre o que é uma escala válida.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from .modelo import (
    Cobertura,
    Colaborador,
    Disponibilidade,
    Escala,
    Feriados,
    Periodo,
    Ponto,
)


def verificar(
    escala: Escala,
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
    feriados: Feriados | None = None,
) -> list[Ponto]:
    """Devolve os pontos de atenção da escala. Lista vazia: escala sem problemas."""
    feriados = feriados if feriados is not None else Feriados()
    periodo = escala.periodo
    escalados = {dia: set(escala.escalados(dia)) for dia in periodo.dias()}
    # O gerente pode chegar aqui; ele nunca entra na conta.
    quadro = [colaborador for colaborador in quadro if not colaborador.eh_gerente]
    pontos = [
        *_regra5_indisponivel(periodo, escalados, disponibilidade),
        *_desconhecido(periodo, escalados, disponibilidade),
        *_feriado(periodo, escalados, disponibilidade, feriados),
        *_regra1_folgas_na_semana(periodo, escalados, quadro, disponibilidade, feriados),
        *_regra2_dias_seguidos(periodo, escalados, quadro, disponibilidade, feriados),
        *_regra3_domingo_de_folga(periodo, escalados, quadro, disponibilidade, feriados),
        *_regra4_cobertura_minima(periodo, escalados, disponibilidade, cobertura, feriados),
    ]
    return sorted(pontos, key=Ponto.ordem)


def trabalhou(
    escalados: dict[date, set[str]],
    dia: date,
    colaborador_id: str,
    disponibilidade: Disponibilidade,
    feriados: Feriados,
) -> bool:
    """Trabalho de fato: escalado, disponível e loja aberta.

    Para as regras 1, 2 e 3, dia sem trabalho conta como folga — inclusive férias e
    feriado. Se a escala errar e escalar alguém nesses dias, o erro aparece como
    ``indisponivel`` ou ``feriado``, e não some com o buraco de cobertura.
    """
    return (
        colaborador_id in escalados[dia]
        and dia not in feriados
        and disponibilidade.disponivel(colaborador_id, dia)
    )


def _regra1_folgas_na_semana(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    feriados: Feriados,
) -> list[Ponto]:
    """Regra 1: em cada semana, N dias de trabalho, sendo N a carga da pessoa.

    A regra não vale quando a semana não permite cumpri-la: pessoa indisponível em algum
    dia (férias, admissão, desligamento) ou loja fechada em feriado o bastante para
    sobrar menos dias abertos que a carga.
    """
    pontos = []
    for semana in periodo.semanas():
        if not periodo.contem_semana_inteira(semana):
            continue
        dias_abertos = sum(1 for dia in semana if dia not in feriados)
        for colaborador in quadro:
            if not all(disponibilidade.disponivel(colaborador.id, dia) for dia in semana):
                continue
            if dias_abertos < colaborador.dias_trabalho_semana:
                continue
            trabalhados = sum(
                1
                for dia in semana
                if trabalhou(escalados, dia, colaborador.id, disponibilidade, feriados)
            )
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
    feriados: Feriados,
) -> list[Ponto]:
    """Regra 2: no máximo 5 dias seguidos, inclusive na virada de semana.

    Um item por sequência, na data do 6º dia. Sequência de 7 dias ou mais continua
    gerando um item só.
    """
    pontos = []
    for colaborador in quadro:
        sequencia = 0
        for dia in periodo.dias():
            if not trabalhou(escalados, dia, colaborador.id, disponibilidade, feriados):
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
    feriados: Feriados,
) -> list[Ponto]:
    """Regra 3: pelo menos um domingo sem trabalhar no período."""
    domingos = periodo.domingos()
    if not domingos:
        return []
    pontos = []
    for colaborador in quadro:
        trabalhou_todos = all(
            trabalhou(escalados, domingo, colaborador.id, disponibilidade, feriados)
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
    feriados: Feriados,
) -> list[Ponto]:
    """Regra 4: gente trabalhando >= mínimo do dia da semana.

    Conta só quem está no quadro e disponível: escalar alguém de férias não fecha a
    cobertura. Feriado não tem cobertura: a loja não abre.
    """
    pontos = []
    for dia in periodo.dias():
        if dia in feriados:
            continue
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


def _feriado(
    periodo: Periodo,
    escalados: dict[date, set[str]],
    disponibilidade: Disponibilidade,
    feriados: Feriados,
) -> list[Ponto]:
    """Ninguém trabalha em feriado: a loja não abre."""
    pontos = []
    for dia in periodo.dias():
        if dia not in feriados:
            continue
        for colaborador_id in sorted(escalados[dia]):
            pessoa = (
                disponibilidade.colaborador(colaborador_id).nome
                if disponibilidade.conhece(colaborador_id)
                else colaborador_id
            )
            pontos.append(
                Ponto(
                    "feriado",
                    dia,
                    colaborador_id,
                    f"{pessoa} está escalado em {dia:%d/%m} ({feriados.nome(dia)}), "
                    "mas a loja não abre em feriado.",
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
