"""Gerador determinístico de escala. Puro: sem I/O, sem relógio e sem aleatoriedade.

A escala produzida não é declarada válida por este módulo: quem aprova é ``verificar()``
(ADR-002). Aqui só existe busca, e a busca pode falhar com motivo.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from .modelo import Cobertura, Colaborador, Disponibilidade, Escala, Feriados, Periodo
from .preferencias import Preferencia

SOLVER_SEM_SOLUCAO = "SOLVER_SEM_SOLUCAO"
ORCAMENTO_PADRAO = 20_000  # ~4 s nesta máquina: cabe na NFR-003 (10 s)
DIAS_NA_SEMANA = 7
MAXIMO_SEGUIDOS = 5

Opcao = tuple[tuple[bool, ...], tuple[int | None, ...]]


@dataclass(frozen=True)
class Falha:
    codigo: str
    detalhe: str


class _OrcamentoEsgotado(Exception):
    """Sinal interno de término. Não sai do módulo."""


def capacidade_folga(
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
    feriados: Feriados,
    periodo: Periodo,
) -> dict[date, int]:
    """Quantas folgas o dia aceita sem furar a cobertura. Feriado não entra na conta (PS9)."""
    capacidade = {}
    for dia in periodo.dias():
        if dia in feriados:
            continue
        capacidade[dia] = disponibilidade.disponiveis_no_dia(dia) - cobertura.minimo(dia)
    return capacidade


def atribuir_domingos_de_folga(
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
    feriados: Feriados,
    periodo: Periodo,
) -> dict[str, date] | Falha:
    """Pré-atribui um domingo de folga para quem precisa (regra 3), fora da busca."""
    domingos = periodo.domingos()
    if not domingos:
        return {}
    abertos = [domingo for domingo in domingos if domingo not in feriados]
    if len(abertos) < len(domingos):
        # Algum domingo é feriado: ninguém trabalha nele, então a regra 3 já vale para todos (E12).
        return {}
    capacidade = {
        domingo: disponibilidade.disponiveis_no_dia(domingo) - cobertura.minimo(domingo)
        for domingo in abertos
    }
    usado = {domingo: 0 for domingo in abertos}
    atribuido: dict[str, date] = {}
    for colaborador in sorted(quadro, key=lambda pessoa: pessoa.id):
        if colaborador.eh_gerente:
            continue
        if not all(disponibilidade.disponivel(colaborador.id, domingo) for domingo in abertos):
            continue  # já tem domingo em que não trabalha
        vagas = [domingo for domingo in abertos if usado[domingo] < capacidade[domingo]]
        if not vagas:
            return Falha(
                SOLVER_SEM_SOLUCAO,
                f"sem vaga de domingo para {colaborador.id} "
                f"(tentados: {', '.join(f'{domingo:%d/%m}' for domingo in abertos)})",
            )
        escolhido = min(vagas, key=lambda domingo: (usado[domingo], domingo))
        atribuido[colaborador.id] = escolhido
        usado[escolhido] += 1
    return atribuido


def _tabela_de_sequencia(trabalha: tuple[bool, ...]) -> tuple[int | None, ...]:
    """Para cada arraste possível (0..5), a sequência ao fim da semana ou ``None`` se estoura."""
    tabela = []
    for arraste in range(MAXIMO_SEGUIDOS + 1):
        sequencia, valido = arraste, True
        for indice in range(DIAS_NA_SEMANA):
            if not trabalha[indice]:
                sequencia = 0
                continue
            sequencia += 1
            if sequencia > MAXIMO_SEGUIDOS:
                valido = False
                break
        tabela.append(sequencia if valido else None)
    return tuple(tabela)


def _opcoes_da_pessoa(
    semana: Sequence[date],
    abertos: Sequence[int],
    pessoa: Colaborador,
    disponibilidade: Disponibilidade,
    preferidas: Mapping[str, int],
    domingos: Mapping[str, date],
    capacidade: Mapping[date, int],
) -> tuple[list[Opcao], int]:
    """Opções de folga da pessoa na semana e quantas folgas ela coloca em dias disponíveis."""
    candidatos = [
        indice for indice in abertos if disponibilidade.disponivel(pessoa.id, semana[indice])
    ]
    alvo = min(pessoa.dias_trabalho_semana, len(abertos), len(candidatos))
    folgas_permitidas = len(candidatos) - alvo

    forcadas = set()
    preferida = preferidas.get(pessoa.id)
    if preferida is not None and preferida in candidatos:
        forcadas.add(preferida)
    domingo = domingos.get(pessoa.id)
    if domingo is not None and domingo in semana:
        indice_domingo = semana.index(domingo)
        if indice_domingo in candidatos:
            forcadas.add(indice_domingo)

    livres = [indice for indice in candidatos if indice not in forcadas]
    restantes = folgas_permitidas - len(forcadas)
    if restantes < 0:
        return [], folgas_permitidas

    opcoes: list[Opcao] = []
    for escolha in itertools.combinations(livres, restantes):
        folgas = forcadas | set(escolha)
        trabalha = tuple(
            indice in candidatos and indice not in folgas for indice in range(DIAS_NA_SEMANA)
        )
        opcoes.append((trabalha, _tabela_de_sequencia(trabalha)))

    # Folgas nos dias com mais capacidade primeiro: preserva os dias apertados.
    opcoes.sort(
        key=lambda opcao: -sum(
            capacidade.get(semana[indice], 0)
            for indice in range(DIAS_NA_SEMANA)
            if not opcao[0][indice]
        )
    )
    return opcoes, folgas_permitidas


def gerar_escala(
    loja: str,
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
    feriados: Feriados,
    preferencias: Sequence[Preferencia],
    periodo: Periodo,
    orcamento: int = ORCAMENTO_PADRAO,
) -> Escala | Falha:
    """Monta uma escala que atende as regras e as preferências, ou falha com o motivo."""
    pessoas = sorted((pessoa for pessoa in quadro if not pessoa.eh_gerente), key=lambda p: p.id)
    domingos = atribuir_domingos_de_folga(pessoas, disponibilidade, cobertura, feriados, periodo)
    if isinstance(domingos, Falha):
        return domingos

    semanas = [semana for semana in periodo.semanas() if periodo.contem_semana_inteira(semana)]
    if not semanas:
        return Falha(SOLVER_SEM_SOLUCAO, "o período não contém uma semana completa")

    capacidade = capacidade_folga(disponibilidade, cobertura, feriados, periodo)
    preferidas = {preferencia.colaborador_id: preferencia.dia_semana for preferencia in preferencias}
    minimos = {dia: cobertura.minimo(dia) for dia in periodo.dias() if dia not in feriados}

    variaveis: list[tuple[int, Colaborador]] = []
    opcoes: dict[tuple[int, str], list[Opcao]] = {}
    folgas_por_pessoa: dict[tuple[int, str], int] = {}
    for indice_semana, semana in enumerate(semanas):
        abertos = [i for i, dia in enumerate(semana) if dia not in feriados]
        candidatos = []
        for pessoa in pessoas:
            lista, folgas = _opcoes_da_pessoa(
                semana, abertos, pessoa, disponibilidade, preferidas, domingos, capacidade
            )
            if not lista:
                return Falha(
                    SOLVER_SEM_SOLUCAO,
                    f"semana de {semana[0]:%d/%m}: {pessoa.id} não tem nenhuma folga possível",
                )
            opcoes[(indice_semana, pessoa.id)] = lista
            folgas_por_pessoa[(indice_semana, pessoa.id)] = folgas
            candidatos.append((len(lista), pessoa.id, pessoa))
        candidatos.sort()
        for _, _, pessoa in candidatos:
            variaveis.append((indice_semana, pessoa))

    # Quem ainda pode trabalhar em cada dia, olhando para frente dentro da mesma semana.
    capazes: list[tuple[int, ...]] = [()] * len(variaveis)
    semana_corrente, acumulado = None, [0] * DIAS_NA_SEMANA
    for indice in range(len(variaveis) - 1, -1, -1):
        indice_semana, pessoa = variaveis[indice]
        if indice_semana != semana_corrente:
            semana_corrente, acumulado = indice_semana, [0] * DIAS_NA_SEMANA
        capazes[indice] = tuple(acumulado)
        for posicao, dia in enumerate(semanas[indice_semana]):
            if dia not in feriados and disponibilidade.disponivel(pessoa.id, dia):
                acumulado[posicao] += 1

    # Folgas ainda a colocar por semana, em sufixo.
    faltam = [0] * (len(variaveis) + 1)
    for indice in range(len(variaveis) - 1, -1, -1):
        indice_semana, pessoa = variaveis[indice]
        mesma_semana = indice + 1 < len(variaveis) and variaveis[indice + 1][0] == indice_semana
        faltam[indice] = folgas_por_pessoa[(indice_semana, pessoa.id)] + (
            faltam[indice + 1] if mesma_semana else 0
        )

    escalados = {dia: 0 for dia in periodo.dias()}
    folgas = {dia: 0 for dia in periodo.dias()}
    restante_semana = {
        indice: sum(capacidade.get(dia, 0) for dia in semana) for indice, semana in enumerate(semanas)
    }
    sequencia = {pessoa.id: 0 for pessoa in pessoas}
    escolha: list[int | None] = [None] * len(variaveis)
    nos = 0
    # No início de uma semana, o único estado que influencia o resto da busca é o vetor de
    # sequências. Guardar os que já falharam evita reexplorar o mesmo beco.
    falhas: set[tuple[int, tuple[int, ...]]] = set()
    progresso = 0

    def buscar(indice: int) -> bool:
        nonlocal nos, progresso
        nos += 1
        if indice > progresso:
            progresso = indice
        if nos > orcamento:
            raise _OrcamentoEsgotado
        if indice == len(variaveis):
            return True
        indice_da_vez = variaveis[indice][0]
        primeiro_da_semana = indice == 0 or variaveis[indice - 1][0] != indice_da_vez
        chave = (
            indice_da_vez,
            tuple(sequencia[pessoa.id] for pessoa in pessoas),
        ) if primeiro_da_semana else None
        if chave is not None and chave in falhas:
            return False
        indice_semana, pessoa = variaveis[indice]
        semana = semanas[indice_semana]
        mesma_semana = indice + 1 < len(variaveis) and variaveis[indice + 1][0] == indice_semana
        falta_depois = faltam[indice + 1] if mesma_semana else 0
        arraste = sequencia[pessoa.id]
        capazes_daqui = capazes[indice]

        for posicao, (trabalha, tabela) in enumerate(opcoes[(indice_semana, pessoa.id)]):
            nova_sequencia = tabela[arraste]
            if nova_sequencia is None:
                continue

            ok = True
            for dia_indice, dia in enumerate(semana):
                if dia in feriados or not disponibilidade.disponivel(pessoa.id, dia):
                    continue
                if trabalha[dia_indice]:
                    escalados[dia] += 1
                else:
                    folgas[dia] += 1
                    restante_semana[indice_semana] -= 1
                    if folgas[dia] > capacidade[dia]:
                        ok = False
            # L3: a folga que sobra precisa absorver a folga que falta.
            if ok and restante_semana[indice_semana] < falta_depois:
                ok = False
            if ok:
                for dia_indice, dia in enumerate(semana):
                    if dia in feriados or not disponibilidade.disponivel(pessoa.id, dia):
                        continue
                    if escalados[dia] + capazes_daqui[dia_indice] < minimos[dia]:
                        ok = False
                        break
            if ok:
                anterior = sequencia[pessoa.id]
                sequencia[pessoa.id] = nova_sequencia
                escolha[indice] = posicao
                if buscar(indice + 1):
                    return True
                escolha[indice] = None
                sequencia[pessoa.id] = anterior

            for dia_indice, dia in enumerate(semana):
                if dia in feriados or not disponibilidade.disponivel(pessoa.id, dia):
                    continue
                if trabalha[dia_indice]:
                    escalados[dia] -= 1
                else:
                    folgas[dia] -= 1
                    restante_semana[indice_semana] += 1
        if chave is not None:
            falhas.add(chave)
        return False

    try:
        achou = buscar(0)
    except _OrcamentoEsgotado:
        travou = variaveis[progresso][0] if progresso < len(variaveis) else len(semanas) - 1
        return Falha(
            SOLVER_SEM_SOLUCAO,
            f"semana de {semanas[travou][0]:%d/%m}: orçamento de {orcamento} nós esgotado",
        )
    if not achou:
        return Falha(
            SOLVER_SEM_SOLUCAO,
            f"semana de {semanas[-1][0]:%d/%m}: nenhuma combinação de folgas fecha a cobertura",
        )

    trabalham: dict[date, list[str]] = {}
    for indice, posicao in enumerate(escolha):
        indice_semana, pessoa = variaveis[indice]
        if posicao is None:
            continue
        trabalha = opcoes[(indice_semana, pessoa.id)][posicao][0]
        for dia_indice, dia in enumerate(semanas[indice_semana]):
            if trabalha[dia_indice]:
                trabalham.setdefault(dia, []).append(pessoa.id)

    return Escala(
        loja=loja,
        periodo=periodo,
        trabalham={dia: tuple(sorted(ids)) for dia, ids in sorted(trabalham.items())},
    )
