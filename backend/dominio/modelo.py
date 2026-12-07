"""Entidades e valores do domínio. Puro: sem I/O, sem HTTP e sem JSON."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

DIAS_SEMANA = ("seg", "ter", "qua", "qui", "sex", "sab", "dom")

_FORMATO_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def data_iso(texto: str) -> date:
    """Converte ``AAAA-MM-DD`` em ``date``; levanta ``ValueError`` no resto.

    O padrão é conferido antes de converter porque ``date.fromisoformat`` também aceita
    formas que o desafio não permite (``20270301``).
    """
    if not _FORMATO_ISO.fullmatch(texto):
        raise ValueError(f"fora do padrão AAAA-MM-DD: {texto!r}")
    return date.fromisoformat(texto)


@dataclass(frozen=True)
class Periodo:
    """Intervalo fechado de dias. É quem sabe em que semanas e domingos ele cai."""

    inicio: date
    fim: date

    def dias(self) -> list[date]:
        total = (self.fim - self.inicio).days + 1
        return [self.inicio + timedelta(days=i) for i in range(max(total, 0))]

    def semanas(self) -> list[list[date]]:
        """Semanas de segunda a domingo que tocam o período, da primeira à última."""
        if self.fim < self.inicio:
            return []
        segunda = self.inicio - timedelta(days=self.inicio.weekday())
        semanas = []
        while segunda <= self.fim:
            semanas.append([segunda + timedelta(days=i) for i in range(7)])
            segunda += timedelta(days=7)
        return semanas

    def domingos(self) -> list[date]:
        return [dia for dia in self.dias() if dia.weekday() == 6]

    def contem_semana_inteira(self, semana: Sequence[date]) -> bool:
        return semana[0] >= self.inicio and semana[-1] <= self.fim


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
        """O gerente não é escalado nem conta na cobertura.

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
class Feriado:
    data: date
    nome: str


class Feriados:
    """Dias em que a loja não abre. Conjunto vazio é válido.

    Feriado não é indisponibilidade de ninguém: a loja inteira fecha. Por isso fica
    separado de ``Disponibilidade`` (ADR-006) — misturar os dois isentaria todo mundo da
    regra 1 em qualquer semana com feriado.
    """

    def __init__(self, feriados: Sequence[Feriado] = ()) -> None:
        self._por_dia = {feriado.data: feriado.nome for feriado in feriados}

    def __contains__(self, dia: date) -> bool:
        return dia in self._por_dia

    def nome(self, dia: date) -> str:
        return self._por_dia.get(dia, "")


@dataclass(frozen=True)
class Cobertura:
    por_dia_semana: Mapping[str, int]

    def minimo(self, dia: date) -> int:
        return self.por_dia_semana[DIAS_SEMANA[dia.weekday()]]


@dataclass(frozen=True)
class Ponto:
    """Um ponto de atenção, no formato do CONTRATO.md."""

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
        """Chave de ordenação estável; o contrato diz que a ordem não importa."""
        return (self.data or date.min, self.tipo, self.colaborador or "")


@dataclass(frozen=True)
class Escala:
    loja: str
    periodo: Periodo
    trabalham: Mapping[date, Sequence[str]]

    def escalados(self, dia: date) -> Sequence[str]:
        return self.trabalham.get(dia, ())


class Disponibilidade:
    """Responde se alguém do quadro pode trabalhar num dia.

    Regra: ``admissão <= dia <= desligamento`` e fora de qualquer férias, com os dois
    extremos inclusivos. Só conhece quem está no quadro: o gerente e IDs fora do
    cadastro ficam de fora de propósito, para quem os escalar receber
    ``colaborador_desconhecido``.
    """

    def __init__(self, quadro: Sequence[Colaborador], ferias: Sequence[Ferias]) -> None:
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

    def disponiveis_no_dia(self, dia: date) -> int:
        """Quantas pessoas do quadro podem trabalhar no dia."""
        return sum(1 for colaborador_id in self._por_id if self.disponivel(colaborador_id, dia))

    def disponivel(self, colaborador_id: str, dia: date) -> bool:
        colaborador = self._por_id.get(colaborador_id)
        if colaborador is None:
            return False
        if dia < colaborador.admissao:
            return False
        if colaborador.desligamento is not None and dia > colaborador.desligamento:
            return False
        return not any(periodo.cobre(dia) for periodo in self._ferias.get(colaborador_id, ()))
