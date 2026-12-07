"""Entidades e valores do domínio da escala. Puro: sem I/O, HTTP ou JSON."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Mapping, Sequence

DIAS_SEMANA = ("seg", "ter", "qua", "qui", "sex", "sab", "dom")

_FORMATO_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def data_iso(texto: str) -> date:
    """Converte ``AAAA-MM-DD`` em ``date``.

    O padrão é conferido antes de converter porque ``date.fromisoformat`` também aceita
    formatos que o desafio não permite (``20270301``). Levanta ``ValueError``.
    """
    if not _FORMATO_ISO.fullmatch(texto):
        raise ValueError(f"fora do padrão AAAA-MM-DD: {texto!r}")
    return date.fromisoformat(texto)


def codigo_dia_semana(dia: date) -> str:
    """Devolve ``seg``..``dom``, a mesma convenção de ``cobertura_minima.csv``."""
    return DIAS_SEMANA[dia.weekday()]


@dataclass(frozen=True)
class Colaborador:
    id: str
    nome: str
    loja_id: str
    cargo: str
    admissao: date
    desligamento: date | None
    dias_trabalho_semana: int

    @property
    def eh_gerente(self) -> bool:
        """O gerente não é escalado nem conta na cobertura (spec 1, P2).

        A comparação ignora maiúsculas e espaços porque o CSV é digitado à mão.
        """
        return self.cargo.strip().lower() == "gerente"


@dataclass(frozen=True)
class Ferias:
    colaborador_id: str
    inicio: date
    fim: date

    def cobre(self, dia: date) -> bool:
        """Férias incluem o primeiro e o último dia (dados/LEIAME.md)."""
        return self.inicio <= dia <= self.fim


@dataclass(frozen=True)
class Cobertura:
    por_dia_semana: Mapping[str, int]

    def minimo(self, dia: date) -> int:
        return self.por_dia_semana[codigo_dia_semana(dia)]


@dataclass(frozen=True)
class Ponto:
    """Um ponto de atenção no formato do CONTRATO.md."""

    tipo: str
    data: date | None
    colaborador: str | None
    mensagem: str

    def como_dict(self) -> dict:
        return {
            "tipo": self.tipo,
            "data": self.data.isoformat() if self.data is not None else None,
            "colaborador": self.colaborador,
            "mensagem": self.mensagem,
        }

    def ordem(self) -> tuple:
        """Chave de ordenação estável; a ordem não importa para o contrato."""
        return (self.data or date.min, self.tipo, self.colaborador or "")


@dataclass(frozen=True)
class Escala:
    loja: str
    inicio: date
    fim: date
    trabalham: Mapping[date, Sequence[str]]

    def dias(self) -> list[date]:
        total = (self.fim - self.inicio).days + 1
        return [self.inicio + timedelta(days=i) for i in range(total)]

    def escalados(self, dia: date) -> Sequence[str]:
        return self.trabalham.get(dia, ())
