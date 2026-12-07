"""Persistência dos arquivos de dados: CSV de ``dados/`` e o ``escala.json``.

Um módulo só porque o motivo para mudar é um só: o formato dos arquivos.
Nenhuma regra de negócio mora aqui.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

from .dominio.modelo import (
    DIAS_SEMANA,
    Cobertura,
    Colaborador,
    Escala,
    Feriado,
    Ferias,
    Periodo,
    data_iso,
)
from .dominio.preferencias import Preferencia, indice_do_dia
from .erros import CodigoErro, ErroAplicacao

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


# --------------------------------------------------------------------------- CSV


def _ler_csv(caminho: Path, colunas_obrigatorias: Sequence[str]) -> list[dict[str, str]]:
    if not caminho.exists():
        raise ErroAplicacao(
            CodigoErro.ARQUIVO_AUSENTE, f"não encontrei {caminho.name} em dados/", status=404
        )
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        colunas = leitor.fieldnames or []
        faltando = [coluna for coluna in colunas_obrigatorias if coluna not in colunas]
        if faltando:
            raise ErroAplicacao(
                CodigoErro.CABECALHO_INVALIDO,
                f"{caminho.name} não tem a(s) coluna(s): {', '.join(faltando)}",
            )
        return list(leitor)


def _data(valor: str, campo: str, origem: str) -> date:
    texto = (valor or "").strip()
    try:
        return data_iso(texto)
    except ValueError:
        raise ErroAplicacao(
            CodigoErro.DATA_INVALIDA,
            f"{campo} de {origem} não está em AAAA-MM-DD: {texto!r}",
        ) from None


def _carga(valor: str, colaborador_id: str) -> int:
    texto = (valor or "").strip() or str(CARGA_PADRAO)
    try:
        dias = int(texto)
    except ValueError:
        raise ErroAplicacao(
            CodigoErro.CARGA_INVALIDA,
            f"dias_trabalho_semana de {colaborador_id} não é número: {texto!r}",
        ) from None
    if not 1 <= dias <= 6:
        raise ErroAplicacao(
            CodigoErro.CARGA_INVALIDA,
            f"dias_trabalho_semana de {colaborador_id} fora de 1 a 6: {dias}",
        )
    return dias


def carregar_colaboradores(caminho: Path) -> list[Colaborador]:
    """Lê o cadastro inteiro, incluindo o gerente. Quem filtra é o serviço."""
    colaboradores = []
    for linha in _ler_csv(caminho, COLUNAS_COLABORADOR):
        colaborador_id = (linha["colaborador_id"] or "").strip()
        if not colaborador_id:
            raise ErroAplicacao(
                CodigoErro.COLABORADOR_INVALIDO, f"{caminho.name} tem uma linha sem ID"
            )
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
    for linha in _ler_csv(caminho, ("colaborador_id", "inicio", "fim")):
        colaborador_id = (linha["colaborador_id"] or "").strip()
        inicio = _data(linha["inicio"], "inicio das férias", colaborador_id)
        fim = _data(linha["fim"], "fim das férias", colaborador_id)
        if fim < inicio:
            raise ErroAplicacao(
                CodigoErro.FERIAS_INVALIDA,
                f"as férias de {colaborador_id} terminam antes de começar",
            )
        ferias.append(Ferias(colaborador_id, inicio, fim))
    return ferias


def carregar_feriados(caminho: Path) -> list[Feriado]:
    """Lê o calendário de feriados. A data é validada antes do nome, para a mensagem citar o dia."""
    feriados = []
    for linha in _ler_csv(caminho, ("data", "nome")):
        data = _data(linha["data"], "data do feriado", "feriados.csv")
        nome = (linha["nome"] or "").strip()
        if not nome:
            raise ErroAplicacao(
                CodigoErro.FERIADO_INVALIDO, f"o feriado de {data:%d/%m} está sem nome"
            )
        feriados.append(Feriado(data, nome))
    return feriados


def carregar_preferencias(caminho: Path) -> list[Preferencia]:
    """Lê os pedidos do gerente. Dia desconhecido ou pessoa ausente vira erro com código."""
    preferencias = []
    for linha in _ler_csv(caminho, ("colaborador_id", "dia_semana")):
        colaborador_id = (linha["colaborador_id"] or "").strip()
        codigo = (linha["dia_semana"] or "").strip().lower()
        if not colaborador_id:
            raise ErroAplicacao(
                CodigoErro.PREFERENCIA_INVALIDA, "preferência sem colaborador_id"
            )
        try:
            dia = indice_do_dia(codigo)
        except ValueError:
            raise ErroAplicacao(
                CodigoErro.PREFERENCIA_INVALIDA,
                f"preferência de {colaborador_id} com dia inválido: {codigo!r}",
            ) from None
        preferencias.append(Preferencia(colaborador_id, dia))
    return preferencias


def atualizar_colaborador(caminho: Path, colaborador: Colaborador) -> None:
    """Reescreve a linha do ID, preservando as demais e a anotação do gerente."""
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.reader(arquivo)
        linhas = list(leitor)
    if not linhas:
        raise ErroAplicacao(CodigoErro.CABECALHO_INVALIDO, "colaboradores.csv está vazio")
    cabecalho, corpo = linhas[0], linhas[1:]
    coluna_id = cabecalho.index("colaborador_id")
    substituiu = False
    for indice, linha in enumerate(corpo):
        if linha[coluna_id] != colaborador.id:
            continue
        anotacao = linha[cabecalho.index("anotacao_do_gerente")]
        corpo[indice] = [
            colaborador.id,
            colaborador.nome,
            colaborador.loja_id,
            colaborador.cargo,
            colaborador.admissao.isoformat(),
            colaborador.desligamento.isoformat() if colaborador.desligamento else "",
            anotacao,
            str(colaborador.dias_trabalho_semana),
        ]
        substituiu = True
        break
    if not substituiu:
        raise ErroAplicacao(
            CodigoErro.COLABORADOR_NAO_ENCONTRADO,
            f"não existe colaborador com o ID {colaborador.id}",
            status=404,
        )
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo, lineterminator="\r\n")
        escritor.writerow(cabecalho)
        escritor.writerows(corpo)


def carregar_lojas(caminho: Path) -> dict[str, dict[str, str]]:
    return {
        (linha["loja_id"] or "").strip(): linha
        for linha in _ler_csv(caminho, ("loja_id", "nome"))
    }


def carregar_cobertura(caminho: Path, loja_id: str) -> Cobertura:
    for linha in _ler_csv(caminho, ("loja_id",) + DIAS_SEMANA):
        if (linha["loja_id"] or "").strip() != loja_id:
            continue
        por_dia: dict[str, int] = {}
        for dia in DIAS_SEMANA:
            texto = (linha[dia] or "").strip()
            try:
                por_dia[dia] = int(texto)
            except ValueError:
                raise ErroAplicacao(
                    CodigoErro.COBERTURA_INVALIDA,
                    f"cobertura de {loja_id} em {dia} não é número: {texto!r}",
                ) from None
        return Cobertura(por_dia)
    raise ErroAplicacao(
        CodigoErro.LOJA_SEM_COBERTURA,
        f"não há cobertura mínima para a loja {loja_id}",
        status=404,
    )


def acrescentar_colaborador(caminho: Path, colaborador: Colaborador) -> None:
    """Acrescenta uma linha sem reescrever as existentes."""
    if not caminho.exists():
        raise ErroAplicacao(
            CodigoErro.ARQUIVO_AUSENTE, f"não encontrei {caminho.name} em dados/", status=404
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


# ------------------------------------------------------------------ escala.json


def escala_para_dict(escala: Escala) -> dict:
    """Formato do CONTRATO.md. Mapper explícito: o domínio não se serializa sozinho."""
    return {
        "loja": escala.loja,
        "inicio": escala.periodo.inicio.isoformat(),
        "fim": escala.periodo.fim.isoformat(),
        "trabalham": {
            dia.isoformat(): list(escala.escalados(dia))
            for dia in escala.periodo.dias()
            if escala.escalados(dia)
        },
    }


def carregar_escala(caminho: Path) -> Escala:
    try:
        texto = caminho.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ErroAplicacao(
            CodigoErro.ESCALA_NAO_ENCONTRADA, f"não encontrei {caminho}", status=404
        ) from None
    try:
        bruto = json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ErroAplicacao(
            CodigoErro.ESCALA_INVALIDA,
            f"{caminho.name} não é JSON válido: {erro.msg} (linha {erro.lineno})",
            status=400,
        ) from None
    return escala_de_dict(bruto, caminho.name)


def salvar_escala(caminho: Path, escala: Escala) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        json.dumps(escala_para_dict(escala), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def escala_de_dict(bruto: Any, origem: str) -> Escala:
    """Lê o formato do CONTRATO.md, tolerando o que o contrato manda tolerar.

    Data fora do período ou valor sem lista viram dia sem ninguém; chave de data
    inválida é ignorada.
    """
    if not isinstance(bruto, dict):
        raise ErroAplicacao(
            CodigoErro.ESCALA_INVALIDA, f"{origem} precisa ser um objeto JSON", status=400
        )
    loja = bruto.get("loja")
    if not isinstance(loja, str) or not loja.strip():
        raise ErroAplicacao(
            CodigoErro.ESCALA_INVALIDA, f"{origem} não tem o campo 'loja'", status=400
        )
    inicio = _campo_data(bruto, "inicio", origem)
    fim = _campo_data(bruto, "fim", origem)
    if fim < inicio:
        raise ErroAplicacao(
            CodigoErro.ESCALA_INVALIDA, f"{origem}: 'fim' é anterior a 'inicio'", status=400
        )
    trabalham_bruto = bruto.get("trabalham", {})
    if not isinstance(trabalham_bruto, dict):
        raise ErroAplicacao(
            CodigoErro.ESCALA_INVALIDA,
            f"{origem}: 'trabalham' precisa ser um objeto",
            status=400,
        )
    trabalham: dict[date, tuple[str, ...]] = {}
    for chave, valor in trabalham_bruto.items():
        dia = _chave_data(chave)
        if dia is None or not isinstance(valor, list):
            continue
        ids = tuple(str(item) for item in valor)
        if ids:
            trabalham[dia] = ids
    return Escala(
        loja=loja.strip(),
        periodo=Periodo(inicio=inicio, fim=fim),
        trabalham=trabalham,
    )


def _campo_data(bruto: dict, campo: str, origem: str) -> date:
    valor = bruto.get(campo)
    if not isinstance(valor, str):
        raise ErroAplicacao(
            CodigoErro.ESCALA_INVALIDA, f"{origem} não tem o campo '{campo}'", status=400
        )
    try:
        return data_iso(valor.strip())
    except ValueError:
        raise ErroAplicacao(
            CodigoErro.ESCALA_INVALIDA,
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
