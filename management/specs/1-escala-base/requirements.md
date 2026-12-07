---
name: escala-base
status: implemented
references: [ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-008]
---

# Spec 1 — Escala base: domínio, regras, API e verificação

> **Documento escrito depois do código.** A implementação está no commit `37a5d60` e os 70 testes passam. Este
> arquivo regulariza a dívida: a partir daqui a spec passa a ser a descrição auditável do que existe.

## Value Delivery

O gerente consegue cadastrar os colaboradores e guardar a escala do período num arquivo com formato fixo, e o
sistema responde, por tela ou por comando, exatamente quais regras do briefing a escala quebra. Uma única função
implementa as regras, então a tela e o `verificar.cmd` nunca discordam.

## Premissas

| # | Premissa |
|---|---|
| P1 | `dados/` é a fonte de dados. Não há banco. Cadastrar acrescenta uma linha em `colaboradores.csv` |
| P2 | O gerente (cargo `gerente`, sem diferenciar maiúsculas) **não** entra na escala nem na cobertura. Qualquer outro cargo entra, inclusive `Vendedora` |
| P3 | A carga semanal é um dado de cada pessoa (`dias_trabalho_semana`, vazio = 5). A regra "5x2 para todos" do briefing virou "N dias por pessoa", por causa do Otávio (4x3) |
| P4 | As anotações do gerente são **preferências**, não regras. O verificador não as avalia |
| P5 | ID fora do cadastro, ou o do gerente, gera o tipo novo `colaborador_desconhecido` |
| P6 | Data fora de `AAAA-MM-DD` é **rejeitada com mensagem**, não corrigida em silêncio |
| P7 | Dia em que a pessoa não está disponível conta como dia sem trabalho nas regras 2 e 3 |

## Functional Requirements

| ID | O que | Aceite |
|---|---|---|
| FR-001 | `GET /api/colaboradores` lista o quadro | Retorna 11 itens, sem o gerente, ordenados por ID |
| FR-002 | `POST /api/colaboradores` cadastra | Grava no CSV e retorna 201. ID repetido, data inválida ou campo faltando retorna 422 com código |
| FR-003 | `GET /api/escala` carrega a escala salva | Retorna o formato do `CONTRATO.md`; sem arquivo, 404 `ESCALA_NAO_ENCONTRADA` |
| FR-004 | `POST /api/escala` salva a escala | Grava `saida/escala.json` no formato do contrato |
| FR-005 | `POST /api/escala/verificar` devolve os pontos de atenção | Lista de pontos; escala limpa devolve `[]` |
| FR-006 | `GET /api/contexto` entrega o que a tela precisa | Loja, período e cobertura mínima por dia da semana |
| FR-007 | `verificar.cmd <arquivo>` imprime **só** o JSON dos pontos | Saída é JSON válido, sem texto extra; escala limpa imprime `[]`; erro vai para o stderr com saída ≠ 0 |
| FR-008 | As cinco regras do briefing mais `colaborador_desconhecido` | Um teste por regra, com caso que viola e caso que não viola |

### Regras verificadas

| Regra | `tipo` | `data` | `colaborador` | Detalhe |
|---|---|---|---|---|
| 1 generalizada | `folgas_semana` | segunda da semana | quem | Total de dias trabalhados ≠ carga. Só vale na semana em que a pessoa está disponível nos 7 dias |
| 2 | `dias_seguidos` | o 6º dia seguido | quem | Um item por sequência. Atravessa semanas |
| 3 | `domingo_no_mes` | `null` | quem | Nenhum domingo sem trabalhar no período |
| 4 | `cobertura_minima` | o dia | `null` | Trabalhadores disponíveis do quadro < mínimo do dia da semana |
| 5 | `indisponivel` | o dia | quem | Escalado em férias, antes da admissão ou depois do desligamento |
| extra | `colaborador_desconhecido` | o dia | o ID | Fora do quadro, incluindo o gerente |

## Non-Functional Requirements

- **NFR-001** Só biblioteca padrão do Python. Nenhuma dependência nova.
- **NFR-002** O servidor escuta somente em `127.0.0.1`.
- **NFR-003** Erros no contrato `{ "error": { "code", "detail" } }`, com código do catálogo `CodigoErro`.
- **NFR-004** Verificador determinístico: mesma entrada, mesma saída, ordem estável.
- **NFR-005** `python -m unittest` cobre cada regra e a ida e volta do `escala.json`.
- **NFR-006** Textos de interface e mensagens em português.

## Constraints

- **C1** Respeitar o `CONTRATO.md` para `saida/escala.json` e `verificar.cmd`.
- **C2** O cadastro grava no CSV com o módulo `csv`, sem concatenar texto (as anotações têm vírgula e aspas).
- **C3** Só dados fictícios de `dados/`. Nenhum segredo no repositório.
- **C4** O gerente é filtrado no domínio, não no chamador (ADR-005).

## Edge Cases & Error States

| # | Situação | Comportamento |
|---|---|---|
| E1 | Semana com férias, admissão ou desligamento | Regra 1 não se aplica; regras 2 a 5 continuam |
| E2 | Sequência que atravessa a virada de semana | Um único item, na data do 6º dia |
| E3 | Sequência de 7 dias ou mais | Ainda um item só por sequência |
| E4 | Data no `escala.json` fora do período, ou valor sem lista | Tratada como dia sem ninguém |
| E5 | Arquivo de escala inexistente ou JSON inválido | Erro claro, sem stack trace; saída ≠ 0 na CLI |
| E6 | Loja da escala diferente de `L004` | Erro `LOJA_DESCONHECIDA` |
| E7 | Data em `dados/` fora do padrão ISO | Rejeitada com `DATA_INVALIDA` |
| E8 | Escalar alguém de férias | Gera `indisponivel` **e** o buraco de cobertura daquele dia não é escondido |

## Dependencies

Nenhuma spec. Depende só de `dados/` e do `CONTRATO.md`.

## Out of Scope

- Toda a interface (telas e painel) — spec 3.
- Feriado — spec 2.
- Geração automática de escala — spec 3.
- Autenticação, banco de dados, múltiplas lojas, exclusão de colaborador, edição de colaborador.
