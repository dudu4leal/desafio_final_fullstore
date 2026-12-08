---
name: gerador-e-painel
status: audited
---

# Design — Gerador, telas e painel

## Design Approach

Três peças, cada uma com um dono só:

1. **Gerador** — função pura no domínio. Recebe quadro, disponibilidade, cobertura, feriados e preferências;
   devolve uma escala ou uma falha. Não lê arquivo, não escreve arquivo, não fala HTTP.
2. **Caso de uso** — carrega os dados, chama o gerador, chama `verificar()` e só responde 200 se as duas
   checagens passarem.
3. **Telas** — página do lojista (cadastro em duas etapas, listagem com ações, grade com EDIT e GERAR) e painel
   somente leitura. Nenhuma regra no front.

O ponto central: **o gerador não tem autoridade para dizer que a escala está boa.** Quem diz é `verificar()`
(ADR-002). Um bug no gerador resulta em falha, nunca em escala errada aceita em silêncio.

## Architecture Decisions

| ADR | Efeito nesta spec |
|---|---|
| ADR-007 | Gerador determinístico, sem rede, sem chave |
| ADR-002 | Aprovação final por `verificar()`; nenhuma regra reimplementada |
| ADR-001 | Gerador em `dominio/gerador.py`; I/O no serviço |
| ADR-004 | A proposta só vira arquivo quando o gerente salva |
| ADR-006 | Feriado reduz a capacidade da semana |

## Entidades e tipos

| Tipo | Campos | Regras e operações |
|---|---|---|
| `Preferencia` | `colaborador_id: str`, `dia_semana: int` | `dia_semana` segue `date.weekday()`: 0 = segunda … 6 = domingo |
| `Falha` | `codigo: str`, `detalhe: str` | `codigo` sempre `SOLVER_SEM_SOLUCAO` nesta spec. `detalhe` segue o formato `"semana de dd/mm: <motivo>"`, por exemplo `"semana de 08/03: capacidade de folga do dia 13/03 esgotada"` |

O gerador devolve `Escala | Falha` — nunca exceção para caso previsto (E1, E6, E10).

## Interfaces públicas

| Módulo | Função / tipo | Assinatura |
|---|---|---|
| `dominio.preferencias` | `Preferencia` | `(colaborador_id: str, dia_semana: int)` |
| `dominio.preferencias` | `indice_do_dia` | `(codigo: str) -> int`; `ValueError` para código desconhecido |
| `dominio.preferencias` | `preferencias_atendidas` | `(escala: Escala, preferencias: Sequence[Preferencia]) -> list[str]` |
| `dominio.gerador` | `Falha` | `(codigo: str, detalhe: str)` |
| `dominio.gerador` | `capacidade_folga` | `(disponibilidade, cobertura, feriados, periodo) -> dict[date, int]` |
| `dominio.gerador` | `atribuir_domingos_de_folga` | `(quadro, disponibilidade, cobertura, feriados, periodo) -> dict[str, date] \| Falha` |
| `dominio.gerador` | `gerar_escala` | `(loja, quadro, disponibilidade, cobertura, feriados, preferencias, periodo, orcamento: int = 20_000) -> Escala \| Falha` |
| `dados` | `carregar_preferencias` | `(caminho: Path) -> list[Preferencia]` |
| `dados` | `atualizar_colaborador` | `(caminho: Path, colaborador: Colaborador) -> None` |
| `servico` | `sugerir_escala` | `(caminhos: Caminhos, orcamento: int = 20_000) -> Escala`; levanta `ErroAplicacao` 409 |
| `servico` | `alterar_colaborador` | `(caminhos, colaborador_id: str, pedido: object) -> Colaborador` |
| `servico` | `Caminhos.preferencias` | `raiz / "dados" / "preferencias.csv"` |

## Component / Module Breakdown

| Módulo | Responsabilidade |
|---|---|
| `backend/dominio/preferencias.py` | `Preferencia`, `indice_do_dia`, `preferencias_atendidas` |
| `backend/dominio/gerador.py` | `Falha`, `capacidade_folga`, `atribuir_domingos_de_folga`, `gerar_escala` |
| `backend/servico.py` | `sugerir_escala` (carrega, gera, aprova), `alterar_colaborador` |
| `backend/dados.py` | `carregar_preferencias`, `atualizar_colaborador` |
| `backend/api/servidor.py` | Rotas `POST /api/escala/sugerir`, `PUT /api/colaboradores/<id>`, `GET /painel` |
| `frontend/index.html` | Cadastro em duas etapas, listagem com ações, grade com EDIT e GERAR |
| `frontend/app.js` | Estado da grade, chamadas à API, pintura dos pontos de atenção |
| `frontend/style.css` | Estilo das duas telas |
| `frontend/painel.html` | Painel somente leitura dos funcionários |
| `frontend/painel.js` | Lê as três rotas de leitura e desenha a escala; nenhuma escrita |
| `dados/preferencias.csv` | Preferências explícitas |

## Algoritmo do gerador

> **O mecanismo dos passos 2 e 3 foi substituído pela [spec 4](../4-gerador-cotas/design.md)**, que trocou a busca
> por pessoa pela busca por cotas de dia e é o que roda hoje. Os passos abaixo ficam como registro do que a spec 3
> entregou; o domingo de folga (passo 1) e a aprovação (passo 3) continuam valendo. O orçamento atual é de
> 20 000 nós por rotação de domingo.

### Passo 0 — Disponibilidade e capacidade

`disponivel(p, d)` vem de `Disponibilidade` (spec 1). `aberto(d)` é `d` fora de `Feriados` (spec 2).
A capacidade de folga de um dia **aberto** é `disponíveis(d) - mínimo(d)`. **Feriado fica fora da busca e da
contagem de folgas**: o dia simplesmente não tem ninguém escalado, e não consome folga nem capacidade de
ninguém (PS9).

### Passo 1 — Domingo de folga, fora da busca

A regra 3 é a única restrição global: acopla as quatro semanas. Resolvê-la dentro da busca é caro, então ela é
pré-atribuída.

Só precisa de domingo atribuído quem está disponível em **todos** os domingos. Na L004 são 7 pessoas: C0031,
C0032, C0033, C0034, C0037, C0039 e C0040. As outras quatro já têm domingo indisponível (C0035 em 14/03, C0036
em 21/03, C0038 em 21 e 28/03, C1203 em 07 e 14/03).

A atribuição é determinística: pessoas em ordem de ID, cada uma pegando o domingo com **menos folgas já
atribuídas** que ainda tenha vaga, desempate pela data. Capacidade por domingo: 3, 2, 2 e 4 — onze vagas para
sete pessoas. Domingo que é feriado não entra na conta: ninguém trabalha nele, então a regra 3 já está
satisfeita para todos e ninguém consome vaga (E12). Quando não houver vaga para alguém, devolve `Falha(codigo="SOLVER_SEM_SOLUCAO", detalhe=...)`
citando o ID e os domingos tentados.

### Passo 2 — Busca por semana

Para cada semana, em ordem, uma busca em profundidade sobre as pessoas. A variável de cada pessoa é o conjunto
de dias de folga na semana:

- **não isenta** (disponível nos dias abertos todos): folgas = `dias_abertos - carga`;
- **isenta** (indisponível em algum dia aberto, ou carga maior que os dias abertos): folgas obrigatórias nos
  dias indisponíveis, e o alvo é `min(carga, dias_abertos)`.

Restrições duras aplicadas antes de descer na árvore:

1. o dia da preferência da pessoa, quando cai na semana e ela está disponível, está nas folgas;
2. o domingo pré-atribuído, quando cai na semana, está nas folgas;
3. regra 2 com o arraste da semana anterior (sequência que vem de trás);
4. capacidade: folgas do dia ≤ `disponíveis(d) - mínimo(d)`;
5. **folga global**: a soma da capacidade restante na semana ≥ folgas que faltam colocar;
6. **déficit**: `escalados(d) + pessoas restantes capazes em d ≥ mínimo(d)`.

Ordem fixa das variáveis (poucas opções primeiro) e dos valores (folgas nos dias com mais capacidade restante
primeiro). Sem `random`: a mesma entrada percorre o mesmo caminho.

> **Atenção à lição L3.** A poda 5 é a que quebrou a primeira tentativa: `restante > faltando` é o sentido
> **errado**. O correto é `restante < faltando`. Poda invertida não gera resposta errada, gera espera de seis
> minutos.

### Passo 3 — Aprovação

1. `verificar(proposta) == []`, com feriados;
2. `preferencias_atendidas(proposta) == []`;
3. o gerente não aparece na proposta.

Falhou qualquer uma, a proposta é descartada e a resposta é
`ErroAplicacao("SOLVER_SEM_SOLUCAO", detalhe, status=409)`, com o `detalhe` citando a regra ou a preferência que
reprovou (E10).

### Orçamento

Padrão de 200 000 nós, configurável por parâmetro. Esgotado, falha com a última semana/dia tentado. O
orçamento é um teto, então o término é provado.

## Tratamento de erro

| Operação | Código | Status | Quando |
|---|---|---|---|
| `sugerir_escala` | `SOLVER_SEM_SOLUCAO` | 409 | infactível, orçamento esgotado ou proposta reprovada (E1, E6, E10) |
| `alterar_colaborador` | `COLABORADOR_NAO_ENCONTRADO` | 404 | ID da rota não está no CSV (E8) |
| `alterar_colaborador` | `PEDIDO_INVALIDO` | 422 | corpo tenta trocar o `id` da rota |
| `alterar_colaborador` | `DATA_INVALIDA` | 422 | `data_desligamento` anterior à admissão |
| `alterar_colaborador` | `CAMPO_OBRIGATORIO` | 422 | campo obrigatório vazio |
| `carregar_preferencias` | `PREFERENCIA_INVALIDA` | 422 | dia fora de `seg`..`dom` ou `colaborador_id` vazio (E11) |
| `carregar_preferencias` | `ARQUIVO_AUSENTE` | 404 | `dados/preferencias.csv` não existe |

## Telas

| Tela | Conteúdo | Ações |
|---|---|---|
| `/` — lojista | Lista de colaboradores; grade de 28 dias × 11 pessoas; painel de pontos de atenção | Cadastrar em duas etapas, alterar, desligar, marcar célula (EDIT), GERAR, Verificar, Salvar |
| `/painel` — funcionários | Escala do período inteiro, somente leitura | Nenhuma |

A grade marca os feriados recebidos de `/api/contexto` e não cobra cobertura mínima neles, coerente com a
spec 2. O rodapé de cobertura mostra `—` no dia de feriado.

EDIT altera apenas o estado da grade na tela: nenhuma requisição de escrita parte do clique. GERAR preenche a
grade com a proposta e também não grava (C4). O único botão que chama `POST /api/escala` é Salvar.

A grade **começa vazia**: o lojista abre a tela com a folha em branco e o botão GERAR preenche o período. A
escala publicada continua visível no painel dos funcionários, que lê `GET /api/escala`. Salvar com a grade vazia
é recusado na tela — gravaria uma escala sem ninguém e o verificador acusaria cobertura em todos os dias.

O servidor mapeia `/painel` para `frontend/painel.html`; a página carrega `frontend/painel.js`.

O front consome `GET /api/contexto` (loja, período, cobertura, feriados), `GET /api/colaboradores`,
`GET /api/escala`, `POST /api/escala`, `POST /api/escala/verificar`, `POST /api/escala/sugerir` e
`PUT /api/colaboradores/<id>`. O painel consome apenas `GET /api/contexto`, `GET /api/colaboradores` e
`GET /api/escala`.

## Data Flow

```
POST /api/escala/sugerir
  → servico.sugerir_escala
       ├─ dados.carregar_colaboradores / ferias / cobertura / feriados / preferencias
       ├─ dominio.gerador.gerar_escala        (puro)
       ├─ dominio.regras.verificar            (ADR-002)
       └─ dominio.preferencias.preferencias_atendidas
  → 200 { "data": <escala> }  |  409 { "error": { "code": "SOLVER_SEM_SOLUCAO", "detail": "..." } }
```

Nada é gravado nesse caminho (C4).

```
PUT /api/colaboradores/<id>
  → handler._ler_json                    400 JSON_INVALIDO se o corpo não for JSON
  → servico.alterar_colaborador
       ├─ dados.carregar_colaboradores   404 COLABORADOR_NAO_ENCONTRADO
       ├─ validacao.colaborador_do_pedido 422 nos campos inválidos
       └─ dados.atualizar_colaborador    reescreve só a linha do ID
  → 200 { "data": <colaborador> }
```

```
GET /painel
  → handler: rota fixa → frontend/painel.html (arquivo servido como os demais estáticos)
  → a página lê GET /api/contexto, /api/colaboradores e /api/escala
  → sem escala salva (404 na terceira), mostra "Nenhuma escala publicada ainda."
```

## File / Module Layout

```
dados/preferencias.csv                 # novo
backend/dominio/preferencias.py        # novo
backend/dominio/gerador.py             # novo
backend/erros.py                       # + PREFERENCIA_INVALIDA, COLABORADOR_NAO_ENCONTRADO
backend/dados.py                       # + carregar_preferencias, atualizar_colaborador
backend/servico.py                     # + sugerir_escala, alterar_colaborador
backend/api/servidor.py                # + 3 rotas
backend/tests/test_preferencias.py     # novo
backend/tests/test_gerador.py          # novo
frontend/index.html                    # reaproveitado do stash
frontend/app.js                        # reaproveitado do stash
frontend/style.css                     # reaproveitado do stash
frontend/painel.html                   # novo: somente leitura
frontend/painel.js                     # novo: carrega contexto, colaboradores e escala
```

## Testing Strategy (`python -m unittest`)

| # | Teste | Espera |
|---|---|---|
| 1 | Preferência violada / atendida | lista com 1 item / lista vazia |
| 2 | Instância sintética impossível | `Falha` com `SOLVER_SEM_SOLUCAO`, não exceção |
| 3 | Pessoa com férias no meio da semana | alvo `min(carga, dias abertos)` |
| 4 | Regra 2 atravessando semanas | quem trabalhou sábado e domingo não é escalado nos primeiros dias da semana seguinte |
| 5 | Pessoa com domingo indisponível | não recebe domingo pré-atribuído |
| 6 | Determinismo | duas execuções, JSON idêntico |
| 7 | Orçamento de 1 nó | `Falha`, não exceção |
| 8 | Gerente | nunca aparece na proposta |
| 9 | Aceite na instância real | `verificar() == []` e as três preferências atendidas |
| 10 | Painel | `GET /painel` responde 200; sem escala salva, estado vazio |
| 11 | `carregar_preferencias` com dia inválido | `PREFERENCIA_INVALIDA` |
| 12 | Proposta reprovada em `verificar()` | `Falha`, não escala aceita (E10) |
| 13 | `PUT` de ID inexistente | 404 `COLABORADOR_NAO_ENCONTRADO` |
| 14 | `PUT` desligando (data preenchida) | 200 e o CSV passa a ter a data |
| 15 | Domingo que é feriado | ninguém recebe domingo pré-atribuído e a regra 3 não acusa ninguém |
| 16 | Determinismo por HTTP | duas chamadas a `POST /api/escala/sugerir` devolvem o mesmo JSON |

## Riscos

- **A semana 2 (08–14/03) é o gargalo.** Com C0035 de férias e C1203 não admitida, são 9 disponíveis e
  44 pessoas-dia de carga contra mínimo de 43: sobra **1 pessoa-dia** na semana inteira. Sábado 13 e domingo 14
  ficam obrigatoriamente no mínimo. Se o gerador falhar, é aqui.
- **Sábados 13 e 20 sem folga.** No dia 20, C0036 está de férias e C0038 já saiu: 9 disponíveis, menos C0031
  pela preferência de sábado, dão exatamente os 8 do mínimo.
- **Semana 3 com três transições.** C1203 entra em 17/03, C0038 sai em 19/03 e C0036 está de férias de 17 a 23.
  Quem sai em 19/03 tem janela de 5 dias e fica encostado na regra 2: um arraste de 2 dias da semana anterior
  já inviabiliza os cinco seguidos.
- **Feriado de 26/03 tira um dia da semana 4.** A cobertura não é cobrada e a capacidade cai, mas a semana
  tinha folga suficiente.
- **A pré-atribuição do domingo é heurística.** Ela pode consumir a vaga do domingo errado. Por isso o
  diagnóstico de falha precisa dizer qual domingo foi restringido, senão não dá para saber se o problema é a
  instância ou a heurística.
- **Aprovação obrigatória.** Toda proposta passa por `verificar()`; pular essa etapa transformaria um bug em
  entrega errada.
