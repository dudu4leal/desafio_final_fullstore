"""Leitura e escrita dos CSV de ``dados/`` (spec 1, P3, P5 e E7)."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import Sequence

from ..dominio.erros import ErroAplicacao
from ..dominio.modelo import DIAS_SEMANA, Cobertura, Colaborador, Ferias, data_iso

COLUNAS_COLABORADOR = (
    "colaborador_id",
    "nome",
    "loja_id",
    "cargo",
    "data_admissao",
    "data_desligamento",
    "anotacao_do_gerente",
    "dias_trabalho_semana",
)

CARGA_PADRAO = 5


def _data(valor: str, campo: str, origem: str) -> date:
    """Converte uma data do CSV, rejeitando com mensagem o que não for AAAA-MM-DD (E7)."""
    texto = (valor or "").strip()
    try:
        return data_iso(texto)
    except ValueError:
        raise ErroAplicacao(
            "DATA_INVALIDA", f"{campo} de {origem} não está em AAAA-MM-DD: {texto!r}"
        ) from None


def _carga(valor: str, colaborador_id: str) -> int:
    texto = (valor or "").strip() or str(CARGA_PADRAO)
    try:
        dias = int(texto)
    except ValueError:
        raise ErroAplicacao(
            "CARGA_INVALIDA", f"dias_trabalho_semana de {colaborador_id} não é número: {texto!r}"
        ) from None
    if not 1 <= dias <= 6:
        raise ErroAplicacao(
            "CARGA_INVALIDA", f"dias_trabalho_semana de {colaborador_id} fora de 1 a 6: {dias}"
        )
    return dias


def _ler(caminho: Path, colunas_obrigatorias: Sequence[str]) -> list[dict[str, str]]:
    if not caminho.exists():
        raise ErroAplicacao(
            "ARQUIVO_AUSENTE", f"não encontrei {caminho.name} em dados/", status=404
        )
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        colunas = leitor.fieldnames or []
        faltando = [coluna for coluna in colunas_obrigatorias if coluna not in colunas]
        if faltando:
            raise ErroAplicacao(
                "CABECALHO_INVALIDO",
                f"{caminho.name} não tem a(s) coluna(s): {', '.join(faltando)}",
            )
        return list(leitor)


def carregar_colaboradores(caminho: Path) -> list[Colaborador]:
    colaboradores = []
    for linha in _ler(caminho, COLUNAS_COLABORADOR):
        colaborador_id = (linha["colaborador_id"] or "").strip()
        if not colaborador_id:
            raise ErroAplicacao("COLABORADOR_INVALIDO", f"{caminho.name} tem uma linha sem ID")
        desligamento = (linha["data_desligamento"] or "").strip()
        colaboradores.append(
            Colaborador(
                id=colaborador_id,
                nome=(linha["nome"] or "").strip(),
                loja_id=(linha["loja_id"] or "").strip(),
                cargo=(linha["cargo"] or "").strip(),
                admissao=_data(linha["data_admissao"], "data_admissao", colaborador_id),
                desligamento=(
                    _data(desligamento, "data_desligamento", colaborador_id)
                    if desligamento
                    else None
                ),
                dias_trabalho_semana=_carga(linha["dias_trabalho_semana"], colaborador_id),
            )
        )
    return colaboradores


def carregar_ferias(caminho: Path) -> list[Ferias]:
    ferias = []
    for linha in _ler(caminho, ("colaborador_id", "inicio", "fim")):
        colaborador_id = (linha["colaborador_id"] or "").strip()
        inicio = _data(linha["inicio"], "inicio das férias", colaborador_id)
        fim = _data(linha["fim"], "fim das férias", colaborador_id)
        if fim < inicio:
            raise ErroAplicacao(
                "FERIAS_INVALIDA", f"as férias de {colaborador_id} terminam antes de começar"
            )
        ferias.append(Ferias(colaborador_id, inicio, fim))
    return ferias


def carregar_lojas(caminho: Path) -> dict[str, dict[str, str]]:
    return {
        (linha["loja_id"] or "").strip(): linha
        for linha in _ler(caminho, ("loja_id", "nome"))
    }


def carregar_cobertura(caminho: Path, loja_id: str) -> Cobertura:
    for linha in _ler(caminho, ("loja_id",) + DIAS_SEMANA):
        if (linha["loja_id"] or "").strip() != loja_id:
            continue
        por_dia: dict[str, int] = {}
        for dia in DIAS_SEMANA:
            texto = (linha[dia] or "").strip()
            try:
                por_dia[dia] = int(texto)
            except ValueError:
                raise ErroAplicacao(
                    "COBERTURA_INVALIDA",
                    f"cobertura de {loja_id} em {dia} não é número: {texto!r}",
                ) from None
        return Cobertura(por_dia)
    raise ErroAplicacao(
        "LOJA_SEM_COBERTURA", f"não há cobertura mínima para a loja {loja_id}", status=404
    )


def acrescentar_colaborador(caminho: Path, colaborador: Colaborador) -> None:
    """Acrescenta uma linha ao CSV, sem reescrever as existentes (P5)."""
    if not caminho.exists():
        raise ErroAplicacao(
            "ARQUIVO_AUSENTE", f"não encontrei {caminho.name} em dados/", status=404
        )
    if caminho.read_bytes()[-1:] not in (b"\n", b""):
        with caminho.open("ab") as arquivo:
            arquivo.write(b"\r\n")
    with caminho.open("a", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo, lineterminator="\r\n")
        escritor.writerow(
            [
                colaborador.id,
                colaborador.nome,
                colaborador.loja_id,
                colaborador.cargo,
                colaborador.admissao.isoformat(),
                colaborador.desligamento.isoformat() if colaborador.desligamento else "",
                "",
                colaborador.dias_trabalho_semana,
            ]
        )
