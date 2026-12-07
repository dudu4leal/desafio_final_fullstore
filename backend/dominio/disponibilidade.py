"""Disponibilidade de cada pessoa em cada dia (spec 1, D4)."""

from __future__ import annotations

from datetime import date
from typing import Sequence

from .modelo import Colaborador, Ferias


class Disponibilidade:
    """Responde se um colaborador do quadro pode trabalhar num dia.

    Regra (D4): ``admissão <= dia <= desligamento`` e fora de qualquer férias.
    Os dois extremos são inclusivos porque ``data_desligamento`` é o último dia de
    trabalho e as férias vão "do primeiro ao último dia, inclusive" (dados/LEIAME.md).

    Só conhece quem está no quadro. O gerente e IDs fora do cadastro ficam de fora
    de propósito: quem os escala recebe ``colaborador_desconhecido`` (spec 1, P6).
    """

    def __init__(self, quadro: Sequence[Colaborador], ferias: Sequence[Ferias]) -> None:
        # O gerente nunca é conhecido aqui: quem o escalar recebe colaborador_desconhecido (P6).
        self._por_id = {
            colaborador.id: colaborador for colaborador in quadro if not colaborador.eh_gerente
        }
        self._ferias: dict[str, list[Ferias]] = {}
        for periodo in ferias:
            self._ferias.setdefault(periodo.colaborador_id, []).append(periodo)

    def conhece(self, colaborador_id: str) -> bool:
        return colaborador_id in self._por_id

    def colaborador(self, colaborador_id: str) -> Colaborador:
        return self._por_id[colaborador_id]

    def disponivel(self, colaborador_id: str, dia: date) -> bool:
        colaborador = self._por_id.get(colaborador_id)
        if colaborador is None:
            return False
        if dia < colaborador.admissao:
            return False
        if colaborador.desligamento is not None and dia > colaborador.desligamento:
            return False
        return not any(periodo.cobre(dia) for periodo in self._ferias.get(colaborador_id, ()))
