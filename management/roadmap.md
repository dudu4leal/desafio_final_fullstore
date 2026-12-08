# Roadmap

Índice mestre das specs. **Este arquivo é a fonte canônica de status.**

Fluxo (`CONTEXTO-IA.md` §2.1): `proposed` → `planned` → `created` → `verified` → `in-progress` → `implemented`
→ `audited`. `audited` significa pronto e entregue; mudança posterior vira spec nova.

## Specs

| # | Name | Status | References |
|---|---|---|---|
| 1 | [escala-base](specs/1-escala-base/requirements.md) | audited | ADR-001…005, ADR-008 |
| 2 | [feriado](specs/2-feriado/requirements.md) | audited | 1, ADR-006 |
| 3 | [gerador-e-painel](specs/3-gerador-e-painel/requirements.md) | audited | 1, 2, ADR-007 |
| 4 | [gerador-cotas](specs/4-gerador-cotas/requirements.md) | audited | 3, ADR-007 |

```mermaid
flowchart LR
    S1[1 escala-base] --> S2[2 feriado]
    S1 --> S3[3 gerador-e-painel]
    S2 --> S3
    S3 --> S4[4 gerador-cotas]
```

## Escopo de cada spec

**1 — escala-base.** Domínio, leitura e escrita dos arquivos, as cinco regras do briefing, casos de uso, API
HTTP e `verificar.cmd`. Sem tela: toda a interface nasce na spec 3.

**2 — feriado.** `dados/feriados.csv` com 26/03/2027 (Sexta-feira Santa), tipo novo `feriado` no verificador,
feriado fora da conta de cobertura mínima e dia de feriado contando como dia sem trabalho nas regras 1, 2 e 3.

**3 — gerador-e-painel.** O motor do papel: gerar uma escala válida (botão **GERAR**), com as preferências do
gerente como restrição dura e falha explícita quando não fechar. Mais o cadastro em duas etapas, as ações de
listagem (alterar, desligar, trocar dia), a grade com **EDIT** e **GERAR**, o painel somente leitura dos
funcionários e o `saida/escala.json` válido.

**4 — gerador-cotas.** Troca o mecanismo de busca para o gerador resolver a L004 sozinho: o domingo de folga
passa a ser escolhido pela maior vaga, e cada semana fixa a cota de trabalho por dia antes de escolher pessoas.
A borda, as telas e as regras não mudam.

## Ordem de execução

1. Spec 1 — auditada. O código está em `37a5d60` e a suíte em `test_servidor.py` cobre HTTP de ponta a ponta.
2. Spec 2 — auditada (calendário, regra e contexto).
3. Spec 3 — auditada. O GERAR resolve a L004 (`POST /api/escala/sugerir` responde 200 em 2,8 s) e a escala
   entregue passou a ser produzida pelo gerador. A auditoria achou quatro divergências (duas de documentação, uma de
   cobertura de teste e uma de tela) e todas foram corrigidas.
4. Spec 4 — auditada: cotas de dia antes da escolha das pessoas, memoização de arraste, poda pelo arraste que a
   semana seguinte aceita e orçamento por rotação de domingo. É o mecanismo que roda hoje e o que faz o GERAR
   fechar a L004 em 2,8 s. A auditoria corrigiu dois parâmetros mortos, três lacunas de teste e quatro divergências
   de documentação.

## Restrições que valem para todas as specs

- **Contrato externo** (`CONTRATO.md`): `saida/escala.json` no formato `loja`/`inicio`/`fim`/`trabalham`;
  `verificar.cmd` imprime **só JSON** e `[]` quando a escala está limpa.
- **Biblioteca padrão do Python**, sem dependência nova. Servidor só em `127.0.0.1`.
- **Sem segredo no repositório** e **só dados fictícios** de `dados/` (AGENTS regras 5 e 6).
- **O gerente (C0030) não entra na escala nem na cobertura.**
- **Commits pequenos em português**, sem reescrever histórico (AGENTS regras 1 e 2).
- O `DECISOES.md` é do participante: a IA não escreve nele.

## Documentos de apoio

| Arquivo | Conteúdo |
|---|---|---|---|
| [vision.md](vision.md) | Por que o sistema existe, em V1…V6 |
| [arch.md](arch.md) | Camadas, componentes, contratos e fluxo |
| [adr.md](adr.md) | Decisões de arquitetura |
| [lessons.md](lessons.md) | O que custou tempo e a regra que evita repetir |
| [budget.md](budget.md) | Consumo por sessão (ainda não medido) |

## Definition of Done do projeto

- [ ] `python -m unittest` verde
- [ ] `verificar.cmd saida\escala.json` imprime `[]`
- [ ] `saida/escala.json` presente e no formato do contrato
- [ ] Servidor sobe e a tela do lojista funciona
- [ ] Painel dos funcionários mostra a escala
- [ ] `git status` revisado antes de cada commit
