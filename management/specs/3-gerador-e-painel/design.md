---
name: gerador-e-painel
status: verified
---

# Design — Gerador, telas e painel

## Design Approach

Três peças, cada uma com um dono só:

1. **Gerador** — função pura no domínio. Recebe quadro, disponibilidade, cobertura, feriados e preferências;
   devolve uma proposta ou uma falha. Não lê arquivo, não escreve arquivo, não fala HTTP.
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

## Component / Module Breakdown

| Módulo | Responsabilidade |
|---|---|
| `backend/dominio/preferencias.py` | `Preferencia(id, dia_semana)` e `preferencias_atendidas(escala, prefs)` |
| `backend/dominio/gerador.py` | `gerar_escala(quadro, disponibilidade, cobertura, feriados, preferencias, orcamento) -> Proposta \| Falha` |
| `backend/servico.py` | `sugerir_escala` (carrega, gera, aprova), `alterar_colaborador` |
| `backend/dados.py` | `carregar_preferencias`, `atualizar_colaborador` |
| `backend/api/servidor.py` | Rotas `POST /api/escala/sugerir`, `PUT /api/colaboradores/<id>`, `GET /painel` |
| `frontend/index.html` | Cadastro em duas etapas, listagem com ações, grade com EDIT e GERAR |
| `frontend/painel.html` | Painel somente leitura dos funcionários |
| `dados/preferencias.csv` | Preferências explícitas |

## Algoritmo do gerador

### Passo 0 — Disponibilidade e capacidade

`disponivel(p, d)` vem de `Disponibilidade` (spec 1). `aberto(d)` é `d` fora de `Feriados` (spec 2).
A capacidade de folga de um dia é `disponíveis(d) - mínimo(d)`.

### Passo 1 — Domingo de folga, fora da busca

A regra 3 é a única restrição global: acopla as quatro semanas. Resolvê-la dentro da busca é caro, então ela é
pré-atribuída.

Só precisa de domingo atribuído quem está disponível em **todos** os domingos. Na L004 são 7 pessoas: C0031,
C0032, C0033, C0034, C0037, C0039 e C0040. As outras quatro já têm domingo indisponível (C0035 em 14/03, C0036
em 21/03, C0038 em 21 e 28/03, C1203 em 07 e 14/03).

A atribuição é determinística: pessoas em ordem de ID, cada uma pegando o domingo com **menos folgas já
atribuídas** que ainda tenha vaga, desempate pela data. Capacidade por domingo: 3, 2, 2 e 4 — onze vagas para
sete pessoas.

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

Falhou qualquer uma, a proposta é descartada e a resposta é `409 SOLVER_SEM_SOLUCAO` com diagnóstico.

### Orçamento

Padrão de 200 000 nós, configurável por parâmetro. Esgotado, falha com a última semana/dia tentado. O
orçamento é um teto, então o término é provado.

## Telas

| Tela | Conteúdo | Ações |
|---|---|---|
| `/` — lojista | Lista de colaboradores; grade de 28 dias × 11 pessoas; painel de pontos de atenção | Cadastrar em duas etapas, alterar, desligar, marcar célula (EDIT), GERAR, Verificar, Salvar |
| `/painel` — funcionários | Escala do período inteiro, somente leitura | Nenhuma |

A grade marca os feriados recebidos de `/api/contexto` e não cobra cobertura mínima neles, coerente com a
spec 2. O rodapé de cobertura mostra `—` no dia de feriado.

O front consome `GET /api/contexto` (loja, período, cobertura, feriados), `GET /api/colaboradores`,
`GET /api/escala`, `POST /api/escala`, `POST /api/escala/verificar` e `POST /api/escala/sugerir`. O painel
consome apenas as três primeiras.

## Data Flow

```
POST /api/escala/sugerir
  → servico.sugerir_escala
       ├─ dados.carregar_*  (colaboradores, férias, cobertura, feriados, preferências)
       ├─ dominio.gerador.gerar_escala        (puro)
       ├─ dominio.regras.verificar            (ADR-002)
       └─ dominio.preferencias.preferencias_atendidas
  → 200 { "data": <escala> }  |  409 { "error": { "code": "SOLVER_SEM_SOLUCAO", "detail": "..." } }
```

Nada é gravado nesse caminho (C4).

## File / Module Layout

```
dados/preferencias.csv                 # novo
backend/dominio/preferencias.py        # novo
backend/dominio/gerador.py             # novo
backend/dados.py                       # + carregar_preferencias, atualizar_colaborador
backend/servico.py                     # + sugerir_escala, alterar_colaborador
backend/api/servidor.py                # + 3 rotas
backend/tests/test_preferencias.py     # novo
backend/tests/test_gerador.py          # novo
frontend/index.html                    # novo (reaproveitado do stash)
frontend/app.js                        # novo (reaproveitado do stash)
frontend/style.css                     # novo (reaproveitado do stash)
frontend/painel.html                   # novo: somente leitura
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
