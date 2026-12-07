---
name: feriado
status: created
references: [ADR-006]
---

# Spec 2 — Feriado

## Value Delivery

O desenho do sistema no papel já pedia "não escalar em feriado". Hoje o sistema não sabe o que é feriado: ele
escala gente num dia em que a loja não abre e ainda cobra cobertura mínima desse dia.

Com feriado como dado e regra:

- ninguém é escalado num dia fechado;
- a cobertura mínima deixa de ser cobrada num dia sem expediente;
- sequência de trabalho não atravessa feriado;
- a carga semanal não acusa quem não tinha como cumpri-la.

## Premissas

| # | Premissa |
|---|---|
| PS1 | Feriado é **regra dura**, não aviso: quem estiver escalado gera ponto de atenção. Decisão do participante |
| PS2 | O calendário vive em `dados/feriados.csv`, com as colunas `data` e `nome`. Vale para a loja toda, não por loja |
| PS3 | Feriado **não** é indisponibilidade individual (ADR-006). Se fosse, toda semana com feriado isentaria todos da regra de carga |
| PS4 | Feriado sai da conta de cobertura mínima: a loja não abre, não há mínimo a cumprir |
| PS5 | Dia de feriado conta como dia sem trabalho nas regras 1, 2 e 3 |
| PS6 | Quando os dias abertos da semana forem menos que a carga da pessoa, a regra 1 não se aplica àquela semana |

## Functional Requirements

| ID | O que | Aceite |
|---|---|---|
| FR-001 | Ler `dados/feriados.csv` (`data`, `nome`) | Data fora de `AAAA-MM-DD` rejeitada com `DATA_INVALIDA`; arquivo só com cabeçalho é válido |
| FR-002 | Ninguém escalado em feriado | Ponto `feriado` com a data e o colaborador, mensagem citando o nome do feriado |
| FR-003 | Feriado fora da cobertura mínima | Um feriado sem ninguém escalado **não** gera `cobertura_minima` |
| FR-004 | Feriado quebra sequência | Regras 2 e 3 contam feriado como dia sem trabalho |
| FR-005 | Regra 1 isenta semana sem dias abertos suficientes | Semana com feriados que deixam menos dias abertos que a carga não gera `folgas_semana` |
| FR-006 | O contexto da tela expõe os feriados | `GET /api/contexto` devolve `feriados: [{ data, nome }]` |

### Tipo novo no contrato

O `CONTRATO.md` permite tipo novo: *"Se o seu sistema tiver regras além destas, use um `tipo` novo com um nome
claro."*

| `tipo` | Regra | `data` | `colaborador` |
|---|---|---|---|
| `feriado` | loja fechada | o dia do feriado | quem foi escalado |

## Non-Functional Requirements

- **NFR-001** Continua só biblioteca padrão (ADR-003).
- **NFR-002** Verificação determinística: a ordem dos pontos é estável.
- **NFR-003** `dados/feriados.csv` documentado em `dados/LEIAME.md`, senão vira dado escondido.
- **NFR-004** Um teste por comportamento novo, sempre com caso que viola e caso que não viola.

## Constraints

- **C1** A spec 1 não muda de comportamento para quem não tem feriado: `Feriados()` vazio é o padrão.
- **C2** Só dados fictícios e nenhum segredo (AGENTS regras 5 e 6).
- **C3** O gerador da spec 3 precisa saber dos feriados; por isso FR-006.

## Edge Cases & Error States

| # | Situação | Comportamento |
|---|---|---|
| E1 | Semana com feriados suficientes para sobrar menos dias que a carga | Regra 1 não se aplica; as demais continuam |
| E2 | Feriado caindo num domingo | Ninguém trabalha, então conta como domingo de folga para todos na regra 3 |
| E3 | `feriados.csv` só com o cabeçalho | Válido: nenhum dia é feriado |
| E4 | Escala antiga com alguém escalado num feriado | Ponto `feriado`; nada é corrigido automaticamente |
| E5 | Feriado fora do período da escala | Ignorado na verificação, sem erro |

## Dependencies

- **Spec 1** (`implemented`): modelo, regras, dados e API.

## Out of Scope

- Feriado por loja, por estado ou por cidade.
- Cálculo automático de feriados móveis (Páscoa, Carnaval). A data entra no CSV, escrita à mão.
- **Domingo de Páscoa (28/03/2027) não entra como feriado**: a loja de shopping abre no domingo, e essa é uma
  decisão de negócio registrada aqui, não um esquecimento.
