---
name: gerador-cotas
status: implemented
references: [ADR-002, ADR-007]
---

# Spec 4 — Gerador por cotas de dia

## Value Delivery

A spec 3 entregou o gerador, as telas e o painel, mas o gerador **não resolve a instância da L004**: com o
orçamento que cabe na NFR-003 ele para na semana de 15/03 e devolve `SOLVER_SEM_SOLUCAO`. Na prática, o botão
GERAR não gera, e a escala entregue em `saida/escala.json` foi derivada por raciocínio, não pelo sistema.

Esta spec troca o mecanismo de busca para que o gerador resolva a L004 sozinho, em menos de 10 s, e continue
falhando com diagnóstico quando a instância não fechar. O valor é o de sempre: **o gerente não monta a escala à
mão** (V4), agora cumprido de fato.

## Premissas

| # | Premissa |
|---|---|
| PS1 | O problema é de busca, não de dados: a instância é apertada, mas tem solução — ela foi encontrada à mão e passa em `verificar()` com `[]` |
| PS2 | A interface pública do gerador **não muda**: `gerar_escala(...) -> Escala \| Falha`, com `Falha(codigo, detalhe)` |
| PS3 | O gerador continua puro: sem I/O, sem relógio e sem aleatoriedade |
| PS4 | Quem aprova a escala continua sendo `verificar()` (ADR-002). O gerador não ganha autoridade |
| PS5 | A tela, o painel e as rotas da spec 3 não mudam: o GERAR passa a funcionar porque o motor mudou, não a borda |
| PS6 | A escala entregue em `saida/escala.json` passa a ser produzida **pelo gerador**, não por raciocínio manual |

## Diagnóstico do que falha hoje

| Observação | Valor medido |
|---|---|
| Custo por nó da busca atual | ~200 µs |
| Orçamento que cabe em 10 s | 20 000 nós (~4 s) |
| Onde a busca para | semana de 15/03 (a terceira) |
| Orçamento de 3 000 000 de nós | não terminou em 200 s |

Duas causas:

1. **A pré-atribuição do domingo escolhe os domingos com menos folgas, o que espalha as pessoas por todos os
   domingos.** Isso enche justamente os domingos das semanas apertadas (14/03 e 21/03) e tira flexibilidade
   delas. Depois, a busca descobre tarde que precisava dessa flexibilidade.
2. **A busca não conhece a distribuição de trabalho por dia antes de escolher as pessoas.** Ela decide pessoa a
   pessoa e só percebe que a cobertura não fecha quando já desceu muitos níveis.

## Functional Requirements

| ID | O que | Aceite | Valor |
|---|---|---|---|
| FR-001 | Resolver a L004 | `gerar_escala` sobre a L004, **com o orçamento padrão**, devolve `Escala` com `verificar() == []` e `preferencias_atendidas() == []` | V4 |
| FR-002 | Domingo escolhido pela maior capacidade | A atribuição escolhe, para cada pessoa, um domingo em que ela **tenha folga disponível naquela semana**, dando preferência aos de **mais vagas**; na L004, 14/03 e 21/03 recebem no máximo 1 atribuição cada | V4 |
| FR-003 | Cotas de trabalho por dia | Antes de escolher pessoas, a semana fixa `trabalha[d]` para cada dia aberto, com `mínimo(d) ≤ trabalha[d] ≤ disponíveis(d)` e `sum(trabalha) = sum(alvos)` | V4 |
| FR-004 | Atribuição com cotas exatas | Cada pessoa trabalha exatamente o seu alvo na semana, e a soma por dia é exatamente a cota | V4 |
| FR-005 | Determinismo | Duas execuções devolvem o mesmo JSON, campo a campo | V4 |
| FR-006 | Falha explícita | Instância infactível ou orçamento esgotado devolve `Falha` com semana, dia e restrição | V4 |
| FR-007 | Entrega gerada | `saida/escala.json` é gravado a partir da proposta do gerador e `verificar.cmd` imprime `[]` | V6 |
| FR-008 | Regressão zero | A suíte atual continua verde; nenhum teste é removido | — |

## Non-Functional Requirements

- **NFR-001** Só biblioteca padrão (ADR-003).
- **NFR-002** Gerador puro: sem I/O, sem relógio e sem `random`.
- **NFR-003** `POST /api/escala/sugerir` na L004 responde em até 10 s — 200 com a escala ou 409 com diagnóstico.
  O orçamento padrão é calibrado para o pior caso caber nesse limite: se o aceite só passar com um orçamento maior,
  o **padrão** sobe e o limite de 10 s continua valendo. Nunca o contrário.
- **NFR-004** A suíte completa, incluindo o teste de aceite na L004, roda em menos de 20 s.
- **NFR-005** Sem segredo e sem rede externa.

## Constraints

- **C1** Não altera `verificar()`, `Disponibilidade`, `Feriados` nem as rotas da spec 3.
- **C2** O limite de nós continua existindo, para o término ser provado.
- **C3** O diagnóstico continua indicando onde a busca parou; mensagem genérica não serve.

## Edge Cases & Error States

| # | Situação | Comportamento |
|---|---|---|
| E1 | Instância infactível | `Falha` com o dia que não fecha |
| E2 | Pessoa sem nenhum dia disponível na semana | Alvo 0, fora da grade daquela semana |
| E3 | Pessoa disponível só em dias que já estão na cota mínima | A busca devolve `Falha`, não escala inválida |
| E4 | Domingo que é feriado | Não consome vaga nem exige atribuição (E12 da spec 3) |
| E5 | Período sem semana completa | `Falha` clara |
| E6 | Orçamento esgotado, na geração de cotas ou na atribuição | `Falha` com a semana e o dia em que parou |
| E7 | Semana em que a soma dos alvos é menor que a soma dos mínimos | `Falha` antes de começar a semana, com o dia culpado |

## Dependencies

- **Spec 3** (`in-progress`): o módulo `dominio/gerador.py`, a rota `sugerir` e a tela com o botão GERAR. Esta spec
  troca o miolo do módulo e mantém a interface.
- **Fatia vertical:** esta spec não cria camada nova. A mudança aparece no botão GERAR da tela da spec 3, que
  passa a devolver 200; nenhuma tela, rota ou coluna nova.

## Rastreabilidade

| Valor | Requisitos que o entregam |
|---|---|
| V4 — o gerente não monta a escala à mão | FR-001 a FR-006, FR-008 (protege o que já funciona) |
| V6 — a entrega é verificável | FR-007 |

## Out of Scope

- Otimizar a escala: continua buscando **uma** solução válida, não a melhor (PS8 da spec 3).
- LLM em runtime, com ou sem chave.
- Mudar telas, painel ou rotas.
- Mudar as regras do verificador.
