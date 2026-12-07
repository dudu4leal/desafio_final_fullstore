"""Casos de uso. Orquestra os dados (I/O) e o domínio (regras); não tem regra própria."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .dados import (
    acrescentar_colaborador,
    atualizar_colaborador,
    carregar_cobertura,
    carregar_colaboradores,
    carregar_escala,
    carregar_feriados,
    carregar_preferencias,
    carregar_ferias,
    carregar_lojas,
    salvar_escala,
)
from .dominio.gerador import ORCAMENTO_PADRAO, Falha, gerar_escala
from .dominio.modelo import Colaborador, Disponibilidade, Escala, Feriados, Periodo, Ponto
from .dominio.preferencias import preferencias_atendidas
from .dominio.regras import verificar
from .erros import CodigoErro, ErroAplicacao
from .validacao import colaborador_do_pedido

# Período do desafio: 01/03/2027 (segunda) a 28/03/2027 (domingo), quatro semanas.
PERIODO = Periodo(inicio=date(2027, 3, 1), fim=date(2027, 3, 28))


@dataclass(frozen=True)
class Caminhos:
    """Um só lugar decide onde ficam os dados e a saída."""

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

    @property
    def feriados(self) -> Path:
        return self.dados / "feriados.csv"

    @property
    def preferencias(self) -> Path:
        return self.dados / "preferencias.csv"


def listar_colaboradores(caminhos: Caminhos) -> list[Colaborador]:
    """Quadro da loja, sem o gerente e ordenado por ID, para a resposta ser estável."""
    return quadro(carregar_colaboradores(caminhos.colaboradores))


def quadro(todos: list[Colaborador]) -> list[Colaborador]:
    return sorted((c for c in todos if not c.eh_gerente), key=lambda c: c.id)


def cadastrar_colaborador(caminhos: Caminhos, pedido: object) -> Colaborador:
    """Acrescenta uma linha em ``dados/colaboradores.csv``."""
    todos = carregar_colaboradores(caminhos.colaboradores)
    novo = colaborador_do_pedido(pedido, _loja_unica(caminhos))
    if any(existente.id == novo.id for existente in todos):
        raise ErroAplicacao(
            CodigoErro.ID_REPETIDO, f"já existe um colaborador com o ID {novo.id}"
        )
    acrescentar_colaborador(caminhos.colaboradores, novo)
    return novo


def carregar_escala_da_loja(caminhos: Caminhos, caminho: Path | None = None) -> Escala:
    return carregar_escala(caminho if caminho is not None else caminhos.escala)


def salvar_escala_da_loja(caminhos: Caminhos, escala: Escala) -> Escala:
    salvar_escala(caminhos.escala, escala)
    return escala


def sugerir_escala(caminhos: Caminhos, orcamento: int = ORCAMENTO_PADRAO) -> Escala:
    """Gera uma proposta e só a devolve se ela passar no verificador e nas preferências."""
    loja_id = _loja_unica(caminhos)
    todos = carregar_colaboradores(caminhos.colaboradores)
    disponibilidade = Disponibilidade(todos, carregar_ferias(caminhos.ferias))
    cobertura = carregar_cobertura(caminhos.cobertura, loja_id)
    feriados = Feriados(carregar_feriados(caminhos.feriados))
    preferencias = carregar_preferencias(caminhos.preferencias)

    proposta = gerar_escala(
        loja_id, todos, disponibilidade, cobertura, feriados, preferencias, PERIODO, orcamento
    )
    if isinstance(proposta, Falha):
        raise ErroAplicacao(CodigoErro.SOLVER_SEM_SOLUCAO, proposta.detalhe, status=409)

    problemas = [ponto.mensagem for ponto in verificar(proposta, todos, disponibilidade, cobertura, feriados)]
    problemas += preferencias_atendidas(proposta, preferencias)
    if problemas:
        raise ErroAplicacao(
            CodigoErro.SOLVER_SEM_SOLUCAO, f"proposta reprovada: {problemas[0]}", status=409
        )
    return proposta


def alterar_colaborador(caminhos: Caminhos, colaborador_id: str, pedido: object) -> Colaborador:
    """Altera ou desliga um colaborador existente, mantendo o ID da rota."""
    todos = carregar_colaboradores(caminhos.colaboradores)
    atual = next((pessoa for pessoa in todos if pessoa.id == colaborador_id), None)
    if atual is None:
        raise ErroAplicacao(
            CodigoErro.COLABORADOR_NAO_ENCONTRADO,
            f"não existe colaborador com o ID {colaborador_id}",
            status=404,
        )
    if isinstance(pedido, dict) and pedido.get("id") not in (None, colaborador_id):
        raise ErroAplicacao(
            CodigoErro.PEDIDO_INVALIDO, "o corpo não pode trocar o ID da rota"
        )
    corpo = dict(pedido) if isinstance(pedido, dict) else pedido
    if isinstance(corpo, dict):
        corpo["id"] = colaborador_id
    novo = colaborador_do_pedido(corpo, atual.loja_id)
    atualizar_colaborador(caminhos.colaboradores, novo)
    return novo


def verificar_escala(caminhos: Caminhos, escala: Escala) -> list[Ponto]:
    """Aplica as regras do briefing a uma escala."""
    if escala.loja not in carregar_lojas(caminhos.lojas):
        raise ErroAplicacao(
            CodigoErro.LOJA_DESCONHECIDA,
            f"a loja {escala.loja} não está em dados/lojas.csv",
            status=404,
        )
    todos = carregar_colaboradores(caminhos.colaboradores)
    disponibilidade = Disponibilidade(todos, carregar_ferias(caminhos.ferias))
    cobertura = carregar_cobertura(caminhos.cobertura, escala.loja)
    feriados = Feriados(carregar_feriados(caminhos.feriados))
    return verificar(escala, todos, disponibilidade, cobertura, feriados)


def contexto(caminhos: Caminhos) -> dict:
    """O que a tela precisa para desenhar a grade vazia, sem repetir constantes no front."""
    lojas = carregar_lojas(caminhos.lojas)
    if len(lojas) != 1:
        raise ErroAplicacao(
            CodigoErro.LOJA_AMBIGUA,
            f"lojas.csv trouxe {len(lojas)} lojas e a tela espera uma",
        )
    (loja_id, loja), = lojas.items()
    cobertura = carregar_cobertura(caminhos.cobertura, loja_id)
    return {
        "loja": {"id": loja_id, "nome": (loja.get("nome") or "").strip()},
        "periodo": {
            "inicio": PERIODO.inicio.isoformat(),
            "fim": PERIODO.fim.isoformat(),
        },
        "cobertura": dict(cobertura.por_dia_semana),
        "feriados": [
            {"data": feriado.data.isoformat(), "nome": feriado.nome}
            for feriado in carregar_feriados(caminhos.feriados)
        ],
    }


def _loja_unica(caminhos: Caminhos) -> str:
    lojas = carregar_lojas(caminhos.lojas)
    if len(lojas) != 1:
        raise ErroAplicacao(
            CodigoErro.LOJA_AMBIGUA,
            "informe loja_id: dados/lojas.csv tem mais de uma loja",
        )
    return next(iter(lojas))
