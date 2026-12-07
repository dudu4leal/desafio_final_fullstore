---
name: gerador-e-painel
status: verified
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

## Functional Requirements

| ID | O que | Aceite |
|---|---|---|
| FR-001 | Gerar proposta: `POST /api/escala/sugerir` | Devolve a escala no formato do `CONTRATO.md` **sem salvar**, e a proposta passa em `verificar()` com `[]` |
| FR-002 | Preferências como restrição dura | Na proposta, C0033 não trabalha às segundas, C0037 às terças e C0031 aos sábados |
| FR-003 | Determinismo | Duas chamadas com os mesmos dados produzem a mesma escala, campo a campo |
| FR-004 | Esforço limitado e falha explícita | Orçamento de nós; ao esgotar, 409 `SOLVER_SEM_SOLUCAO` com diagnóstico de onde travou |
| FR-005 | Cadastro em duas etapas | Passo 1: dados do colaborador. Passo 2: dias e carga semanal. Só então grava |
| FR-006 | Listagem com ações | Alterar, desligar e trocar dia de cada colaborador, com confirmação antes de gravar |
| FR-007 | Grade com **EDIT** e **GERAR** | Clique na célula marca ou desmarca; GERAR preenche a grade com a proposta |
| FR-008 | Salvar em `saida/escala.json` | O arquivo salvo é lido de volta sem perda e no formato do contrato |
| FR-009 | Painel dos funcionários | Página somente leitura com a escala do período inteiro, servida em `/painel` |
| FR-010 | Painel com estado vazio | Sem escala salva, mostra mensagem clara, não erro de servidor |
| FR-011 | Painel legível no celular | Layout utilizável em tela estreita |
| FR-012 | Entrega verificável | `verificar.cmd saida\escala.json` imprime `[]` |

### Endpoints novos

| Método | Rota | O que faz |
|---|---|---|
| POST | `/api/escala/sugerir` | Gera a proposta; não grava |
| PUT | `/api/colaboradores/<id>` | Altera dados ou desliga (com `data_desligamento`) |
| GET | `/painel` | Página somente leitura dos funcionários |

## Non-Functional Requirements

- **NFR-001** Só biblioteca padrão do Python (ADR-003).
- **NFR-002** Gerador puro: recebe dados, devolve proposta ou falha; sem I/O e sem relógio.
- **NFR-003** Termina em até 10 s na instância L004, ou falha com motivo.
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
| E7 | Painel sem escala salva | Estado vazio, sem stack trace |
| E8 | Alterar colaborador para ID inexistente | 404 `COLABORADOR_NAO_ENCONTRADO` |
| E9 | Desligar colaborador que já tem escala | Permitido; a verificação passa a acusar `indisponivel` depois da data |

## Dependencies

- **Spec 1** (`implemented`): domínio, regras, dados, API.
- **Spec 2** (quando `audited`): feriados, porque o gerador precisa deles.

## Out of Scope

- Otimizar a escala. O gerador busca **uma** solução válida, não a melhor: sem equilíbrio de fins de semana
  entre pessoas e sem função objetivo.
- LLM em runtime, com ou sem chave de API.
- Login, notificação, múltiplas lojas.
- Editar a escala pelo painel do funcionário.
- Marcar férias ou desligamento no painel.
