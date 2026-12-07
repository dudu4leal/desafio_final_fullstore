---
name: feriado
status: created
---

# Design — Feriado

## Design Approach

Um tipo do domínio (`Feriados`) que responde "este dia é feriado e como se chama", e nada mais. `verificar()`
recebe esse tipo como parâmetro opcional, e quatro pontos do verificador passam a consultá-lo:

1. uma regra nova (`feriado`);
2. a regra 4 deixa de cobrar cobertura num dia fechado;
3. `trabalhou()` passa a devolver falso em feriado, o que resolve as regras 1, 2 e 3 de uma vez;
4. a regra 1 é isentada quando a semana não tem dias abertos suficientes.

O ponto central é o ADR-006: **feriado não entra em `Disponibilidade`**. Se entrasse, toda semana com feriado
ficaria isenta da regra 1 sem ninguém ter decidido isso.

## Architecture Decisions

| ADR | Efeito nesta spec |
|---|---|
| ADR-006 | `Feriados` separado de `Disponibilidade`; feriado zera cobertura e quebra sequência |
| ADR-002 | A regra nova entra em `regras.py`, não na API |
| ADR-004 | O calendário é um CSV em `dados/`, como os outros |
| ADR-001 | O tipo vive em `dominio/modelo.py`; a leitura, em `dados.py` |

## Component / Module Breakdown

| Módulo | Mudança |
|---|---|
| `backend/dominio/modelo.py` | `Feriado` (`data`, `nome`) e `Feriados` (`__contains__`, `nome()`) |
| `backend/dominio/regras.py` | `_feriado()`; `trabalhou()` recebe `feriados`; regra 1 isenta por dias abertos; regra 4 pula feriado |
| `backend/dados.py` | `carregar_feriados(caminho)` |
| `backend/servico.py` | `Caminhos.feriados`; carrega e passa em `verificar_escala`; expõe em `contexto` |
| `dados/feriados.csv` | Novo: `data,nome` com `2027-03-26,Sexta-feira Santa` |
| `dados/LEIAME.md` | Linha documentando o arquivo |

## Data Flow

```
verificar_escala
  → dados.carregar_feriados(dados/feriados.csv)  → list[Feriado]
  → Feriados([...])                              → consulta por dia
  → regras.verificar(escala, quadro, disp, cobertura, feriados)
```

`verificar()` mantém `feriados=None` como padrão para não quebrar chamador nem teste antigo (C1).

## Regras afetadas, uma a uma

| Regra | Antes | Depois |
|---|---|---|
| 1 `folgas_semana` | conta dias escalados; isenta se a pessoa não está disponível nos 7 dias | conta **trabalho de fato**; isenta também se `dias_abertos < carga` |
| 2 `dias_seguidos` | sequência quebra em folga ou indisponibilidade | quebra também em feriado |
| 3 `domingo_no_mes` | domingo indisponível conta como folga | domingo de feriado conta como folga |
| 4 `cobertura_minima` | todo dia é cobrado | feriado não é cobrado |
| nova `feriado` | — | quem estiver escalado gera ponto, com o nome do feriado |

## File / Module Layout

```
dados/
  feriados.csv            # novo
  LEIAME.md               # +1 linha
backend/
  dominio/modelo.py       # + Feriado, + Feriados
  dominio/regras.py       # + _feriado, trabalhou(x2), regra1, regra4
  dados.py                # + carregar_feriados
  servico.py              # + Caminhos.feriados, + contexto
  tests/test_feriado.py   # novo
```

## Testing Strategy (`python -m unittest`)

| # | Teste | Espera |
|---|---|---|
| 1 | Ler o CSV real | 1 feriado, `2027-03-26` |
| 2 | CSV com data `26/03/2027` | `DATA_INVALIDA` |
| 3 | CSV só com cabeçalho | lista vazia, sem erro |
| 4 | Alguém escalado no feriado | ponto `feriado` com a data e o colaborador |
| 5 | Feriado sem ninguém escalado e cobertura alta | **nenhum** `cobertura_minima` no dia |
| 6 | Sequência de 6 dias com feriado no meio | nenhum `dias_seguidos` |
| 7 | Domingo de feriado, pessoa escalada nos outros domingos | sem `domingo_no_mes` |
| 8 | Semana com 3 feriados e carga 5 | sem `folgas_semana` |
| 9 | `contexto()` | traz `feriados` com data e nome |

## Riscos

- **Isenção da regra 1 ampla demais.** Uma semana com feriado na sexta ainda tem 6 dias abertos, então a regra
  continua valendo. Só é isentada quando a conta fica impossível, e isso é testado (teste 8).
- **Feriado esquecido no CSV.** O sistema não avisa que existe feriado não cadastrado; é dado de entrada.
  Documentado no `dados/LEIAME.md`.
- **Efeito na spec 3.** O gerador precisa respeitar feriado ao distribuir folgas. Por isso FR-006 expõe os
  feriados no contexto antes de a spec 3 começar.
