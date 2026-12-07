"""As regras do briefing em uma função pura (spec 1, D1).

A API e o ``verificar.cmd`` chamam esta mesma função: não existe segunda fonte da verdade.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Sequence

from .disponibilidade import Disponibilidade
from .modelo import Cobertura, Colaborador, Escala, Ponto


def verificar(
    escala: Escala,
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
) -> list[Ponto]:
    """Devolve os pontos de atenção da escala. Lista vazia significa escala sem problemas."""
    dias = escala.dias()
    escalados: dict[date, set[str]] = {dia: set(escala.escalados(dia)) for dia in dias}
    quadro = [colaborador for colaborador in quadro if not colaborador.eh_gerente]
    pontos: list[Ponto] = []
    pontos += _indisponiveis(dias, escalados, disponibilidade)
    pontos += _desconhecidos(dias, escalados, disponibilidade)
    pontos += _folgas_semana(dias, escalados, quadro, disponibilidade, escala)
    pontos += _dias_seguidos(dias, escalados, quadro, disponibilidade)
    pontos += _domingo_no_mes(dias, escalados, quadro, disponibilidade)
    pontos += _cobertura_minima(dias, escalados, disponibilidade, cobertura)
    return sorted(pontos, key=Ponto.ordem)


def _trabalhou(
    escalados: dict[date, set[str]],
    dia: date,
    colaborador_id: str,
    disponibilidade: Disponibilidade,
) -> bool:
    """Trabalho de fato: escalado **e** disponível.

    Para as regras 2 e 3, dia indisponível conta como dia sem trabalho (briefing), mesmo que
    a escala erre e escale a pessoa em férias. Nesse caso o erro aparece como ``indisponivel``.
    """
    return colaborador_id in escalados[dia] and disponibilidade.disponivel(colaborador_id, dia)


def _semanas(dias: Sequence[date]) -> list[list[date]]:
    """Semanas de segunda a domingo que cobrem o período."""
    if not dias:
        return []
    inicio = dias[0] - timedelta(days=dias[0].weekday())
    semanas = []
    while inicio <= dias[-1]:
        semanas.append([inicio + timedelta(days=i) for i in range(7)])
        inicio += timedelta(days=7)
    return semanas


def _indisponiveis(
    dias: Sequence[date],
    escalados: dict[date, set[str]],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Regra 5: ninguém escalado em férias, antes da admissão ou depois do desligamento."""
    pontos = []
    for dia in dias:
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


def _desconhecidos(
    dias: Sequence[date],
    escalados: dict[date, set[str]],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Tipo novo (spec 1, P6): ID fora do quadro, inclusive o do gerente."""
    pontos = []
    for dia in dias:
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


def _folgas_semana(
    dias: Sequence[date],
    escalados: dict[date, set[str]],
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    escala: Escala,
) -> list[Ponto]:
    """Regra 1 generalizada: N dias de trabalho por semana, N da carga de cada pessoa.

    Não vale na semana em que a pessoa não está disponível nos 7 dias (férias, admissão
    ou desligamento no meio da semana), conforme E1 da spec 1.
    """
    pontos = []
    for semana in _semanas(dias):
        if semana[0] < escala.inicio or semana[-1] > escala.fim:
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


def _dias_seguidos(
    dias: Sequence[date],
    escalados: dict[date, set[str]],
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Regra 2: no máximo 5 dias seguidos, inclusive na virada de semana.

    Um item por sequência, na data do 6º dia. Dia sem trabalho de fato (folga, férias,
    antes da admissão, depois do desligamento) zera a sequência. Uma sequência de 7 dias
    ou mais continua gerando um item só.
    """
    pontos = []
    for colaborador in quadro:
        sequencia = 0
        for dia in dias:
            if not _trabalhou(escalados, dia, colaborador.id, disponibilidade):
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


def _domingo_no_mes(
    dias: Sequence[date],
    escalados: dict[date, set[str]],
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
) -> list[Ponto]:
    """Regra 3: pelo menos um domingo sem trabalhar no período.

    Domingo indisponível conta como folga: a pessoa não trabalhou nele.
    """
    domingos = [dia for dia in dias if dia.weekday() == 6]
    if not domingos:
        return []
    pontos = []
    for colaborador in quadro:
        if all(
            _trabalhou(escalados, domingo, colaborador.id, disponibilidade)
            for domingo in domingos
        ):
            pontos.append(
                Ponto(
                    "domingo_no_mes",
                    None,
                    colaborador.id,
                    f"{colaborador.nome} não tem nenhum domingo de folga no período.",
                )
            )
    return pontos


def _cobertura_minima(
    dias: Sequence[date],
    escalados: dict[date, set[str]],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
) -> list[Ponto]:
    """Regra 4: gente trabalhando >= mínimo do dia da semana.

    Só conta quem está no quadro **e** disponível. Assim, escalar alguém de férias gera
    ``indisponivel`` e não esconde o buraco de cobertura.
    """
    pontos = []
    for dia in dias:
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
