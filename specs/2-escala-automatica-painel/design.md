---
name: escala-automatica-painel
status: created
---

# Design — Escala automática e painel

## Design Approach

Três peças, cada uma com um dono só:

1. **Gerador** — função pura no domínio. Recebe quadro, disponibilidade, cobertura e preferências; devolve
   uma proposta ou uma falha. Não lê arquivo, não escreve arquivo, não fala HTTP.
2. **Caso de uso** — carrega os CSV, chama o gerador, chama o `verificar()` da spec 1, e só responde 200 se
   as duas checagens passarem.
3. **Painel** — página estática que consome `GET /api/escala` e `GET /api/colaboradores` da spec 1.
   Zero regra de negócio no front.

O ponto central: **o gerador não tem autoridade para dizer que a escala está boa.** Quem diz isso é o
`verificar()` da spec 1 (D1). Um bug no gerador resulta em falha, nunca em escala errada silenciosa.

## Architecture Decisions

### AD-1 — O veredito é do verificador da spec 1

**Contexto:** existem duas implementações possíveis das regras (a do verificador e a do gerador).
**Decisão:** o gerador trabalha com as restrições, mas a aprovação final é sempre `verificar(proposta) == []`.
Nenhuma regra é reimplementada.
**Consequência:** qualquer divergência entre as duas visões aparece como falha do gerador, que é o modo de
erro seguro. Custo: `verificar()` roda uma vez a mais.

### AD-2 — Preferências em CSV estruturado, não em texto livre

**Contexto:** as preferências estão hoje em `anotacao_do_gerente`, em português livre.
**Decisão:** novo arquivo `dados/preferencias.csv` com `colaborador_id,dia_semana`. O texto do gerente
continua sendo texto, e o sistema não tenta interpretá-lo.
**Consequência:** dado explícito e testável; nenhum parser frágil. Custo: um arquivo novo em `dados/`, que
precisa ser documentado em `dados/LEIAME.md` (C4).

### AD-3 — DFS determinística com orçamento de nós

**Contexto:** o problema é satisfação de restrições. Alternativas descartadas: aleatoriedade (não reprodutível),
LLM (PS1), solver de CP (dependência externa, NFR-01).
**Decisão:** busca em profundidade com ordem de variáveis fixa, enumerando os conjuntos de folga em ordem
lexicográfica, com orçamento de nós. Esgotado o orçamento, falha com motivo.
**Consequência:** determinismo e término provado (o orçamento é um teto). O preço é não ser completo: pode
falhar onde a instância tem solução, e nesse caso reporta em vez de mentir.

### AD-4 — Domingo de folga pré-atribuído, antes da busca

**Contexto:** a regra 3 (pelo menos um domingo de folga) é a única restrição global do problema: acopla as
quatro semanas e é cara de satisfazer dentro do DFS.
**Decisão:** resolver antes, numa passada determinística. Só precisam de domingo atribuído as pessoas que
**não** têm nenhum domingo indisponível — domingo de férias, de antes da admissão ou de depois do desligamento
já conta como folga para a regra 3 (spec 1, regra 3). Na L004 são 4 pessoas resolvidas de graça e 7 que
precisam de atribuição, contra 11 vagas de folga dominical disponíveis. A atribuição é round-robin por
`colaborador_id`, percorrendo os domingos em ordem de data, respeitando `disponíveis - mínimo` de cada domingo.
**Consequência:** a regra 3 sai do DFS e vira restrição local ("este domingo está na folga de fulano").
Custo: a atribuição é heurística; se ela consumir a folga do domingo errado, o DFS pode falhar sem necessidade.
Por isso o diagnóstico de falha aponta qual domingo foi restringido.

### AD-5 — Painel é página estática separada

**Contexto:** a spec 1 já tem a tela do gerente (`frontend/index.html`).
**Decisão:** `frontend/painel.html` + `painel.js`, reaproveitando `style.css`. Consome duas rotas de leitura,
ambas da spec 1.
**Consequência:** nada de permissão nem de estado compartilhado; o painel quebra sozinho se a API mudar, sem
derrubar a tela do gerente.

## Component / Module Breakdown

| Módulo | Responsabilidade única |
|---|---|
| `backend/dominio/preferencias.py` | `Preferencia(colaborador_id, dia_semana)` e `preferencias_atendidas(escala, prefs) -> list[str]` |
| `backend/dominio/gerador.py` | `gerar_escala(quadro, disponibilidade, cobertura, prefs) -> Proposta \| Falha` (puro) |
| `backend/aplicacao/sugerir_escala.py` | Carrega CSV, chama o gerador, chama `verificar()`, monta o resultado |
| módulo de servidor da spec 1 (`backend/api/`) | Rota `POST /api/escala/sugerir` e `GET /painel` |
| `frontend/painel.html` + `painel.js` | Grade dia × pessoa, resumo por pessoa, estado vazio |
| `dados/preferencias.csv` | Preferências explícitas das três pessoas |

## Solver — algoritmo

### Passo 0 — Disponibilidade

`disp[p][d]` = `admissão ≤ d ≤ desligamento` (extremos inclusivos, spec 1 D4) **e** fora de qualquer férias.
Feriados também inclusivos nos extremos. O gerente não entra no quadro (spec 1 P2).

### Passo 1 — Domingo de folga (AD-4)

Para cada pessoa sem domingo indisponível, atribuir um domingo, em round-robin, respeitando
`folgas_no_domingo < disponíveis(domingo) - mínimo(domingo)`.
Resultado: `domingo_atribuido[p] -> data`. Se não couber todo mundo, falha com motivo (E1).

### Passo 2 — Por semana, DFS sobre pessoas

Semana `w` = segunda a domingo. Para cada pessoa `p`, a variável é o conjunto de folgas `off[p][w]`:

- **Não isenta** (`|disp[p][w]| == 7`): `|off| = 7 - carga[p]`.
- **Isenta** (`|disp[p][w]| < 7`): `off` contém todos os dias indisponíveis e mais
  `|disp| - min(carga[p], |disp|)` dias dentre os disponíveis (premissa E4 da spec 2).

Restrições duras no conjunto, verificadas antes de descer na árvore:

1. O dia da preferência de `p`, quando cai na semana e `p` está disponível, está em `off`.
2. O `domingo_atribuido[p]`, quando cai na semana, está em `off`.
3. Regra 2 com carry-in: considerar a sequência de trabalho que vem da semana anterior.
4. Poda de cobertura: para cada dia `d`,
   `confirmados[d] + capazes[d] >= mínimo[d]`, onde `capazes[d]` são as pessoas ainda não decididas
   na semana e disponíveis em `d`. Se a poda falhar, poda o ramo.

Ordem fixa das variáveis: `(|disp[p][w]| asc, carga[p] desc, colaborador_id asc)`.
Ordem fixa dos valores: índices de dia em ordem lexicográfica crescente.

Ao fim de `w`, carregar `sequencia[p]` e seguir para `w+1`.

### Passo 3 — Checagens finais

1. `verificar(proposta) == []` (spec 1, D1).
2. `preferencias_atendidas(proposta, prefs) == []`.
3. O gerente não aparece na proposta.
4. Todo dia da proposta tem exatamente quem o gerador decidiu — nada implícito.

Se qualquer uma falhar, a proposta é descartada e a resposta é falha. Nunca 200 com escala duvidosa.

### Orçamento e falha

- Orçamento padrão: 200 000 nós de atribuição pessoa-semana. Configurável por parâmetro (testável).
- Esgotado → `Falha(codigo="SOLVER_SEM_SOLUCAO", detalhe=<última semana/dia/restrição>)`.
- Determinismo: sem `random`, sem `set` como fonte de ordem, sem dependência de relógio.

## Data Flow

```
POST /api/escala/sugerir
  → caso de uso: lê dados/*.csv + dados/preferencias.csv
  → gerador.gerar_escala(...)          [puro]
  → verificar(proposta)                [spec 1, D1]
  → preferencias_atendidas(...)
  → 200 { data: <escala> }   |   409 { error: { code: SOLVER_SEM_SOLUCAO, detail } }
```

Nada é gravado nesse caminho. Salvar continua sendo o `POST` da spec 1 (E6).

```
GET /painel → frontend/painel.html
  → painel.js: GET /api/colaboradores + GET /api/escala
  → renderiza grade e resumo
```

## File / Module Layout

```
dados/preferencias.csv                 # novo: colaborador_id,dia_semana
backend/dominio/preferencias.py        # novo
backend/dominio/gerador.py             # novo
backend/aplicacao/sugerir_escala.py    # novo
backend/api/                           # rota nova no servidor da spec 1
backend/tests/test_preferencias.py     # novo
backend/tests/test_gerador.py          # novo
frontend/painel.html                   # novo
frontend/painel.js                     # novo
```

## Testing Strategy (`python -m unittest`)

Um teste por restrição, sempre com um caso que viola e um que não viola:

1. **Preferências:** proposta com Kaique na segunda reprova; sem ele na segunda, aprova.
2. **Cobertura:** instância sintética onde um dia é impossível → `Falha` com `SOLVER_SEM_SOLUCAO`.
3. **Isenção da regra 1:** pessoa com férias no meio da semana recebe `min(carga, disponíveis)`.
4. **Regra 2 transversal:** pessoa que trabalhou sábado e domingo da semana anterior não é escalada
   nos quatro primeiros dias da seguinte.
5. **Domingo (AD-4):** pessoa com domingo indisponível não recebe domingo atribuído.
6. **Determinismo:** duas execuções seguidas produzem o mesmo JSON, na mesma ordem.
7. **Orçamento:** orçamento de 1 nó devolve `Falha`, não exceção.
8. **Gerente:** a proposta não contém C0030 em nenhum dia.
9. **Instância real (aceite):** `gerar_escala` sobre a L004 devolve proposta com `verificar() == []` e
   as três preferências atendidas.
10. **Painel:** `GET /painel` responde 200 e contém os 28 dias; sem escala salva, mostra estado vazio.

## Riscos

- **A semana 2 (08–14/03) é o gargalo.** Carga total 44 pessoas-dia contra mínimo de 43: sobra **1 pessoa-dia**
  na semana inteira. Sábado 13/03 e domingo 14/03 já ficam obrigatoriamente no mínimo
  (sábado: 9 disponíveis menos a folga da Bianca = 8 = mínimo; domingo: 9 disponíveis, e a aritmética da
  semana obriga exatamente 7 trabalhando). Se o DFS falhar, é aqui.
- **Sábados 13/03 e 20/03 sem folga.** No 20/03, C0036 está de férias e C0038 já saiu: 9 disponíveis,
  menos a Bianca pela preferência = 8 = mínimo. Nesses dois dias entra todo mundo que pode.
- **AD-4 pode gastar folga no domingo errado.** O diagnóstico de falha precisa indicar qual domingo foi
  restringido, senão o participante não consegue saber se o problema é a instância ou a heurística.
- **Dependência de spec não implementada.** Esta spec só roda depois dos T2–T5 da spec 1.
- **Duas fontes de verdade sobre "válida".** Mitigado por AD-1, mas exige que a rota chame `verificar()`
  sempre, inclusive no caminho de falha, para o diagnóstico ser honesto.

## Referências cruzadas

A spec 1 declara "Nível 3 (folgas automáticas)" como fora de escopo e "fica para depois do nível 2 estar
verificado". Esta spec entrega exatamente isso, na ordem prevista. A spec 1 **não é alterada**; o item dela
deve ser lido como entregue por esta spec.
