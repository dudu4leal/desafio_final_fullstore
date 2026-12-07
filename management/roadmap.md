# Roadmap

Índice mestre das specs. **Este arquivo é a fonte canônica de status.**

Fluxo (`CONTEXTO-IA.md` §2.1): `proposed` → `planned` → `created` → `verified` → `in-progress` → `implemented`
→ `audited`. `audited` significa pronto e entregue; mudança posterior vira spec nova.

## Specs

| # | Nome | Status | Depende de | Nota |
|---|---|---|---|---|
| 1 | [escala-base](specs/1-escala-base/requirements.md) | `implemented` | — | Código no commit `37a5d60`, 70 testes verdes. Documento escrito **depois** do código: verificação documental pendente |
| 2 | [feriado](specs/2-feriado/requirements.md) | `created` | 1 | Regra nova pedida no desenho do papel |
| 3 | [gerador-e-painel](specs/3-gerador-e-painel/requirements.md) | `created` | 1, 2 | Nível 3 (GERAR), todas as telas e o painel dos funcionários |

```mermaid
flowchart LR
    S1[1 escala-base] --> S2[2 feriado]
    S1 --> S3[3 gerador-e-painel]
    S2 --> S3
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

## Ordem de execução

1. Spec 1 — implementada; faltam `created` → `verified` → `audited`.
2. Spec 2 — pequena e isolada, com teste próprio.
3. Spec 3 — a maior. Só começa depois de 1 e 2 auditadas, porque o gerador precisa do verificador completo.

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
|---|---|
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
