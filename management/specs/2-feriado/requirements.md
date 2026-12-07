---
name: feriado
status: audited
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
- a carga semanal não acusa quem não tinha como cumpri-la;
- a tela e o gerador da spec 3 recebem a lista de feriados pronta.

## Premissas

| # | Premissa |
|---|---|
| PS1 | Feriado é **regra dura**, não aviso: quem estiver escalado gera ponto de atenção |
| PS2 | O calendário vive em `dados/feriados.csv`, com as colunas `data` e `nome`. Vale para a loja toda, não por loja |
| PS3 | Feriado **não** é indisponibilidade individual (ADR-006). Se fosse, toda semana com feriado isentaria todos da regra de carga |
| PS4 | Feriado sai da conta de cobertura mínima: a loja não abre, não há mínimo a cumprir |
| PS5 | Dia de feriado conta como dia sem trabalho nas regras 1, 2 e 3 |
| PS6 | **Dias abertos** de uma semana = `7 - quantidade de feriados naquela semana`. A indisponibilidade da pessoa não entra nessa conta; ela já tem isenção própria na regra 1 |
| PS7 | Quando `dias_abertos < dias_trabalho_semana`, a regra 1 não se aplica àquela pessoa naquela semana |

## Functional Requirements

| ID | O que | Aceite | Valor |
|---|---|---|---|
| FR-001 | Ler `dados/feriados.csv` (`data`, `nome`) | Devolve `list[Feriado]` na ordem do arquivo. Data fora de `AAAA-MM-DD` → `DATA_INVALIDA`; `nome` vazio → `FERIADO_INVALIDO`; arquivo só com cabeçalho → lista vazia; arquivo ausente → `ARQUIVO_AUSENTE`; data repetida → vale o nome da última linha, sem erro | V3 |
| FR-002 | Ninguém escalado em feriado | Ponto `feriado` com `data` = o dia e `colaborador` = o ID, tanto em `POST /api/escala/verificar` quanto na saída do `verificar.cmd`. A `mensagem` segue o formato de FR-002a. O ponto é gerado para cada ID escalado no dia, mesmo que esse ID também gere `indisponivel` ou `folgas_semana` | V3 |
| FR-002a | Formato da mensagem do ponto `feriado` | Exatamente `"{pessoa} está escalado em {dd/mm} ({feriado}), mas a loja não abre em feriado."`, onde `{pessoa}` é o nome do colaborador ou, se o ID não estiver no quadro, o próprio ID | V3 |
| FR-003 | Feriado fora da cobertura mínima | Um feriado sem ninguém escalado **não** gera `cobertura_minima`, qualquer que seja o mínimo do dia | V3 |
| FR-004 | Feriado quebra sequência | Regras 2 e 3 contam feriado como dia sem trabalho, mesmo que alguém esteja escalado no feriado | V3 |
| FR-005 | Regra 1 isenta semana sem dias abertos suficientes | Semana com `dias_abertos < dias_trabalho_semana` não gera `folgas_semana` para aquela pessoa | V3 |
| FR-006 | O contexto da tela expõe os feriados | `GET /api/contexto` devolve `feriados: [{ "data": "AAAA-MM-DD", "nome": "..." }]`, na ordem do arquivo. É o calendário inteiro, inclusive datas fora do período da escala | V3 |

### Tipo novo no contrato

O `CONTRATO.md` permite tipo novo: *"Se o seu sistema tiver regras além destas, use um `tipo` novo com um nome
claro."*

| `tipo` | Regra | `data` | `colaborador` |
|---|---|---|---|
| `feriado` | loja fechada | o dia do feriado | o ID de quem foi escalado |

## Non-Functional Requirements

- **NFR-001** Continua só biblioteca padrão (ADR-003).
- **NFR-002** Determinístico: a mesma escala produz a mesma lista de pontos, na mesma ordem, byte a byte.
- **NFR-003** `dados/feriados.csv` documentado em `dados/LEIAME.md`, senão vira dado escondido.
- **NFR-004** Cada comportamento novo tem teste com caso que viola e caso que não viola; a suíte inteira segue
  abaixo de 5 s.

## Constraints

- **C1** `Feriados()` vazio mantém o comportamento da spec 1: nenhum teste anterior muda de resultado.
- **C2** Só dados fictícios e nenhum segredo (AGENTS regras 5 e 6).
- **C3** O gerador da spec 3 precisa saber dos feriados; por isso FR-006.
- **C4** Nenhuma regra nova fora de `dominio/regras.py` (ADR-002).

## Edge Cases & Error States

| # | Situação | Comportamento |
|---|---|---|
| E1 | Semana com feriados suficientes para sobrar menos dias que a carga | Regra 1 não se aplica; as demais continuam |
| E2 | Feriado caindo num domingo | `trabalhou` é falso no dia, então conta como domingo de folga na regra 3 |
| E3 | `feriados.csv` só com o cabeçalho | Válido: nenhum dia é feriado |
| E4 | Escala antiga com alguém escalado num feriado | Ponto `feriado`; nada é corrigido automaticamente |
| E5 | Feriado fora do período da escala | Ignorado na verificação, sem erro |
| E6 | `feriados.csv` ausente | `ARQUIVO_AUSENTE` com status 404. O arquivo faz parte do repositório, não é opcional |
| E7 | Data de feriado repetida no CSV | Vale o nome da última linha; sem erro e sem ponto duplicado |
| E8 | Linha de feriado com `nome` vazio | `FERIADO_INVALIDO`, citando a data |

## Dependencies

- **Spec 1** (`audited`): modelo, regras, dados e API.
- **Fatia vertical:** esta spec não tem tela. Ela entrega o domínio e o dado; o `frontend/` que consome FR-006 é
  escopo da spec 3.

## Rastreabilidade

| Valor | Requisitos que o entregam |
|---|---|
| V3 — a loja fecha em feriado, e a escala sabe | FR-001 a FR-006 |

## Out of Scope

- Feriado por loja, por estado ou por cidade.
- Cálculo automático de feriados móveis (Páscoa, Carnaval). A data entra no CSV, escrita à mão.
- **Domingo de Páscoa (28/03/2027) não entra como feriado**: a loja de shopping abre no domingo. Decisão de
  negócio registrada aqui, não esquecimento.
