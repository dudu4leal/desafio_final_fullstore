---
name: escala-base
status: implemented
references: [ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-008]
---

# Spec 1 — Escala base: domínio, regras, API e verificação

> **Documento escrito depois do código.** A implementação está no commit `37a5d60` e a suíte passa. Este
> arquivo regulariza a dívida: a partir daqui a spec passa a ser a descrição auditável do que existe.

## Value Delivery

O gerente consegue cadastrar os colaboradores e guardar a escala do período num arquivo com formato fixo, e o
sistema responde, por comando de linha, exatamente quais regras do briefing a escala quebra. Uma única função
implementa as regras, então a conferência por comando e a que a tela da spec 3 usará nunca discordam.

A tela em si nasce na spec 3: esta spec entrega o domínio, os dados, as regras e a API que ela consome.

## Premissas

| # | Premissa |
|---|---|
| P1 | `dados/` é a fonte de dados. Não há banco. Cadastrar acrescenta uma linha em `colaboradores.csv` |
| P2 | O gerente (cargo `gerente`, sem diferenciar maiúsculas) **não** entra na escala nem na cobertura. Qualquer outro cargo entra, inclusive `Vendedora` |
| P3 | A carga semanal é um dado de cada pessoa (`dias_trabalho_semana`, vazio = 5). A regra "5x2 para todos" do briefing virou "N dias por pessoa", por causa do Otávio (4x3) |
| P4 | As anotações do gerente são **preferências**, não regras. O verificador não as avalia |
| P5 | ID fora do cadastro, ou o do gerente, gera o tipo novo `colaborador_desconhecido` |
| P6 | Data fora de `AAAA-MM-DD` é **rejeitada com mensagem**, não corrigida em silêncio |
| P7 | Dia em que a pessoa não está disponível conta como dia sem trabalho nas regras 1, 2 e 3 |
| P8 | O período da escala vem dos campos `inicio` e `fim` do arquivo, não de uma constante do sistema |

## Functional Requirements

| ID | O que | Aceite | Valor |
|---|---|---|---|
| FR-001 | `GET /api/colaboradores` lista o quadro | 200 com todos os colaboradores **não-gerentes** (11 na carga atual de `dados/`), ordenados por `id` crescente | V1 |
| FR-002 | `POST /api/colaboradores` cadastra | 201 com o colaborador criado e linha acrescentada no CSV. ID repetido, data inválida, carga fora de 1–6 ou campo obrigatório ausente devolve 422 com código | V1 |
| FR-003 | `GET /api/escala` carrega a escala salva | 200 no formato do `CONTRATO.md`; sem arquivo, 404 `ESCALA_NAO_ENCONTRADA` | V1 |
| FR-004 | `POST /api/escala` salva a escala | 200 e grava `saida/escala.json` no formato do contrato, lido de volta sem perda | V1 |
| FR-005 | `POST /api/escala/verificar` devolve os pontos de atenção | 200 com lista de pontos, cada um com `tipo`, `data`, `colaborador` e `mensagem`; escala limpa devolve `[]` | V2 |
| FR-006 | `GET /api/contexto` entrega o que a tela precisa | 200 com `loja` (`id`, `nome`), `periodo` (`inicio`, `fim`) e `cobertura` (as sete chaves `seg`…`dom`) | V1, V2 |
| FR-007 | `verificar.cmd <arquivo>` imprime **só** o JSON dos pontos | stdout é JSON válido e nada mais; escala limpa imprime `[]`; erro vai para o stderr com saída ≠ 0 | V6 |
| FR-008 | As cinco regras do briefing mais `colaborador_desconhecido` | Um teste por regra, com caso que viola e caso que não viola | V2 |
| FR-009 | O servidor serve os arquivos estáticos de `frontend/` | 200 com o tipo da extensão para arquivo existente dentro de `frontend/`; 404 `ROTA_DESCONHECIDA` para caminho fora dela, inclusive com `..`, e para arquivo inexistente. O caso 200 é provado na spec 3, que cria a pasta | V1 |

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
  Exceção não prevista vira 500 `ERRO_INTERNO`, com o traceback apenas no stderr do servidor.
- **NFR-004** Verificador determinístico: mesma entrada, mesma saída, na mesma ordem.
- **NFR-005** `python -m unittest` cobre cada regra e a ida e volta do `escala.json`, e roda em menos de 5 s.
- **NFR-006** Textos de interface e mensagens de erro em português.

## Constraints

- **C1** Respeitar o `CONTRATO.md` para `saida/escala.json` e `verificar.cmd`.
- **C2** O cadastro grava no CSV com o módulo `csv`, sem concatenar texto (as anotações têm vírgula e aspas).
- **C3** Só dados fictícios de `dados/`. Nenhum segredo no repositório.
- **C4** O gerente é filtrado no domínio, não no chamador (ADR-005).
- **C5** Nenhum arquivo fora de `frontend/` é servido, mesmo com caminho relativo malicioso (FR-009).

## Edge Cases & Error States

| # | Situação | Comportamento |
|---|---|---|
| E1 | Semana com férias, admissão ou desligamento | Regra 1 não se aplica; regras 2 a 5 continuam |
| E2 | Sequência que atravessa a virada de semana | Um único item, na data do 6º dia |
| E3 | Sequência de 7 dias ou mais | Ainda um item só por sequência |
| E4 | Data no `escala.json` fora do período, ou valor sem lista | Tratada como dia sem ninguém |
| E5 | Arquivo de escala inexistente | stderr com `ESCALA_NAO_ENCONTRADA`, saída 1, sem stack trace |
| E6 | Loja da escala diferente de `L004` | stderr com `LOJA_DESCONHECIDA`; na API, 404 com o mesmo código |
| E7 | Data em `dados/` fora do padrão ISO | `DATA_INVALIDA`, apontando o arquivo e o campo |
| E8 | Escalar alguém de férias | Gera `indisponivel` **e** o buraco de cobertura daquele dia não é escondido |
| E9 | JSON do corpo inválido na API | 400 `JSON_INVALIDO` |
| E10 | Método HTTP não previsto na rota | 501, resposta padrão do `http.server`; nenhuma rota é alterada por engano |
| E11 | Caminho de estático com `..` ou fora de `frontend/` | 404 `ROTA_DESCONHECIDA`, sem revelar o sistema de arquivos |

## Dependencies

- Nenhuma spec anterior. Depende de `dados/` e do `CONTRATO.md`.
- **Dependência de fatia vertical:** o fluxo completo (tela → API → dados → resposta) só fecha com a **spec 3**,
  que entrega o `frontend/`. Sem ela, esta spec é verificável por `curl` e por `verificar.cmd`.

## Rastreabilidade

| Valor | Requisitos que o entregam |
|---|---|
| V1 — a escala sai da planilha | FR-001, FR-002, FR-003, FR-004, FR-006, FR-009 |
| V2 — o sistema diz o que está errado | FR-005, FR-006, FR-008 |
| V6 — a entrega é verificável | FR-007 |

## Out of Scope

- O conteúdo das telas e o painel dos funcionários — spec 3.
- Feriado — spec 2.
- Geração automática de escala — spec 3.
- Autenticação, banco de dados, múltiplas lojas, exclusão de colaborador, edição de colaborador.
