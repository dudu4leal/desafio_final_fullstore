# Roadmap

Índice mestre das specs do sistema de escala. **Este arquivo é a fonte canônica de status.**

Fluxo (CONTEXTO-IA §2.1): `planned` → `created` → `verified` → `in-progress` → `implemented` → `audited`.
`audited` significa pronto e entregue; mudança posterior vira spec nova.

## Specs

| # | Nome | Status | Depende de | Nota |
|---|---|---|---|---|
| 1 | [escala-base](specs/1-escala-base/requirements.md) | `implemented` | — | Código pronto (commit `37a5d60`) **sem spec**: regularização pendente |
| 2 | [feriado](specs/2-feriado/requirements.md) | `planned` | 1 | Regra de negócio nova pedida no desenho do papel |
| 3 | [gerador-e-painel](specs/3-gerador-e-painel/requirements.md) | `planned` | 1, 2 | Nível 3 (botão GERAR) e tela para os funcionários |

```mermaid
flowchart LR
    S1[1 escala-base] --> S2[2 feriado]
    S1 --> S3[3 gerador-e-painel]
    S2 --> S3
```

## Escopo de cada spec

**1 — escala-base.** Cadastrar e listar colaboradores, montar a escala à mão, verificar as cinco regras do
briefing, salvar e carregar `saida/escala.json`, `verificar.cmd` e a tela do lojista.
Código já existe; falta o documento que o descreva e o torne auditável.

**2 — feriado.** `dados/feriados.csv`, tipo novo `feriado` no verificador, feriado fora da conta de cobertura
mínima e dia de feriado contando como dia sem trabalho nas regras 1, 2 e 3.

**3 — gerador-e-painel.** O motor do papel: gerar uma escala válida (botão **GERAR**), respeitando as
preferências do gerente como restrição dura e falhando de forma explícita quando não fechar. Mais o cadastro em
duas etapas, as ações de listagem (alterar, desligar, trocar dia), o **EDIT** da grade e o painel read-only
para os funcionários.

## Restrições que valem para todas as specs

- **Contrato externo** (`CONTRATO.md`): `saida/escala.json` no formato `loja`/`inicio`/`fim`/`trabalham`;
  `verificar.cmd` imprime **só JSON** e `[]` quando a escala está limpa.
- **Biblioteca padrão do Python**, sem dependência nova. Servidor só em `127.0.0.1`.
- **Sem segredo no repositório** e **só dados fictícios** de `dados/` (AGENTS regras 5 e 6).
- **O gerente (C0030) não entra na escala nem na cobertura.**
- **Commits pequenos em português**, sem reescrever histórico (AGENTS regras 1 e 2).
- O `DECISOES.md` é do participante: a IA não escreve nele.

## Definition of Done do projeto

- [ ] `python -m unittest` verde
- [ ] `verificar.cmd saida\escala.json` imprime `[]`
- [ ] `saida/escala.json` presente e no formato do contrato
- [ ] Servidor sobe e a tela do lojista funciona
- [ ] Painel dos funcionários mostra a escala
- [ ] `git status` revisado antes de cada commit
