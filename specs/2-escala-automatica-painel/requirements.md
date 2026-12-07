---
name: escala-automatica-painel
status: created
references: ["Spec 1 (1-escala-nivel2)", "Spec 1 / D1", "Spec 1 / D2", "Spec 1 / D4"]
---

# Spec 2 — Escala automática (nível 3) e painel para os funcionários

## Value Delivery

O gerente deixa de montar 11 pessoas × 28 dias à mão. Ele pede uma proposta, o sistema entrega uma escala
**já validada** e ele só ajusta o que quiser. Os funcionários consultam a própria escala numa tela, sem
depender do gerente para perguntar.

Dois problemas que isto resolve:

1. **Montar a escala é caro e propenso a erro.** A spec 1 deixou isso como T7 manual ("a IA propõe a grade e
   o `verificar.cmd` confere, repetindo até dar `[]`"). Esta spec transforma esse procedimento em código.
2. **A escala fica só na mão do gerente.** Sem uma tela, cada funcionário tem que perguntar. O painel resolve
   isso consumindo as rotas que a spec 1 já cria, sem regra nova no front.

## Premissas

| # | Premissa |
|---|---|
| PS1 | O gerador é **determinístico**, sem LLM em runtime. Justificativa: o veredito é do verificador exato da spec 1; sem chave de API (AGENTS regra 6); a banca roda o código e precisa do mesmo resultado sempre. A "IA" da história é o desenvolvimento, registrado nos prompts e no git. |
| PS2 | As preferências vêm de `dados/preferencias.csv` (`colaborador_id`, `dia_semana`). O sistema **não** interpreta `anotacao_do_gerente` por texto livre. |
| PS3 | Preferência é restrição **dura para o gerador** e continua **invisível ao verificador** (spec 1, P1/P1a). Ou seja: a proposta tem que atendê-las; o `verificar.cmd` não as aponta. |
| PS4 | O painel é **read-only**, sem login, servido pela mesma aplicação local (`127.0.0.1`). |
| PS5 | O painel lê `GET /api/escala` e `GET /api/colaboradores` da spec 1. Não ganha rota de escrita. |
| PS6 | Quando não conseguir uma escala válida, o gerador **falha explicitamente** com motivo. Nunca devolve escala inválida. |

## Functional Requirements

| ID | O que | Aceite |
|---|---|---|
| FR-01 | Gerar uma proposta de escala: `POST /api/escala/sugerir` devolve a escala no formato do `CONTRATO.md`, **sem salvar** | A proposta passa em `verificar()` da spec 1 com resultado `[]` e atende `preferencias.csv` |
| FR-02 | Tratar as preferências como restrição dura | Na proposta, C0033 não trabalha às segundas, C0037 às terças e C0031 aos sábados |
| FR-03 | Ser determinístico | Duas chamadas com os mesmos dados produzem escalas idênticas, campo a campo |
| FR-04 | Ter esforço limitado | Existe um orçamento de nós; ao esgotar, devolve falha com motivo, não uma exceção |
| FR-05 | Falhar com diagnóstico útil | A falha diz em que semana/dia/restrição travou (ex.: cobertura de sábado 20/03) |
| FR-06 | Painel read-only da loja: `GET /painel` mostra a escala do período inteiro | A página lista as 11 pessoas e os 28 dias, marcando quem trabalha em cada dia |
| FR-07 | Painel com estado vazio | Sem `saida/escala.json`, o painel mostra mensagem clara, não erro de servidor |
| FR-08 | Painel legível no celular | Em tela estreita a grade continua utilizável (sem rolagem horizontal infinita) |
| FR-09 | O gerente nunca é escalado nem contado | A proposta não contém C0030 em nenhum dia |

## Non-Functional Requirements

- **NFR-01** Só biblioteca padrão do Python (herda spec 1, NFR-01). Nenhuma dependência nova.
- **NFR-02** Gerador puro: `gerar_escala(...) -> Proposta | Falha`, sem I/O e sem ler arquivo. Testável com `unittest`.
- **NFR-03** Termina em até 10 s na instância L004, ou falha com motivo (FR-04).
- **NFR-04** Sem segredo, sem rede externa. Servidor em `127.0.0.1` (herda spec 1, NFR-03).
- **NFR-05** Erros no contrato `{ "error": { "code", "detail" } }` (herda spec 1, NFR-04). Sem `except` genérico.
- **NFR-06** Um único comando sobe servidor e painel, como na spec 1.

## Constraints

- **C1** O veredito é do `verificar()` da spec 1 (D1). Esta spec **não** reimplementa nem altera nenhuma regra.
- **C2** Não altera a spec 1 nem o `verificar.cmd`.
- **C3** Só dados de `dados/`, todos fictícios (AGENTS regra 5). `preferencias.csv` é dado fictício novo.
- **C4** `dados/preferencias.csv` precisa ser documentado em `dados/LEIAME.md`, senão vira dado escondido.

## Edge Cases & Error States

| # | Situação | Comportamento |
|---|---|---|
| E1 | Instância infactível (cobertura impossível) | Falha com motivo e código `SOLVER_SEM_SOLUCAO`. Nada é salvo |
| E2 | Pessoa sem nenhum dia disponível no período | Não entra na grade e não gera falha |
| E3 | Preferências que colidem com a cobertura | Falha com motivo, indicando o dia sem gente |
| E4 | Semana em que a pessoa não está disponível nos 7 dias | Regra 1 isenta; o gerador usa alvo `min(carga, dias disponíveis)` |
| E5 | `saida/escala.json` ausente ou inválido no painel | Estado vazio / mensagem; nada de stack trace na tela |
| E6 | Já existe escala salva | A proposta não sobrescreve. Salvar é ação separada do gerente |
| E7 | Orçamento de nós esgotado | `SOLVER_SEM_SOLUCAO` com diagnóstico da última semana/dia tentado |

## Dependencies

- **Spec 1** (status `created`): domínio, `verificar()`, leitura dos CSV, API e carregar escala.
  Esta spec pode ser escrita agora, mas **só faz sentido implementada depois** dos T2–T5 da spec 1.
- `GET /api/escala` (spec 1, FR-04) e `GET /api/colaboradores` (spec 1, FR-01), para o painel.

## Out of Scope

- LLM em runtime, com ou sem chave de API.
- Otimizar a escala. O gerador busca **uma** solução válida, não a melhor (sem função objetivo, sem equilíbrio
  de fim de semana entre pessoas).
- Editar a escala pelo painel, login, notificação, múltiplas lojas.
- Marcar férias/desligamento no painel (o painel mostra trabalho e folga; o "porquê" fica fora).
- Alterar qualquer regra verificada pela spec 1.
```
