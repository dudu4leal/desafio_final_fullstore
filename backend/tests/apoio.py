"""Apoio dos testes: constantes e construtores de cenários sintéticos."""

from __future__ import annotations

import shutil
import tempfile
from datetime import date
from pathlib import Path

from backend.dados import (
    carregar_cobertura,
    carregar_colaboradores,
    carregar_feriados,
    carregar_ferias,
    carregar_preferencias,
)
from backend.dominio.modelo import (
    DIAS_SEMANA,
    Cobertura,
    Colaborador,
    Disponibilidade,
    Escala,
    Feriados,
    Periodo,
)

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados"

PRIMEIRO = date(2027, 3, 1)  # segunda-feira
ULTIMO = date(2027, 3, 28)  # domingo

ARQUIVOS_DE_DADOS = (
    "colaboradores.csv",
    "ferias.csv",
    "lojas.csv",
    "cobertura_minima.csv",
    "feriados.csv",
    "preferencias.csv",
)


def cenario_real():
    """Quadro, disponibilidade, cobertura, feriados e preferências da loja real (L004)."""
    todos = carregar_colaboradores(DADOS / "colaboradores.csv")
    disponibilidade = Disponibilidade(todos, carregar_ferias(DADOS / "ferias.csv"))
    cobertura = carregar_cobertura(DADOS / "cobertura_minima.csv", "L004")
    feriados = Feriados(carregar_feriados(DADOS / "feriados.csv"))
    preferencias = carregar_preferencias(DADOS / "preferencias.csv")
    return todos, disponibilidade, cobertura, feriados, preferencias


def repositorio_temporario(com_frontend: bool = False) -> Path:
    """Cópia temporária de ``dados/``: nenhum teste escreve nos dados de verdade."""
    raiz = Path(tempfile.mkdtemp())
    (raiz / "dados").mkdir()
    (raiz / "saida").mkdir()
    for nome in ARQUIVOS_DE_DADOS:
        shutil.copy(DADOS / nome, raiz / "dados" / nome)
    if com_frontend:
        (raiz / "frontend").mkdir()
        (raiz / "frontend" / "index.html").write_text("<h1>ok</h1>", encoding="utf-8")
        # /painel é rota fixa do servidor (FR-009): sem o arquivo, a rota devolveria 404.
        (raiz / "frontend" / "painel.html").write_text("<h1>painel</h1>", encoding="utf-8")
    return raiz


def colaborador(
    colaborador_id: str = "C0001",
    *,
    nome: str | None = None,
    carga: int = 5,
    admissao: date = date(2020, 1, 1),
    desligamento: date | None = None,
    cargo: str = "vendedor",
    loja: str = "L004",
) -> Colaborador:
    return Colaborador(
        id=colaborador_id,
        nome=nome or colaborador_id,
        loja_id=loja,
        cargo=cargo,
        admissao=admissao,
        desligamento=desligamento,
        dias_trabalho_semana=carga,
    )


def cobertura(**minimos: int) -> Cobertura:
    """Cobertura mínima por dia da semana; quem não for citado fica com 0."""
    por_dia = {dia: 0 for dia in DIAS_SEMANA}
    por_dia.update(minimos)
    return Cobertura(por_dia)


def escala_entre(inicio: date, fim: date, trabalham: dict[str, list[str]]) -> Escala:
    """Monta uma escala a partir de datas ISO e listas de IDs."""
    return Escala(
        loja="L004",
        periodo=Periodo(inicio=inicio, fim=fim),
        trabalham={
            date.fromisoformat(chave): tuple(valor) for chave, valor in trabalham.items()
        },
    )


def tipos(pontos) -> list[str]:
    return [ponto.tipo for ponto in pontos]


def de_tipo(pontos, tipo: str):
    return [ponto for ponto in pontos if ponto.tipo == tipo]
