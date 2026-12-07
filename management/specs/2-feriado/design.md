---
name: feriado
status: audited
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

## Entidades e tipos

| Tipo | Campos | Regras e operações |
|---|---|---|
| `Feriado` | `data: date`, `nome: str` | Imutável. `nome` não pode ser vazio (a leitura recusa) |
| `Feriados` | interno: `dict[date, str]` | Construído com `Feriados(feriados: Sequence[Feriado] = ())`. `__contains__(dia: date) -> bool`; `nome(dia: date) -> str` devolve `""` para dia que não é feriado. Data repetida na entrada: a última vence |

## Interfaces públicas

| Módulo | Função / tipo | Assinatura |
|---|---|---|
| `dominio.modelo` | `Feriado` | `(data: date, nome: str)` |
| `dominio.modelo` | `Feriados` | `(feriados: Sequence[Feriado] = ())` com `__contains__` e `nome` |
| `dominio.regras` | `verificar` | `(escala, quadro, disponibilidade, cobertura, feriados: Feriados \| None = None) -> list[Ponto]` |
| `dominio.regras` | `trabalhou` | `(escalados, dia, colaborador_id, disponibilidade, feriados: Feriados) -> bool` |
| `dados` | `carregar_feriados` | `(caminho: Path) -> list[Feriado]` |
| `servico` | `Caminhos.feriados` | propriedade que devolve `raiz / "dados" / "feriados.csv"` |
| `servico` | `verificar_escala` | passa `Feriados(carregar_feriados(...))` para `verificar` |
| `servico` | `contexto` | passa a devolver a chave `feriados` |

## Component / Module Breakdown

| Módulo | Mudança |
|---|---|
| `backend/erros.py` | nova constante `CodigoErro.FERIADO_INVALIDO` |
| `backend/dominio/modelo.py` | `Feriado` (`data`, `nome`) e `Feriados` (`__contains__`, `nome`) |
| `backend/dominio/regras.py` | `_feriado()`; `trabalhou()` recebe `feriados`; regra 1 isenta por dias abertos; regra 4 pula feriado |
| `backend/dados.py` | `carregar_feriados(caminho)` |
| `backend/servico.py` | `Caminhos.feriados`; carrega e passa em `verificar_escala`; expõe em `contexto` |
| `dados/feriados.csv` | Novo: `data,nome` com `2027-03-26,Sexta-feira Santa` |
| `dados/LEIAME.md` | Linha documentando o arquivo |

## Tratamento de erro

| Operação | Código | Status | Quando |
|---|---|---|---|
| `carregar_feriados` | `ARQUIVO_AUSENTE` | 404 | `dados/feriados.csv` não existe (E6) |
| `carregar_feriados` | `CABECALHO_INVALIDO` | 422 | falta a coluna `data` ou `nome` |
| `carregar_feriados` | `DATA_INVALIDA` | 422 | `data` fora de `AAAA-MM-DD` ou data inexistente |
| `carregar_feriados` | `FERIADO_INVALIDO` | 422 | `nome` vazio (E8) |

## Data Flow

```
verificar_escala
  → dados.carregar_feriados(dados/feriados.csv)  → list[Feriado]
  → Feriados([...])                              → consulta por dia
  → regras.verificar(escala, quadro, disp, cobertura, feriados)
  → pontos ordenados por (data, tipo, colaborador)
```

```
contexto
  → dados.carregar_feriados(...)  → list[Feriado]
  → { "loja": ..., "periodo": ..., "cobertura": ..., "feriados": [ {"data", "nome"} ] }
```

`contexto` devolve o calendário inteiro, sem filtrar pelo período: é o calendário da loja, não o recorte da escala.

```
verificar.cmd <arquivo>
  → cli.main → servico.verificar_escala  (mesmo caminho acima)
  → json.dumps(pontos, ensure_ascii=True) → stdout
```

`verificar()` mantém `feriados=None` como padrão para não quebrar chamador nem teste antigo (C1).

## Regras afetadas, uma a uma

| Regra | Antes | Depois |
|---|---|---|
| 1 `folgas_semana` | conta dias escalados; isenta se a pessoa não está disponível nos 7 dias | conta **trabalho de fato**; isenta também se `dias_abertos < carga` |
| 2 `dias_seguidos` | sequência quebra em folga ou indisponibilidade | quebra também em feriado |
| 3 `domingo_no_mes` | domingo indisponível conta como folga | domingo de feriado conta como folga |
| 4 `cobertura_minima` | todo dia é cobrado | feriado não é cobrado |
| nova `feriado` | — | todo ID escalado no dia gera ponto; ID fora do quadro aparece como o próprio ID na mensagem |

`_feriado` percorre **todos** os IDs escalados no dia, inclusive ID desconhecido e o gerente. Ela roda depois de
`_desconhecido`, e a ordenação final por `(data, tipo, colaborador)` garante que um mesmo dia possa ter
`colaborador_desconhecido` e `feriado` para o mesmo ID, nessa ordem alfabética de tipo. O ponto `feriado` é independente dos demais: escalar alguém de férias num
feriado gera `feriado` **e** `indisponivel`; escalar no feriado sem fechar a carga gera `feriado` **e**
`folgas_semana`. Nenhum ponto esconde o outro.

## File / Module Layout

```
dados/
  feriados.csv            # novo
  LEIAME.md               # +1 linha
backend/
  erros.py                # + FERIADO_INVALIDO
  dominio/modelo.py       # + Feriado, + Feriados
  dominio/regras.py       # + _feriado, trabalhou(x2), regra1, regra4
  dados.py                # + carregar_feriados
  servico.py              # + Caminhos.feriados, + contexto
  tests/
    test_feriado.py       # novo
    test_servico.py       # + teste do contexto com feriados
```

## Testing Strategy (`python -m unittest`)

| # | Teste | Espera |
|---|---|---|
| 1 | Ler o CSV real | 1 feriado, `2027-03-26`, nome `Sexta-feira Santa` |
| 2 | CSV com data `26/03/2027` | `DATA_INVALIDA` |
| 3 | CSV só com cabeçalho | lista vazia, sem erro |
| 4 | CSV ausente | `ARQUIVO_AUSENTE` |
| 5 | CSV com `nome` vazio | `FERIADO_INVALIDO` |
| 6 | CSV com a mesma data duas vezes | uma entrada, com o último nome |
| 7 | Alguém escalado no feriado | ponto `feriado` com data, colaborador e a mensagem exata de FR-002a |
| 8 | ID desconhecido escalado no feriado | ponto `feriado` com o ID na mensagem, além de `colaborador_desconhecido` |
| 9 | Feriado sem ninguém escalado e cobertura alta | **nenhum** `cobertura_minima` no dia |
| 10 | Sequência de 6 dias com feriado no meio | nenhum `dias_seguidos` |
| 11 | Domingo de feriado, pessoa escalada nos outros domingos | sem `domingo_no_mes` |
| 12 | Semana com 3 feriados e carga 5 | sem `folgas_semana`; com 2 feriados, ainda acusa |
| 13 | `contexto()` | traz `feriados` com data e nome |
| 14 | Semana válida com 1 feriado: 5 dias trabalhados em 6 abertos | nenhum ponto |
| 15 | Pessoa de férias e escalada no feriado | `feriado` **e** `indisponivel`, nessa ordem |
| 16 | Pessoa escalada no feriado e abaixo da carga | `feriado` **e** `folgas_semana` |

## Riscos

- **Isenção da regra 1 ampla demais.** Uma semana com feriado na sexta ainda tem 6 dias abertos, então a regra
  continua valendo. Só é isentada quando a conta fica impossível, e isso é testado (testes 12).
- **Feriado esquecido no CSV.** O sistema não avisa que existe feriado não cadastrado; é dado de entrada.
  Documentado no `dados/LEIAME.md`.
- **Arquivo obrigatório.** `feriados.csv` ausente derruba a verificação com `ARQUIVO_AUSENTE`, inclusive na
  instância da L004. É intencional: um calendário ausente produziria escala errada em silêncio.
- **Efeito na spec 3.** O gerador precisa respeitar feriado ao distribuir folgas. Por isso FR-006 expõe os
  feriados no contexto antes de a spec 3 começar.
