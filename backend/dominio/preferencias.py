"""Preferências do gerente: restrição dura do gerador e invisível ao verificador.

A pessoa pediu para não trabalhar num dia da semana. O gerador é obrigado a atender; o
verificador não aponta, porque preferência não é regra do briefing.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .modelo import DIAS_SEMANA, Escala


@dataclass(frozen=True)
class Preferencia:
    colaborador_id: str
    dia_semana: int  # 0 = segunda ... 6 = domingo, igual a date.weekday()


def indice_do_dia(codigo: str) -> int:
    """Converte ``seg``..``dom`` no índice de ``date.weekday()``.

    Levanta ``ValueError`` para código desconhecido, para a borda traduzir em erro com código.
    """
    if codigo not in DIAS_SEMANA:
        raise ValueError(f"dia da semana inválido: {codigo!r}")
    return DIAS_SEMANA.index(codigo)


def preferencias_atendidas(
    escala: Escala, preferencias: Sequence[Preferencia]
) -> list[str]:
    """Devolve as violações legíveis. Lista vazia significa todas as preferências atendidas."""
    violacoes = []
    for preferencia in preferencias:
        for dia in escala.periodo.dias():
            if dia.weekday() != preferencia.dia_semana:
                continue
            if preferencia.colaborador_id in escala.escalados(dia):
                violacoes.append(
                    f"{preferencia.colaborador_id} trabalha em {dia:%d/%m} "
                    f"({DIAS_SEMANA[preferencia.dia_semana]}), mas pediu folga nesse dia."
                )
    return violacoes
