---
name: gerador-cotas
status: audited
---

# Design — Gerador por cotas de dia

## Design Approach

O módulo `backend/dominio/gerador.py` é reescrito por dentro, mantendo a interface: `gerar_escala(...)`,
`capacidade_folga(...)`, `Falha`. A borda (rota, tela, painel) não muda.

Duas mudanças de mecanismo:

1. **O domingo de folga passa a ser escolhido pela maior vaga**, não pela menor. Espalhar as pessoas por todos os
   domingos enchia justamente os domingos das semanas apertadas.
2. **A semana fixa a cota de trabalho por dia antes de escolher pessoas.** Com as cotas, a atribuição vira um
   problema de graus exatos, que poda muito mais cedo.

## Architecture Decisions

| ADR | Efeito nesta spec |
|---|---|
| ADR-002 | A aprovação continua em `verificar()`; o gerador não decide sozinho |
| ADR-007 | Continua determinístico, sem rede e sem chave |
| ADR-001 | Tudo em `dominio/gerador.py`; I/O fica no serviço |
| ADR-006 | Feriado fora da busca e das cotas |

## Diagnóstico que justifica a mudança

| Observação | Valor |
|---|---|
| Custo por nó da busca atual | ~200 µs |
| Orçamento em 10 s | 20 000 nós |
| Onde para | semana de 15/03 |
| 3 000 000 de nós | não terminou em 200 s |

A pré-atribuição escolhia o domingo **menos usado**. Na L004 isso levava a 2 atribuições em 14/03 e 2 em 21/03 —
os domingos das duas semanas mais apertadas. Sobrava vaga zero justamente onde a busca precisava de flexibilidade.

## Entidades e tipos

| Tipo | Campos | Regras |
|---|---|---|
| `Falha` | `codigo: str`, `detalhe: str` | `codigo` sempre `SOLVER_SEM_SOLUCAO`; `detalhe` no formato `"semana de dd/mm: <motivo>"` |
| Alvos da semana | `alvo[p] -> int` | `min(carga, dias_abertos, dias_disponiveis_abertos)` |
| Cotas do dia | `cota[d] -> int` | `mínimo(d) <= cota[d] <= disponíveis(d) - folgas_forçadas(d)` e `sum(cota) = sum(alvo)` |

## Interfaces públicas

| Módulo | Função | Assinatura |
|---|---|---|
| `dominio.gerador` | `gerar_escala` | `(loja, quadro, disponibilidade, cobertura, feriados, preferencias, periodo, orcamento=20_000) -> Escala \| Falha` |
| `dominio.gerador` | `capacidade_folga` | `(disponibilidade, cobertura, feriados, periodo) -> dict[date, int]` |
| `dominio.gerador` | `atribuir_domingos_de_folga` | `(quadro, disponibilidade, cobertura, feriados, periodo, rotacao: int = 0) -> dict[str, date] \| Falha` |
| `dominio.gerador` | `Falha` | `(codigo: str, detalhe: str)` |

`capacidade_folga` continua existindo e passa a ser usada só pelo Passo 2, para saber as vagas de cada domingo.
`atribuir_domingos_de_folga` mantém a assinatura e muda apenas o critério de escolha.

Internas (não exportadas), com os nomes que o código usa: `_preparar_semana` (alvos, cotas e dias de cada
pessoa), `_cota_proporcional`, `_cotas_lexicograficas`, `_atribuir`, `_tabela_de_sequencia`, `_dias_da_pessoa`,
`_limite_de_arraste` (a poda registrada mais abaixo) e `_Contagem` (orçamento e medição por semana).

## Algoritmo

### Passo 1 — Alvos por pessoa e semana

Para cada semana inteira do período e cada pessoa do quadro:

- `abertos` = dias da semana fora de `Feriados`;
- `candidatos` = dias de `abertos` em que a pessoa está disponível;
- `alvo = min(carga, len(abertos), len(candidatos))`;
- `folgas = len(candidatos) - alvo`.

### Passo 2 — Domingo de folga pela maior vaga

- `domingos_abertos` = domingos fora de `Feriados`. Se algum domingo for feriado, ninguém precisa de atribuição
  (E12 da spec 3) e o passo devolve `{}`.
- Precisa de atribuição quem está disponível em **todos** os domingos abertos. Quem não está disponível em algum
  deles já tem esse domingo como folga e não entra na conta.
- **Um domingo só é candidato para uma pessoa se, naquela semana, ela tiver pelo menos 1 folga disponível**
  (`len(candidatos) - alvo >= 1`). Sem isso a atribuição criaria uma semana impossível de cumprir.
- Em ordem de `colaborador_id`, cada pessoa pega, entre os candidatos, o domingo com **maior número de vagas
  restantes** (`disponíveis(d) - mínimo(d) - usadas(d)`), desempate pela data mais antiga.
- `rotacao` desloca essa ordem em `rotacao % len(quadro)` posições e nada mais: gera outra atribuição, igualmente
  determinística. `gerar_escala` percorre as rotações até uma delas fechar o período.
- Sem candidato para alguém → `Falha` citando o ID e os domingos tentados.

Na L004 o resultado é 07/03 com 3, 14/03 com 1, 21/03 com 1 e 28/03 com 2 — os domingos das semanas 2 e 3 ficam
com uma vaga livre cada, que é o que a busca precisa.

### Passo 3 — Cotas de trabalho por dia

Para cada semana e cada dia aberto:

- limite inferior: `mínimo(d)`;
- limite superior: `superior(d) = disponíveis(d) - folgas_forçadas(d)`, onde folgas forçadas são as preferências e
  o domingo atribuído daquela semana;
- a soma das cotas é exatamente a soma dos alvos da semana.

Duas checagens antes de gerar qualquer cota:

- `sum(alvo) < sum(mínimo)` → `Falha` citando o dia com maior déficit (E7);
- `sum(alvo) > sum(superior)` → `Falha` citando o dia mais restrito.

**Primeira cota: proporcional ao valor.** É a candidata mais provável e evita enumerar milhares de vetores antes
de chegar a um razoável.

1. `restante = sum(alvo) - sum(mínimo)`;
2. `folga(d) = superior(d) - mínimo(d)`;
3. `base(d) = mínimo(d) + (restante * folga(d)) // sum(folga)` para todo dia;
4. `sobra = restante - sum(base(d) - mínimo(d))`;
5. ordenar os dias por (resto da divisão desc, data asc) e somar 1 aos `sobra` primeiros que ainda caibam em
   `superior(d)`.

**Se a atribuição do Passo 4 falhar**, gerar as demais cotas por enumeração:

- a ordem dos dias na enumeração é `(folga(d) asc, data asc)` — o dia mais apertado é o primeiro dígito;
- para cada dia, os valores sobem de `mínimo(d)` até `superior(d)`;
- poda: se a soma parcial mais o máximo dos dias restantes for menor que o alvo total, abandona o ramo; simétrico
  para o mínimo;
- a cota proporcional já tentada é **pulada** na enumeração;
- cada vetor gerado consome **1 nó** do orçamento — não há teto separado de vetores, então quem limita o trabalho
  é o orçamento.

### Passo 4 — Atribuição com cotas exatas

Para cada vetor de cotas, em ordem:

- DFS sobre as pessoas da semana, ordenadas por (menos dias candidatos, maior carga, ID);
- a variável de cada pessoa é o conjunto de dias em que trabalha, de tamanho exato `alvo`;
- restrições: preferência fora, domingo atribuído fora, regra 2 com arraste da semana anterior, e a **cota do
  dia não pode ser ultrapassada**;
- poda por dia: `confirmados[d] <= cota[d]` e `confirmados[d] + capazes_restantes[d] >= cota[d]`;
- poda global: `sum(cota) - sum(confirmados) <= sum(alvo das pessoas restantes)`;
- o primeiro vetor que fecha a semana é adotado.

### Passo 5 — Aprovação

Igual à spec 3: `verificar(proposta) == []` e `preferencias_atendidas() == []`. Reprovar devolve
`ErroAplicacao("SOLVER_SEM_SOLUCAO", ..., status=409)` na borda.

### Orçamento e determinismo

- Contador de nós somando os passos 3 e 4, comparado com `orcamento` (padrão 20 000).
- O padrão é um ponto de partida: o teste de aceite roda **sem passar orçamento**. Se só passar com um valor
  maior, o padrão sobe, desde que o pior caso siga abaixo de 10 s (NFR-003).
- A ordem de pessoas, de cotas e de opções é fixa; a memoização de estados de arraste no início de cada semana
  continua (chave `(semana, vetor de sequências)`).
- Nenhum `random`, nenhum `set` como fonte de ordem.

> **Desvio registrado na implementação.** O orçamento passou a ser **por rotação de domingo**, e não um só
> compartilhado: com um contador único, a primeira rotação que esgotava calava as outras dez, e a escolha do domingo
> é justamente o que decide se o período fecha. Custo: o pior caso sobe para `nº de rotações × orçamento` (medido em
> 4,6 s, dentro dos 10 s da NFR-003). Entrou junto uma poda que este design não previa — `_limite_de_arraste`, o
> maior arraste que a semana seguinte aceita, calculado uma vez por semana, usado para descartar as combinações que
> terminam acima dele. Sozinha ela piora a busca; com o orçamento por rotação é o que fecha a L004. As três medições
> estão em [task.md](task.md#o-que-fechou-a-instância).

## Tratamento de erro

| Operação | Código | Status | Quando |
|---|---|---|---|
| `gerar_escala` | `SOLVER_SEM_SOLUCAO` | — (vira 409 na rota) | infactível, orçamento esgotado ou proposta reprovada |

## Data Flow

```
POST /api/escala/sugerir
  → servico.sugerir_escala
       ├─ dados.carregar_* (colaboradores, férias, cobertura, feriados, preferências)
       ├─ dominio.gerador.gerar_escala      (puro; passos 1 a 4)
       ├─ dominio.regras.verificar          (ADR-002)
       └─ dominio.preferencias.preferencias_atendidas
  → 200 { "data": <escala> }  |  409 { "error": { "code": "SOLVER_SEM_SOLUCAO", "detail": "..." } }
```

## File / Module Layout

```
backend/dominio/gerador.py        # reescrito por dentro; interface mantida
backend/tests/test_gerador.py     # + teste de aceite na L004 e das cotas
saida/escala.json                 # regenerado pelo gerador (FR-007)
```

## Testing Strategy (`python -m unittest`)

| # | Teste | Espera |
|---|---|---|
| 1 | **Aceite na L004** | `Escala` em até 10 s, `verificar() == []`, preferências atendidas |
| 2 | Determinismo na L004 | duas execuções, JSON idêntico |
| 3 | Domingo pela maior vaga | na L004, 14/03 e 21/03 com no máximo 1 atribuição cada |
| 4 | Cotas da semana | `sum(cota) == sum(alvo)` e `mínimo(d) <= cota[d] <= disponíveis(d) - forçadas(d)` |
| 5 | Instância impossível | `Falha`, não exceção |
| 6 | Orçamento de 1 nó | `Falha` |
| 7 | Domingo feriado | sem atribuição (E12) |
| 8 | Gerente e pessoa sem dias | fora da proposta |
| 9 | Regressão | os 122 testes atuais continuam verdes |

## Riscos

- **A geração de cotas pode dominar o tempo.** Mitigado por tentar primeiro a cota proporcional e por contar cada
  vetor no orçamento; se o orçamento acabar, a `Falha` diz em que semana parou.
- **A DFS de atribuição ainda pode explodir.** A cota exata por dia é a poda principal; se falhar, o problema é
  maior que esta spec prevê.
- **A memoização de arraste pode crescer.** Ela é limitada pelo orçamento de nós.
- **Aceite depende da instância real.** Se o gerador não fechar a L004, esta spec **não** está cumprida e o
  resultado deve ser reportado, não mascarado.
