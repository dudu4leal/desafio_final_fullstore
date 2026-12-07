"""Casos de uso: listar, cadastrar, salvar, carregar e verificar (spec 1, FR-01 a FR-05)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from ..dominio.disponibilidade import Disponibilidade
from ..dominio.erros import ErroAplicacao
from ..dominio.modelo import Colaborador, Escala, Ponto, data_iso
from ..dominio.verificador import verificar
from ..infra.dados_csv import (
    acrescentar_colaborador,
    carregar_cobertura,
    carregar_colaboradores,
    carregar_ferias,
    carregar_lojas,
)
from ..infra.escala_json import carregar_escala, escala_de_dict, salvar_escala

# Período do desafio: 01/03/2027 (segunda) a 28/03/2027 (domingo), quatro semanas.
PERIODO_INICIO = date(2027, 3, 1)
PERIODO_FIM = date(2027, 3, 28)

CARGA_PADRAO = 5


@dataclass(frozen=True)
class Caminhos:
    """Onde ficam os dados e a saída. Um só lugar decide os caminhos."""

    raiz: Path

    @property
    def dados(self) -> Path:
        return self.raiz / "dados"

    @property
    def saida(self) -> Path:
        return self.raiz / "saida"

    @property
    def frontend(self) -> Path:
        return self.raiz / "frontend"

    @property
    def escala(self) -> Path:
        return self.saida / "escala.json"

    @property
    def colaboradores(self) -> Path:
        return self.dados / "colaboradores.csv"

    @property
    def ferias(self) -> Path:
        return self.dados / "ferias.csv"

    @property
    def lojas(self) -> Path:
        return self.dados / "lojas.csv"

    @property
    def cobertura(self) -> Path:
        return self.dados / "cobertura_minima.csv"


def listar_colaboradores(caminhos: Caminhos) -> list[Colaborador]:
    """Quadro da loja, sem o gerente. Ordenado por ID para a resposta ser estável."""
    todos = carregar_colaboradores(caminhos.colaboradores)
    return sorted((c for c in todos if not c.eh_gerente), key=lambda c: c.id)


def cadastrar_colaborador(caminhos: Caminhos, dados: dict) -> Colaborador:
    """Acrescenta uma linha em ``dados/colaboradores.csv`` (spec 1, P5 e FR-02)."""
    if not isinstance(dados, dict):
        raise ErroAplicacao("PEDIDO_INVALIDO", "o corpo precisa ser um objeto JSON", status=400)
    existentes = carregar_colaboradores(caminhos.colaboradores)
    novo = _colaborador_do_pedido(dados, caminhos)
    if any(existente.id == novo.id for existente in existentes):
        raise ErroAplicacao(
            "ID_REPETIDO", f"já existe um colaborador com o ID {novo.id}", status=422
        )
    acrescentar_colaborador(caminhos.colaboradores, novo)
    return novo


def salvar_escala_da_loja(caminhos: Caminhos, escala: Escala) -> Escala:
    salvar_escala(caminhos.escala, escala)
    return escala


def carregar_escala_da_loja(caminhos: Caminhos, caminho: Path | None = None) -> Escala:
    return carregar_escala(caminho if caminho is not None else caminhos.escala)


def escala_do_pedido(caminhos: Caminhos, dados: dict) -> Escala:
    return escala_de_dict(dados, "corpo do pedido")


def verificar_escala(caminhos: Caminhos, escala: Escala) -> list[Ponto]:
    """Aplica as regras do briefing sobre uma escala (spec 1, D1)."""
    if escala.loja not in carregar_lojas(caminhos.lojas):
        raise ErroAplicacao(
            "LOJA_DESCONHECIDA",
            f"a loja {escala.loja} não está em dados/lojas.csv",
            status=404,
        )
    todos = carregar_colaboradores(caminhos.colaboradores)
    cobertura = carregar_cobertura(caminhos.cobertura, escala.loja)
    disponibilidade = Disponibilidade(todos, carregar_ferias(caminhos.ferias))
    return verificar(escala, todos, disponibilidade, cobertura)


def loja_e_periodo(caminhos: Caminhos) -> dict:
    """Contexto que a tela precisa para desenhar a grade vazia, sem duplicar constantes."""
    lojas = carregar_lojas(caminhos.lojas)
    if len(lojas) != 1:
        raise ErroAplicacao(
            "LOJA_AMBIGUA",
            "este desafio tem uma loja só; lojas.csv trouxe "
            f"{len(lojas)} e a tela não sabe qual escolher",
        )
    (loja_id, loja), = lojas.items()
    cobertura = carregar_cobertura(caminhos.cobertura, loja_id)
    return {
        "loja": {"id": loja_id, "nome": (loja.get("nome") or "").strip()},
        "periodo": {
            "inicio": PERIODO_INICIO.isoformat(),
            "fim": PERIODO_FIM.isoformat(),
        },
        "cobertura": dict(cobertura.por_dia_semana),
    }


def _colaborador_do_pedido(dados: dict, caminhos: Caminhos) -> Colaborador:
    admissao = _data(dados, "data_admissao", obrigatoria=True)
    desligamento = _data(dados, "data_desligamento", obrigatoria=False)
    if desligamento is not None and desligamento < admissao:
        raise ErroAplicacao(
            "DATA_INVALIDA", "data_desligamento não pode ser anterior à data_admissao"
        )
    return Colaborador(
        id=_texto(dados, "id"),
        nome=_texto(dados, "nome"),
        loja_id=_texto_opcional(dados, "loja_id") or _loja_unica(caminhos),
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
        raise ErroAplicacao("CAMPO_OBRIGATORIO", f"o campo '{campo}' é obrigatório")
    return texto


def _data(dados: dict, campo: str, *, obrigatoria: bool) -> date | None:
    texto = _texto_opcional(dados, campo)
    if not texto:
        if obrigatoria:
            raise ErroAplicacao("CAMPO_OBRIGATORIO", f"o campo '{campo}' é obrigatório")
        return None
    try:
        return data_iso(texto)
    except ValueError:
        raise ErroAplicacao(
            "DATA_INVALIDA", f"'{campo}' não está em AAAA-MM-DD: {texto!r}"
        ) from None


def _carga(valor) -> int:
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return CARGA_PADRAO
    try:
        dias = int(valor)
    except (TypeError, ValueError):
        raise ErroAplicacao(
            "CARGA_INVALIDA", f"dias_trabalho_semana não é número: {valor!r}"
        ) from None
    if not 1 <= dias <= 6:
        raise ErroAplicacao(
            "CARGA_INVALIDA", f"dias_trabalho_semana fora de 1 a 6: {dias}"
        )
    return dias


def _loja_unica(caminhos: Caminhos) -> str:
    lojas = carregar_lojas(caminhos.lojas)
    if len(lojas) != 1:
        raise ErroAplicacao(
            "LOJA_OBRIGATORIA", "informe loja_id: dados/lojas.csv tem mais de uma loja"
        )
    return next(iter(lojas))
