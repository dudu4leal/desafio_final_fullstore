"""Gerador determinístico de escala. Puro: sem I/O, sem relógio e sem aleatoriedade.

A escala produzida não é declarada válida por este módulo: quem aprova é ``verificar()``
(ADR-002). Aqui só existe busca, e a busca pode falhar com motivo.

O mecanismo é: alvos por pessoa/semana, domingo de folga atribuído pela maior vaga, cota de
trabalho por dia e atribuição com cotas exatas.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date

from .modelo import Cobertura, Colaborador, Disponibilidade, Escala, Feriados, Periodo
from .preferencias import Preferencia

SOLVER_SEM_SOLUCAO = "SOLVER_SEM_SOLUCAO"
ORCAMENTO_PADRAO = 20_000
DIAS_NA_SEMANA = 7
MAXIMO_SEGUIDOS = 5

Opcao = tuple[tuple[bool, ...], tuple[int | None, ...]]


@dataclass(frozen=True)
class Falha:
    codigo: str
    detalhe: str


class _OrcamentoEsgotado(Exception):
    """Sinal interno de término. Não sai do módulo."""


@dataclass
class _Contagem:
    """Orçamento de nós compartilhado pelas semanas, com a medição de cada uma.

    ``nos``, ``estados`` e ``acertos`` têm uma entrada por índice de semana: são o que
    mostra se a memoização de falhas basta e o que o diagnóstico informa quando o
    orçamento acaba.
    """

    orcamento: int
    total: int = 0
    estourou_em: int | None = None
    motivo: Falha | None = None
    nos: dict[int, int] = field(default_factory=dict)
    estados: dict[int, int] = field(default_factory=dict)
    acertos: dict[int, int] = field(default_factory=dict)

    def anotar(self, falha: Falha) -> None:
        """Guarda o primeiro motivo concreto de falha (C3: mensagem genérica não serve)."""
        if self.motivo is None:
            self.motivo = falha

    def gastar(self, indice_semana: int) -> None:
        """Conta um nó visitado e estoura quando o orçamento acaba."""
        self.total += 1
        self.nos[indice_semana] = self.nos.get(indice_semana, 0) + 1
        if self.total > self.orcamento:
            self.estourou_em = indice_semana
            raise _OrcamentoEsgotado

    def estado(self, indice_semana: int) -> None:
        self.estados[indice_semana] = self.estados.get(indice_semana, 0) + 1

    def acerto(self, indice_semana: int) -> None:
        self.acertos[indice_semana] = self.acertos.get(indice_semana, 0) + 1

    def resumo(self, semanas: Sequence[Sequence[date]]) -> str:
        return "; ".join(
            f"{semana[0]:%d/%m}: {self.nos.get(indice, 0)} nós, "
            f"{self.estados.get(indice, 0)} estados, {self.acertos.get(indice, 0)} acertos"
            for indice, semana in enumerate(semanas)
        )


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


def _folgas_da_semana(
    colaborador: Colaborador,
    semana: Sequence[date],
    feriados: Feriados,
    disponibilidade: Disponibilidade,
) -> int:
    """Quantas folgas a pessoa pode tirar na semana, contando só dias abertos e disponíveis."""
    abertos = [dia for dia in semana if dia not in feriados]
    candidatos = [dia for dia in abertos if disponibilidade.disponivel(colaborador.id, dia)]
    alvo = min(colaborador.dias_trabalho_semana, len(abertos), len(candidatos))
    return len(candidatos) - alvo


def atribuir_domingos_de_folga(
    quadro: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
    feriados: Feriados,
    periodo: Periodo,
    rotacao: int = 0,
) -> dict[str, date] | Falha:
    """Pré-atribui um domingo de folga para quem precisa (regra 3), fora da busca.

    ``rotacao`` desloca a ordem das pessoas, gerando uma atribuição diferente e igualmente
    determinística. O chamador tenta algumas até uma delas fechar o período.

    Escolhe o domingo com mais vaga, e só aceita um domingo em que a pessoa tenha pelo menos
    uma folga disponível naquela semana — senão a semana ficaria impossível de cumprir.
    """
    domingos = periodo.domingos()
    if not domingos:
        return {}
    abertos = [domingo for domingo in domingos if domingo not in feriados]
    if len(abertos) < len(domingos):
        # Algum domingo é feriado: ninguém trabalha nele, então a regra 3 já vale para todos (E12).
        return {}
    semanas = [semana for semana in periodo.semanas() if periodo.contem_semana_inteira(semana)]
    capacidade = capacidade_folga(disponibilidade, cobertura, feriados, periodo)
    usado = {domingo: 0 for domingo in abertos}
    atribuido: dict[str, date] = {}

    candidatos_a_atribuir = sorted(quadro, key=lambda pessoa: pessoa.id)
    if candidatos_a_atribuir and rotacao:
        corte = rotacao % len(candidatos_a_atribuir)
        candidatos_a_atribuir = (
            candidatos_a_atribuir[corte:] + candidatos_a_atribuir[:corte]
        )
    for colaborador in candidatos_a_atribuir:
        if colaborador.eh_gerente:
            continue
        if not all(disponibilidade.disponivel(colaborador.id, domingo) for domingo in abertos):
            continue  # já tem domingo em que não trabalha
        candidatos = []
        for domingo in abertos:
            semana = next((semana for semana in semanas if domingo in semana), None)
            if semana is None:
                continue
            if _folgas_da_semana(colaborador, semana, feriados, disponibilidade) < 1:
                continue
            if capacidade[domingo] - usado[domingo] > 0:
                candidatos.append(domingo)
        if not candidatos:
            return Falha(
                SOLVER_SEM_SOLUCAO,
                f"sem domingo viável para {colaborador.id} "
                f"(tentados: {', '.join(f'{domingo:%d/%m}' for domingo in abertos)})",
            )
        escolhido = max(
            candidatos,
            key=lambda domingo: (capacidade[domingo] - usado[domingo], -domingo.toordinal()),
        )
        atribuido[colaborador.id] = escolhido
        usado[escolhido] += 1
    return atribuido


def _maximo_de_dias(livres: Sequence[int], arraste: int) -> int:
    """Quantos dias a pessoa pode trabalhar na semana sem passar de 5 seguidos.

    Considera o arraste da semana anterior. Dias fora de ``livres`` não contam como trabalho.
    """
    # melhor[run] = maximo de dias trabalhados ate aqui, com run dias seguidos no fim
    melhor = {run: None for run in range(MAXIMO_SEGUIDOS + 1)}
    melhor[min(arraste, MAXIMO_SEGUIDOS)] = 0
    for indice in range(DIAS_NA_SEMANA):
        novo = {run: None for run in range(MAXIMO_SEGUIDOS + 1)}
        for run, valor in melhor.items():
            if valor is None:
                continue
            if indice not in livres:
                if novo[0] is None or valor > novo[0]:
                    novo[0] = valor
                continue
            # descansa neste dia
            if novo[0] is None or valor > novo[0]:
                novo[0] = valor
            # trabalha neste dia
            if run + 1 <= MAXIMO_SEGUIDOS:
                candidato = valor + 1
                if novo[run + 1] is None or candidato > novo[run + 1]:
                    novo[run + 1] = candidato
        melhor = novo
    return max(valor for valor in melhor.values() if valor is not None)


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


@dataclass(frozen=True)
class _Semana:
    """O que a busca precisa saber de uma semana, calculado uma vez."""

    dias: tuple[date, ...]
    abertos: tuple[int, ...]
    minimo: Mapping[int, int]
    superior: Mapping[int, int]
    candidatos: Mapping[str, tuple[int, ...]]
    forcadas: Mapping[str, frozenset[int]]
    alvo_min: Mapping[str, int]
    alvo_max: Mapping[str, int]

    @property
    def total_minimo(self) -> int:
        return sum(self.alvo_min.values())

    @property
    def total_maximo(self) -> int:
        return sum(self.alvo_max.values())


def _dias_da_pessoa(
    pessoa: Colaborador,
    semana: Sequence[date],
    abertos: Sequence[int],
    disponibilidade: Disponibilidade,
    preferidas: Mapping[str, int],
    domingos: Mapping[str, date],
) -> tuple[tuple[int, ...], frozenset[int]]:
    """Dias abertos em que a pessoa pode trabalhar e dias em que ela é obrigada a folgar.

    A obrigação vem da preferência do gerente e do domingo atribuído, quando caem nesta semana.
    """
    disponiveis = tuple(
        i for i in abertos if disponibilidade.disponivel(pessoa.id, semana[i])
    )
    obrigatorias = set()
    preferida = preferidas.get(pessoa.id)
    if preferida is not None and preferida in disponiveis:
        obrigatorias.add(preferida)
    domingo = domingos.get(pessoa.id)
    if domingo is not None and domingo in semana:
        indice_domingo = semana.index(domingo)
        if indice_domingo in disponiveis:
            obrigatorias.add(indice_domingo)
    return disponiveis, frozenset(obrigatorias)


def _limite_de_arraste(
    semana: Sequence[date],
    pessoas: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    feriados: Feriados,
    preferidas: Mapping[str, int],
    domingos: Mapping[str, date],
) -> dict[str, int]:
    """Maior arraste com que cada pessoa ainda consegue cumprir a carga nesta semana.

    ``_maximo_de_dias`` só piora quando o arraste cresce, então o limite é monotônico: acima
    dele a semana é impossível, qualquer que seja a distribuição de folgas. A semana anterior
    usa isso para podar as combinações que já nasceriam mortas, em vez de enumerá-las todas
    para descobrir só na entrada desta semana que o arraste não servia.
    """
    abertos = tuple(i for i, dia in enumerate(semana) if dia not in feriados)
    limites: dict[str, int] = {}
    for pessoa in pessoas:
        disponiveis, obrigatorias = _dias_da_pessoa(
            pessoa, semana, abertos, disponibilidade, preferidas, domingos
        )
        if len(disponiveis) < len(abertos):
            # Isento da regra 1: o alvo já é um teto, então o arraste não trava a semana.
            limites[pessoa.id] = MAXIMO_SEGUIDOS
            continue
        exigido = min(pessoa.dias_trabalho_semana, len(abertos), len(disponiveis))
        livres = [i for i in disponiveis if i not in obrigatorias]
        limite = -1
        for arraste in range(MAXIMO_SEGUIDOS + 1):
            if _maximo_de_dias(livres, arraste) >= exigido:
                limite = arraste
        limites[pessoa.id] = limite
    return limites


def _preparar_semana(
    semana: Sequence[date],
    pessoas: Sequence[Colaborador],
    disponibilidade: Disponibilidade,
    cobertura: Cobertura,
    feriados: Feriados,
    preferidas: Mapping[str, int],
    domingos: Mapping[str, date],
    sequencia: Mapping[str, int],
) -> _Semana | Falha:
    abertos = tuple(i for i, dia in enumerate(semana) if dia not in feriados)
    minimo = {i: cobertura.minimo(semana[i]) for i in abertos}
    forcadas_por_dia = dict.fromkeys(abertos, 0)
    candidatos: dict[str, tuple[int, ...]] = {}
    forcadas: dict[str, frozenset[int]] = {}
    alvo_min: dict[str, int] = {}
    alvo_max: dict[str, int] = {}

    for pessoa in pessoas:
        disponiveis, obrigatorias = _dias_da_pessoa(
            pessoa, semana, abertos, disponibilidade, preferidas, domingos
        )
        for indice in obrigatorias:
            forcadas_por_dia[indice] += 1
        candidatos[pessoa.id] = disponiveis
        forcadas[pessoa.id] = obrigatorias
        exigido = min(pessoa.dias_trabalho_semana, len(abertos), len(disponiveis))
        livres = [i for i in disponiveis if i not in obrigatorias]
        teto = min(exigido, _maximo_de_dias(livres, sequencia[pessoa.id]))
        if teto < exigido and len(disponiveis) == len(abertos):
            return Falha(
                SOLVER_SEM_SOLUCAO,
                f"semana de {semana[0]:%d/%m}: arraste de {pessoa.id} impede cumprir a carga",
            )
        alvo_max[pessoa.id] = teto
        # Quem não está disponível em todos os dias abertos é isento da regra 1, então o
        # número de dias trabalhados vira um teto, não uma obrigação.
        isento = len(disponiveis) < len(abertos)
        alvo_min[pessoa.id] = 0 if isento else teto

    superior = {
        i: disponibilidade.disponiveis_no_dia(semana[i]) - forcadas_por_dia[i]
        for i in abertos
    }
    return _Semana(
        dias=tuple(semana),
        abertos=abertos,
        minimo=minimo,
        superior=superior,
        candidatos=candidatos,
        forcadas=forcadas,
        alvo_min=alvo_min,
        alvo_max=alvo_max,
    )


def _cota_proporcional(semana: _Semana, total: int) -> dict[int, int] | Falha:
    """Primeira cota: distribui o excesso de forma proporcional à folga de cada dia."""
    restante = total - sum(semana.minimo[i] for i in semana.abertos)
    impossivel = [i for i in semana.abertos if semana.superior[i] < semana.minimo[i]]
    if impossivel:
        culpado = impossivel[0]
        return Falha(
            SOLVER_SEM_SOLUCAO,
            f"semana de {semana.dias[0]:%d/%m}: o dia {semana.dias[culpado]:%d/%m} não comporta o mínimo",
        )
    folga = {i: semana.superior[i] - semana.minimo[i] for i in semana.abertos}
    total_folga = sum(folga.values())
    if restante < 0:
        culpado = min(semana.abertos, key=lambda i: (semana.superior[i] - semana.minimo[i], i))
        return Falha(
            SOLVER_SEM_SOLUCAO,
            f"semana de {semana.dias[0]:%d/%m}: carga menor que o mínimo no dia "
            f"{semana.dias[culpado]:%d/%m}",
        )
    if restante > total_folga:
        culpado = min(semana.abertos, key=lambda i: (folga[i], i))
        return Falha(
            SOLVER_SEM_SOLUCAO,
            f"semana de {semana.dias[0]:%d/%m}: carga maior que a capacidade no dia "
            f"{semana.dias[culpado]:%d/%m}",
        )
    if total_folga == 0:
        return {i: semana.minimo[i] for i in semana.abertos}

    cota = {
        i: semana.minimo[i] + (restante * folga[i]) // total_folga for i in semana.abertos
    }
    sobra = restante - sum(cota[i] - semana.minimo[i] for i in semana.abertos)
    ordem = sorted(
        semana.abertos,
        key=lambda i: (-((restante * folga[i]) % total_folga), semana.dias[i]),
    )
    for indice in ordem:
        if sobra == 0:
            break
        if cota[indice] < semana.superior[indice]:
            cota[indice] += 1
            sobra -= 1
    return cota


def _cotas_lexicograficas(semana: _Semana, primeira: Mapping[int, int], total: int):
    """Demais cotas em ordem lexicográfica, do dia mais apertado para o mais folgado."""
    ordem = sorted(semana.abertos, key=lambda i: (semana.superior[i] - semana.minimo[i], i))
    alvo_total = total
    ja_tentada = tuple(primeira[i] for i in ordem)
    cota: dict[int, int] = {}
    minimo_restante: list[int] = [0] * (len(ordem) + 1)
    maximo_restante: list[int] = [0] * (len(ordem) + 1)
    for posicao in range(len(ordem) - 1, -1, -1):
        indice = ordem[posicao]
        minimo_restante[posicao] = minimo_restante[posicao + 1] + semana.minimo[indice]
        maximo_restante[posicao] = maximo_restante[posicao + 1] + semana.superior[indice]

    def gerar(posicao: int):
        if posicao == len(ordem):
            if sum(cota.values()) == alvo_total and tuple(
                cota[i] for i in ordem
            ) != ja_tentada:
                yield dict(cota)
            return
        indice = ordem[posicao]
        soma = sum(cota.values())
        for valor in range(semana.minimo[indice], semana.superior[indice] + 1):
            if soma + valor + minimo_restante[posicao + 1] > alvo_total:
                break
            if soma + valor + maximo_restante[posicao + 1] < alvo_total:
                continue
            cota[indice] = valor
            yield from gerar(posicao + 1)
        cota.pop(indice, None)

    return gerar(0)


def _atribuir(
    semana: _Semana,
    cota: Mapping[int, int],
    sequencia: Mapping[str, int],
    contagem: _Contagem,
    indice_semana: int,
    limite: Mapping[str, int] | None,
) -> tuple[dict[str, tuple[int, ...]], dict[str, int]] | None:
    """Distribui as pessoas de modo que cada dia feche exatamente a sua cota.

    ``limite`` é o maior arraste que a semana seguinte aceita, por pessoa; combinações que
    terminam acima dele são descartadas aqui, antes de custar uma descida inteira.
    """
    ordem = sorted(
        semana.candidatos,
        key=lambda identificador: (
            len(semana.candidatos[identificador]),
            -sequencia[identificador],
            -semana.alvo_max[identificador],
            identificador,
        ),
    )
    # Quem ainda pode trabalhar em cada dia, olhando para frente.
    capazes = [tuple()] * len(ordem)
    acumulado = dict.fromkeys(semana.abertos, 0)
    for posicao in range(len(ordem) - 1, -1, -1):
        identificador = ordem[posicao]
        capazes[posicao] = tuple(acumulado.get(i, 0) for i in range(DIAS_NA_SEMANA))
        for indice in semana.candidatos[identificador]:
            if indice not in semana.forcadas[identificador]:
                acumulado[indice] += 1
    minimos_restantes = [0] * (len(ordem) + 1)
    maximos_restantes = [0] * (len(ordem) + 1)
    for posicao in range(len(ordem) - 1, -1, -1):
        identificador = ordem[posicao]
        minimos_restantes[posicao] = (
            minimos_restantes[posicao + 1] + semana.alvo_min[identificador]
        )
        maximos_restantes[posicao] = (
            maximos_restantes[posicao + 1] + semana.alvo_max[identificador]
        )
    total_cota = sum(cota.values())

    escalados = dict.fromkeys(range(DIAS_NA_SEMANA), 0)
    escolha: dict[str, tuple[int, ...]] = {}
    resultado = {"fim": None}

    def buscar(posicao: int) -> bool:
        contagem.gastar(indice_semana)
        if posicao == len(ordem):
            resultado["fim"] = (dict(escolha), dict(sequencia))
            return True
        identificador = ordem[posicao]
        forcadas = semana.forcadas[identificador]
        livres = [i for i in semana.candidatos[identificador] if i not in forcadas]
        arraste = sequencia[identificador]
        # Prefere os dias em que a cota ainda está mais longe de ser fechada, e o maior
        # número de dias possível dentro da faixa da pessoa.
        demanda = {i: cota[i] - escalados[i] for i in livres}
        opcoes = []
        for tamanho in range(semana.alvo_max[identificador], semana.alvo_min[identificador] - 1, -1):
            for combo in itertools.combinations(livres, tamanho):
                opcoes.append(combo)
        opcoes.sort(key=lambda combo: (-sum(demanda[i] for i in combo), combo))

        for combo in opcoes:
            trabalha = tuple(i in combo for i in range(DIAS_NA_SEMANA))
            tabela = _tabela_de_sequencia(trabalha)
            nova = tabela[arraste]
            if nova is None:
                continue
            if limite is not None and nova > limite[identificador]:
                continue
            ok = True
            for indice in combo:
                if escalados[indice] + 1 > cota[indice]:
                    ok = False
                    break
            if ok:
                for indice in combo:
                    escalados[indice] += 1
                soma = sum(escalados.values())
                falta = total_cota - soma
                if falta < minimos_restantes[posicao + 1] or falta > maximos_restantes[posicao + 1]:
                    ok = False
                if ok:
                    for indice in semana.abertos:
                        if escalados[indice] + capazes[posicao][indice] < cota[indice]:
                            ok = False
                            break
                if ok:
                    anterior = sequencia[identificador]
                    sequencia[identificador] = nova
                    escolha[identificador] = combo
                    if buscar(posicao + 1):
                        return True
                    del escolha[identificador]
                    sequencia[identificador] = anterior
                for indice in combo:
                    escalados[indice] -= 1
        return False

    if buscar(0):
        return resultado["fim"]
    return None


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
    semanas = [semana for semana in periodo.semanas() if periodo.contem_semana_inteira(semana)]
    if not semanas:
        return Falha(SOLVER_SEM_SOLUCAO, "o período não contém uma semana completa")

    preferidas = {preferencia.colaborador_id: preferencia.dia_semana for preferencia in preferencias}
    ultima_falha = None
    mais_fundo = -1
    # A atribuição do domingo muda o problema. Tentamos as variações determinísticas até uma
    # delas fechar o período, cada uma com o seu próprio orçamento: a rotação que trava não
    # pode consumir o tempo das outras, senão a primeira delas cala a busca inteira.
    for rotacao in range(len(pessoas)):
        domingos = atribuir_domingos_de_folga(
            pessoas, disponibilidade, cobertura, feriados, periodo, rotacao
        )
        if isinstance(domingos, Falha):
            ultima_falha = domingos
            continue
        sequencia = {pessoa.id: 0 for pessoa in pessoas}
        trabalham: dict[date, list[str]] = {}
        # O memo de falhas atravessa as semanas, mas nunca as rotações: outra atribuição
        # de domingo é outro problema.
        falhas: set[tuple[int, tuple[int, ...]]] = set()
        contagem = _Contagem(orcamento)
        try:
            if _resolver_periodo(
                semanas, pessoas, disponibilidade, cobertura, feriados,
                preferidas, domingos, sequencia, trabalham, contagem, falhas,
            ):
                return Escala(
                    loja=loja,
                    periodo=periodo,
                    trabalham={
                        dia: tuple(sorted(ids)) for dia, ids in sorted(trabalham.items())
                    },
                )
            # Terminou sem solução e sem estourar o orçamento: a busca provou que este período
            # não fecha. O motivo é o de onde a semana travou, não uma mensagem genérica (C3).
            if contagem.motivo is not None:
                ultima_falha = contagem.motivo
        except _OrcamentoEsgotado:
            # Guarda a falha que chegou mais longe: é ela que descreve onde o período trava.
            estourou = contagem.estourou_em if contagem.estourou_em is not None else -1
            if estourou >= mais_fundo:
                mais_fundo = estourou
                ultima_falha = Falha(
                    SOLVER_SEM_SOLUCAO,
                    f"semana de {semanas[estourou][0]:%d/%m}: orçamento de {orcamento} nós "
                    f"esgotado ({contagem.resumo(semanas)})",
                )
    return ultima_falha or Falha(
        SOLVER_SEM_SOLUCAO,
        f"semana de {semanas[0][0]:%d/%m}: nenhuma combinação fecha o período",
    )


def _resolver_periodo(
    semanas, pessoas, disponibilidade, cobertura, feriados,
    preferidas, domingos, sequencia, trabalham, contagem, falhas,
) -> bool:
    """Resolve as semanas em ordem, guardando em ``falhas`` os estados já provados impossíveis.

    No começo de uma semana, o único estado que influencia o resto da busca é o vetor de
    sequências (quantos dias seguidos cada pessoa trabalhou até o domingo anterior). Um
    estado que falhou uma vez falha sempre, então revisitá-lo é retrabalho puro.
    """
    # O arraste que cada semana aceita não depende da busca, então é calculado uma vez:
    # ``limites[i]`` é o teto para as combinações que terminam a semana ``i``, imposto pela
    # semana seguinte. A última não tem sucessora.
    limites = [
        _limite_de_arraste(
            semanas[indice + 1], pessoas, disponibilidade, feriados, preferidas, domingos
        )
        if indice + 1 < len(semanas)
        else None
        for indice in range(len(semanas))
    ]

    def resolver(indice_semana: int) -> bool:
        if indice_semana == len(semanas):
            return True
        # ``pessoas`` está ordenado por id, então a chave é determinística.
        chave = (indice_semana, tuple(sequencia[pessoa.id] for pessoa in pessoas))
        if chave in falhas:
            contagem.acerto(indice_semana)
            return False
        contagem.estado(indice_semana)
        semana = semanas[indice_semana]
        preparada = _preparar_semana(
            semana, pessoas, disponibilidade, cobertura, feriados, preferidas, domingos,
            sequencia,
        )
        if isinstance(preparada, Falha):
            contagem.anotar(preparada)
            falhas.add(chave)
            return False
        for total in range(preparada.total_maximo, preparada.total_minimo - 1, -1):
            primeira = _cota_proporcional(preparada, total)
            if isinstance(primeira, Falha):
                contagem.anotar(primeira)
                continue
            candidatas = itertools.chain(
                [primeira], _cotas_lexicograficas(preparada, primeira, total)
            )
            for cota in candidatas:
                contagem.gastar(indice_semana)
                atribuida = _atribuir(
                    preparada, cota, sequencia, contagem, indice_semana, limites[indice_semana]
                )
                if atribuida is None:
                    continue
                combinacao, novo_estado = atribuida
                anterior = dict(sequencia)
                sequencia.update(novo_estado)
                marcados = []
                for identificador, dias in combinacao.items():
                    for indice in dias:
                        trabalham.setdefault(semana[indice], []).append(identificador)
                        marcados.append(semana[indice])
                if resolver(indice_semana + 1):
                    return True
                sequencia.clear()
                sequencia.update(anterior)
                for dia in marcados:
                    trabalham[dia].pop()
        # Só chega aqui quem explorou tudo sem achar nada, o que é prova de infactibilidade.
        # A saída por orçamento esgotado é exceção e não passa por este ponto de propósito:
        # corte por tempo não é prova de nada.
        falhas.add(chave)
        return False

    return resolver(0)
