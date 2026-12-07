"""Leitura e escrita de ``saida/escala.json`` no formato do CONTRATO.md."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from ..dominio.erros import ErroAplicacao
from ..dominio.modelo import Escala, data_iso


def carregar_escala(caminho: Path) -> Escala:
    try:
        texto = caminho.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ErroAplicacao(
            "ESCALA_NAO_ENCONTRADA", f"não encontrei {caminho}", status=404
        ) from None
    try:
        bruto = json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ErroAplicacao(
            "ESCALA_INVALIDA",
            f"{caminho.name} não é JSON válido: {erro.msg} (linha {erro.lineno})",
            status=400,
        ) from None
    return escala_de_dict(bruto, caminho.name)


def escala_para_dict(escala: Escala) -> dict:
    """Formato do CONTRATO.md. Mapper explícito: o domínio não se serializa sozinho."""
    return {
        "loja": escala.loja,
        "inicio": escala.inicio.isoformat(),
        "fim": escala.fim.isoformat(),
        "trabalham": {
            dia.isoformat(): list(escala.escalados(dia))
            for dia in escala.dias()
            if escala.escalados(dia)
        },
    }


def salvar_escala(caminho: Path, escala: Escala) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conteudo = escala_para_dict(escala)
    caminho.write_text(
        json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def escala_de_dict(bruto: Any, origem: str) -> Escala:
    if not isinstance(bruto, dict):
        raise ErroAplicacao(
            "ESCALA_INVALIDA", f"{origem} precisa ser um objeto JSON", status=400
        )
    loja = bruto.get("loja")
    if not isinstance(loja, str) or not loja.strip():
        raise ErroAplicacao(
            "ESCALA_INVALIDA", f"{origem} não tem o campo 'loja'", status=400
        )
    inicio = _campo_data(bruto, "inicio", origem)
    fim = _campo_data(bruto, "fim", origem)
    if fim < inicio:
        raise ErroAplicacao(
            "ESCALA_INVALIDA", f"{origem}: 'fim' é anterior a 'inicio'", status=400
        )
    trabalham_bruto = bruto.get("trabalham", {})
    if not isinstance(trabalham_bruto, dict):
        raise ErroAplicacao(
            "ESCALA_INVALIDA", f"{origem}: 'trabalham' precisa ser um objeto", status=400
        )
    trabalham: dict[date, tuple[str, ...]] = {}
    for chave, valor in trabalham_bruto.items():
        dia = _chave_data(chave)
        if dia is None:
            continue  # E4: data fora do padrão na chave é ignorada
        if not isinstance(valor, list):
            continue  # E4: valor sem lista é tratado como dia sem ninguém
        ids = tuple(str(item) for item in valor)
        if ids:
            trabalham[dia] = ids
    return Escala(loja=loja.strip(), inicio=inicio, fim=fim, trabalham=trabalham)


def _campo_data(bruto: dict, campo: str, origem: str) -> date:
    valor = bruto.get(campo)
    if not isinstance(valor, str):
        raise ErroAplicacao(
            "ESCALA_INVALIDA", f"{origem} não tem o campo '{campo}'", status=400
        )
    try:
        return data_iso(valor.strip())
    except ValueError:
        raise ErroAplicacao(
            "ESCALA_INVALIDA",
            f"{origem}: '{campo}' não está em AAAA-MM-DD: {valor!r}",
            status=400,
        ) from None


def _chave_data(chave: Any) -> date | None:
    if not isinstance(chave, str):
        return None
    try:
        return data_iso(chave.strip())
    except ValueError:
        return None
