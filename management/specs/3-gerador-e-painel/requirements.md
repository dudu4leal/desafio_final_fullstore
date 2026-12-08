---
name: gerador-e-painel
status: audited
references: [ADR-002, ADR-003, ADR-007]
---

# Spec 3 — Gerador de escala, telas e painel dos funcionários

## Value Delivery

O desenho no papel pede três coisas que ainda não existem: o botão **GERAR**, que monta a escala
automaticamente; as telas de cadastro e de listagem com ações sobre cada pessoa; e uma tela em que o funcionário
vê a própria escala sem perguntar ao gerente.

Entregar isso resolve os dois problemas mais caros do gerente: montar 11 pessoas × 28 dias à mão, e ser
interrompido para dizer em que dia cada um trabalha.

## Premissas

| # | Premissa |
|---|---|
| PS1 | O gerador é **determinístico**, sem LLM em runtime (ADR-007). A "IA" do projeto é o desenvolvimento assistido, registrado no git e nos prompts |
| PS2 | As preferências vêm de `dados/preferencias.csv` (`colaborador_id`, `dia_semana`). O sistema **não** interpreta `anotacao_do_gerente` por texto |
| PS3 | Preferência é restrição **dura para o gerador** e continua **invisível ao verificador** |
| PS4 | O gerador não tem autoridade para declarar a escala válida: quem aprova é `verificar()` (ADR-002) |
| PS5 | Quando não conseguir, o gerador **falha com o motivo**. Nunca devolve escala inválida |
| PS6 | O painel dos funcionários é somente leitura, sem login, servido pela mesma aplicação local |
| PS7 | Toda a interface nasce nesta spec, inclusive a tela do lojista que a spec 1 deixou de fora |
| PS8 | O gerador só busca **uma** solução válida. Não otimiza, não equilibra fins de semana, não tem função objetivo |
| PS9 | Feriado **não é folga de ninguém**: o dia simplesmente não tem ninguém escalado, e não entra na contagem de dias trabalhados nem de folgas |

## Functional Requirements

| ID | O que | Aceite | Valor |
|---|---|---|---|
| FR-001 | Gerar proposta: `POST /api/escala/sugerir` | 200 com a escala no formato do `CONTRATO.md`, **sem salvar** `saida/escala.json`. A proposta passa em `verificar()` com `[]` e em `preferencias_atendidas()` com lista vazia | V4 |
| FR-002 | Preferências como restrição dura | Na proposta, C0033 não trabalha às segundas, C0037 às terças e C0031 aos sábados | V4 |
| FR-003 | Determinismo | Duas chamadas com os mesmos dados devolvem JSON idêntico, campo a campo, na mesma ordem | V4 |
| FR-004 | Falha explícita com diagnóstico | Quando não encontra solução, orçamento esgotado ou proposta reprovada, responde 409 `SOLVER_SEM_SOLUCAO` com `detail` citando a semana, o dia e a restrição que travou | V4 |
| FR-005 | Cadastro em duas etapas | Passo 1 pede ID, nome, cargo, admissão e desligamento; passo 2 mostra os dias da semana e é dele que sai a carga: `dias_trabalho_semana` é o número de dias marcados, e sem marcação vale 5. Os dias marcados não são gravados, porque o domínio não tem dia fixo por pessoa (P3 da spec 1, PS2). O `POST /api/colaboradores` é único e acontece ao concluir o passo 2; abandonar no passo 1 não grava nada | V4 |
| FR-006 | Listagem com ações | `PUT /api/colaboradores/<id>` com corpo válido devolve 200 e altera **uma** linha do CSV; ID inexistente devolve 404 `COLABORADOR_NAO_ENCONTRADO`; `data_desligamento` anterior à admissão devolve 422 `DATA_INVALIDA`. Desligar é a mesma rota com a data preenchida | V4 |
| FR-007 | Grade com **EDIT** e **GERAR** | EDIT altera **só o estado da grade na tela**, sem requisição de escrita; GERAR preenche a grade com a proposta e também não grava; só Salvar chama `POST /api/escala`. O rodapé mostra `escalados/mínimo` e `—` no dia de feriado | V4 |
| FR-008 | Salvar em `saida/escala.json` | O arquivo salvo é lido de volta sem perda e no formato do contrato | V4 |
| FR-009 | Painel dos funcionários | `GET /painel` devolve 200 com a escala do período inteiro, sem nenhuma ação de escrita disponível na página | V5 |
| FR-010 | Painel com estado vazio | Sem `saida/escala.json`, `GET /painel` devolve 200 e a página mostra a mensagem "Nenhuma escala publicada ainda." | V5 |
| FR-011 | Painel legível no celular | A página tem `viewport` e a 360 px de largura não há rolagem horizontal da página; a grade pode rolar dentro do próprio container | V5 |
| FR-012 | Entrega verificável | `verificar.cmd saida\escala.json` imprime `[]` | V6 |
| FR-013 | Ler `dados/preferencias.csv` | Devolve `list[Preferencia]` na ordem do arquivo. Dia fora de `seg`..`dom` ou `colaborador_id` vazio devolve 422 `PREFERENCIA_INVALIDA` | V4 |

### Endpoints novos

| Método | Rota | O que faz |
|---|---|---|
| POST | `/api/escala/sugerir` | Gera a proposta; não grava |
| PUT | `/api/colaboradores/<id>` | Altera dados ou desliga (com `data_desligamento`) |
| GET | `/painel` | Página somente leitura dos funcionários |

## Non-Functional Requirements

- **NFR-001** Só biblioteca padrão do Python (ADR-003).
- **NFR-002** Gerador puro: recebe dados, devolve proposta ou falha; sem I/O e sem relógio.
- **NFR-003** `POST /api/escala/sugerir` na instância L004 termina em até 10 s, ou falha com motivo.
- **NFR-004** Sem segredo e sem rede externa. Servidor em `127.0.0.1`.
- **NFR-005** Erros no contrato `{ "error": { "code", "detail" } }`.
- **NFR-006** Nenhuma regra de negócio no front.

## Constraints

- **C1** Não altera o veredito da spec 1: o gerador é aprovado por `verificar()`, não reimplementa regra.
- **C2** Respeita o feriado da spec 2: ninguém escalado em dia fechado.
- **C3** Só dados fictícios de `dados/`; `preferencias.csv` documentado em `dados/LEIAME.md`.
- **C4** A proposta não sobrescreve escala salva: salvar é ação separada do gerente.

## Edge Cases & Error States

| # | Situação | Comportamento |
|---|---|---|
| E1 | Instância infactível | 409 `SOLVER_SEM_SOLUCAO`, nada é salvo |
| E2 | Pessoa sem nenhum dia disponível no período | Fora da grade, sem gerar falha |
| E3 | Preferências que colidem com a cobertura | Falha com o dia sem gente no diagnóstico |
| E4 | Semana em que a pessoa não está disponível nos 7 dias | Regra 1 isenta; alvo do gerador é `min(carga, dias disponíveis)` |
| E5 | Semana com feriado | Feriado fora da capacidade; alvo é `min(carga, dias abertos)` |
| E6 | Orçamento esgotado | Mesma falha de E1, com a última semana/dia tentado |
| E7 | Painel sem escala salva | 200 com estado vazio, sem stack trace |
| E8 | Alterar colaborador para ID inexistente | 404 `COLABORADOR_NAO_ENCONTRADO` |
| E9 | Desligar colaborador que já tem escala | Permitido; a verificação passa a acusar `indisponivel` depois da data |
| E10 | Proposta gerada que reprova em `verificar()` ou nas preferências | 409 `SOLVER_SEM_SOLUCAO`, com a regra ou a preferência que reprovou no `detail`. Nunca 200 |
| E11 | `preferencias.csv` com dia desconhecido | 422 `PREFERENCIA_INVALIDA` |
| E12 | Domingo que é feriado | A regra 3 já está satisfeita para todos; ninguém recebe domingo pré-atribuído nesse dia |

## Dependencies

- **Spec 1** (`audited`): domínio, regras, dados e API.
- **Spec 2** (`audited`): feriados, usados pelo gerador e pela grade.
- **Fatia vertical:** esta spec fecha o caminho completo — tela → API → dados → resposta → tela — porque é ela
  que cria o `frontend/`.

## Rastreabilidade

| Valor | Requisitos que o entregam |
|---|---|
| V4 — o gerente não monta a escala à mão | FR-001 a FR-008, FR-013 |
| V5 — o funcionário consulta a própria escala | FR-009, FR-010, FR-011 |
| V6 — a entrega é verificável | FR-012 |

## Out of Scope

- Otimizar a escala. Sem equilíbrio de fins de semana entre pessoas e sem função objetivo (PS8).
- LLM em runtime, com ou sem chave de API.
- Login, notificação, múltiplas lojas.
- Editar a escala pelo painel do funcionário.
- Marcar férias ou desligamento no painel.
