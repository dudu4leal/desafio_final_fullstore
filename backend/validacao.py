"""Traduz o pedido de cadastro em ``Colaborador``, com erro 422 quando não dá.

Validação de entrada mora aqui, não no domínio e não no servidor: o domínio não
conhece JSON e o servidor não conhece campo obrigatório.
"""

from __future__ import annotations

from datetime import date

from .dominio.modelo import Colaborador, data_iso
from .erros import CodigoErro, ErroAplicacao

CARGA_PADRAO = 5


def colaborador_do_pedido(dados: object, loja_padrao: str) -> Colaborador:
    if not isinstance(dados, dict):
        raise ErroAplicacao(
            CodigoErro.PEDIDO_INVALIDO, "o corpo precisa ser um objeto JSON", status=400
        )
    admissao = _data(dados, "data_admissao", obrigatoria=True)
    desligamento = _data(dados, "data_desligamento", obrigatoria=False)
    if desligamento is not None and admissao is not None and desligamento < admissao:
        raise ErroAplicacao(
            CodigoErro.DATA_INVALIDA,
            "data_desligamento não pode ser anterior à data_admissao",
        )
    return Colaborador(
        id=_texto(dados, "id"),
        nome=_texto(dados, "nome"),
        loja_id=_texto_opcional(dados, "loja_id") or loja_padrao,
        cargo=_texto(dados, "cargo"),
        admissao=admissao,
        desligamento=desligamento,
        dias_trabalho_semana=_carga(dados.get("dias_trabalho_semana")),
    )


def _texto_opcional(dados: dict, campo: str) -> str:
    valor = dados.get(campo)
    return valor.strip() if isinstance(valor, str) else ""


def _texto(dados: dict, campo: str) -> str:
    texto = _texto_opcional(dados, campo)
    if not texto:
        raise ErroAplicacao(CodigoErro.CAMPO_OBRIGATORIO, f"o campo '{campo}' é obrigatório")
    return texto


def _data(dados: dict, campo: str, *, obrigatoria: bool) -> date | None:
    texto = _texto_opcional(dados, campo)
    if not texto:
        if obrigatoria:
            raise ErroAplicacao(
                CodigoErro.CAMPO_OBRIGATORIO, f"o campo '{campo}' é obrigatório"
            )
        return None
    try:
        return data_iso(texto)
    except ValueError:
        raise ErroAplicacao(
            CodigoErro.DATA_INVALIDA, f"'{campo}' não está em AAAA-MM-DD: {texto!r}"
        ) from None


def _carga(valor: object) -> int:
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return CARGA_PADRAO
    if isinstance(valor, bool):
        # `int(True)` é 1: sem esta guarda, um booleano viraria carga de 1 dia.
        raise ErroAplicacao(
            CodigoErro.CARGA_INVALIDA, f"dias_trabalho_semana não é número: {valor!r}"
        )
    try:
        dias = int(valor)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ErroAplicacao(
            CodigoErro.CARGA_INVALIDA, f"dias_trabalho_semana não é número: {valor!r}"
        ) from None
    if not 1 <= dias <= 6:
        raise ErroAplicacao(
            CodigoErro.CARGA_INVALIDA, f"dias_trabalho_semana fora de 1 a 6: {dias}"
        )
    return dias
