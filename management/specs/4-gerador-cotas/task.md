---
name: gerador-cotas
status: verified
---

# Tasks — Gerador por cotas de dia

Ordem obrigatória: spec 3 implementada (o módulo existe e a borda não muda). Esta spec troca o miolo de
`backend/dominio/gerador.py`.

## Tasks

### Task 1
**Objective:** Fazer o domingo de folga escolher os domingos com mais vaga.
**Requirements Covered:** FR-002
**Design References:** Passo 2 do algoritmo
**Actions:**
1. Em `atribuir_domingos_de_folga`, trocar o critério de escolha: maior número de vagas restantes, desempate pela
   data mais antiga.
2. Manter a saída antecipada quando algum domingo é feriado (E12) e a `Falha` quando não houver vaga.
3. Ajustar o teste existente que dependia do critério antigo, se houver.

**Validation:**
- [x] `python -m unittest backend.tests.test_gerador` verde
- [x] na L004, 14/03 e 21/03 recebem no máximo 1 atribuição cada

**Status:** [x] pending

---

### Task 2
**Objective:** Calcular os alvos e as cotas possíveis de cada semana.
**Requirements Covered:** FR-003, E2, E7
**Design References:** Passos 1 e 3 do algoritmo
**Actions:**
1. `_alvos_da_semana(...)`: alvo = `min(carga, dias_abertos, dias_disponiveis_abertos)` e folgas = candidatos - alvo.
2. `_cotas_da_semana(...)`: primeira cota proporcional ao valor (maior resto); as demais em ordem lexicográfica
   crescente por dia, começando pelo dia de menor folga, com poda por soma restante. Cada vetor custa 1 nó.
3. Checagens antes de gerar as cotas: soma dos alvos menor que a soma dos mínimos, ou maior que a soma dos
   superiores.
4. Testes do teste 4 da estratégia.

**Validation:**
- [x] `python -m unittest backend.tests.test_gerador` verde
- [x] para a semana 2 da L004, `sum(cota) == sum(alvo) == 44`

**Status:** [x] pending

---

### Task 3
**Objective:** Atribuir pessoas dentro das cotas exatas.
**Requirements Covered:** FR-004
**Design References:** Passo 4 do algoritmo, L3
**Actions:**
1. `_atribuir_com_cotas(semana, cota, ...)`: DFS sobre pessoas na ordem (menos candidatos, maior carga, ID),
   escolhendo dias de trabalho de tamanho exato `alvo`.
2. Restrições: preferência fora, domingo atribuído fora, regra 2 com arraste, cota do dia não ultrapassada.
3. Poda por dia: `confirmados + capazes_restantes >= cota` e `confirmados <= cota`.
4. Reaproveitar `_tabela_de_sequencia` para a regra 2.

**Validation:**
- [x] `python -m unittest backend.tests.test_gerador` verde
- [x] uma semana sintética com cotas fixas devolve exatamente as cotas pedidas

**Status:** [x] pending

---

### Task 4
**Objective:** Costurar as semanas, o orçamento e o diagnóstico.
**Requirements Covered:** FR-005, FR-006, NFR-003, E1, E6
**Design References:** Passos 3 a 5, orçamento e determinismo
**Actions:**
1. Em `gerar_escala`, iterar semanas em ordem, chamar cotas e atribuição, carregar o arraste entre semanas.
2. Contador de nós somando cotas e atribuição, comparado com `orcamento`.
3. `Falha` com `"semana de dd/mm: <motivo>"` em todos os caminhos de falha.
4. Manter a memoização de `(semana, vetor de sequências)`.

**Validation:**
- [x] `python -m unittest` completo verde
- [x] orçamento de 1 nó devolve `Falha`
- [x] duas execuções produzem JSON idêntico

**Status:** [x] pending

---

### Task 5
**Objective:** Provar o aceite na instância real.
**Requirements Covered:** FR-001, FR-008
**Design References:** teste 1 da estratégia
**Actions:**
1. Teste em `test_gerador.py` que roda o gerador sobre os dados reais da L004 com o período do desafio.
2. Chamar `gerar_escala` **sem passar `orcamento`** (o padrão é o que a borda usa) e afirmar: não é `Falha`;
   `verificar() == []`; `preferencias_atendidas() == []`. O teste **não** mede relógio
   (seria instável): o tempo é aferido por `curl` no `POST /api/escala/sugerir`.
3. Se o gerador não fechar, **não** relaxar o teste: registrar o diagnóstico e reportar.

**Validation:**
- [ ] `python -m unittest backend.tests.test_gerador` verde, incluindo o aceite
- [ ] a suíte completa roda em menos de 20 s

**Status:** [ ] pending

---

### Task 6
**Objective:** Regenerar a entrega pelo gerador.
**Requirements Covered:** FR-007, PS6
**Design References:** fluxo de dados
**Actions:**
1. Rodar `POST /api/escala/sugerir` sobre a L004 e salvar em `saida/escala.json`.
2. Conferir com `verificar.cmd saida\escala.json` e com as validações da Task 9 da spec 3.
3. Se o resultado for diferente da escala derivada à mão, o arquivo é substituído — o gerador passa a ser a fonte.

**Validation:**
- [ ] `verificar.cmd saida\escala.json` imprime `[]`
- [ ] C0033 sem segunda, C0037 sem terça, C0031 sem sábado
- [ ] C0030 ausente e ninguém em 26/03

**Status:** [ ] pending

---

## Critério de sucesso da spec

O gerador resolve a L004 sozinho, em menos de 10 s, e a entrega em `saida/escala.json` vem dele. Se a busca
ainda não fechar, a spec **não** está cumprida: o resultado é o diagnóstico, não uma escala.


---

## Resultado da implementação

**Tasks 1 a 4 cumpridas. Tasks 5 e 6 não.**

O mecanismo novo funciona: a atribuição do domingo pela maior vaga reproduz o previsto (07/03 com 3, 14/03 com 1,
21/03 com 1, 28/03 com 2), as cotas por dia são geradas e a atribuição com cotas exatas resolve as semanas 1 a 3
em poucas dezenas de nós.

**A busca ainda não fecha a L004.** Antes da memoização, ela passava as semanas 1, 2 e 3 e esgotava o orçamento na
semana de 22/03, com 20 000, 50 000, 120 000 e 300 000 nós. O diagnóstico apontava a semana 4, não uma
infactibilidade provada.

O que foi descoberto no caminho, e que muda o diagnóstico da spec 3:

1. Quem é isento da regra 1 (férias, admissão, desligamento no meio da semana) **não pode ter alvo exato**: exigir
   que a C0038 trabalhasse 5 dias na semana 3 tornava a semana impossível. O alvo virou faixa (0 até o teto).
2. O teto de cada pessoa precisa respeitar o arraste da semana anterior, senão o total da semana é inalcançável.
3. O primeiro vetor que fecha a semana **não** pode ser adotado sem retrocesso: a semana 2 precisa terminar com a
   C0037 em arraste baixo para a semana 3 caber. O código agora retrocede entre semanas.
4. A atribuição do domingo muda o problema: o código tenta variações determinísticas dela.

`saida/escala.json` continua sendo a escala derivada à mão, válida (`verificar.cmd` imprime `[]`). A Task 6 não
foi executada porque o gerador não produz a escala.

### Memoização de estados de arraste (Rota A)

O item 4 da Task 4 tinha sido perdido na reescrita. Reimplementado: no início de cada semana o único estado que
influencia o resto da busca é o vetor de sequências (dias seguidos até o domingo anterior), então os estados
provados impossíveis ficam num `set` — por rotação, porque a atribuição do domingo muda o problema. A saída por
orçamento esgotado **não** grava a chave: corte por tempo não é prova de infactibilidade.

Medido com o orçamento padrão de 20 000 nós:

| | antes | depois |
|---|---|---|
| onde estoura | 22/03 | 08/03 |
| acertos de memo | 0 | 1 084 |
| custo da semana 4 | dentro do orçamento, sem memo | 0 nós (1 019 estados, 11 289 acertos a 200 000) |

A memoização corta o retrabalho — cada estado impossível passa a ser provado uma vez só, e a ~1 000 nós por estado
isso vale cerca de 1 M de nós evitados — mas **não bastou para fechar a L004**: com 20 000 nós a busca morre na
semana 2, e com 200 000 (4,8 s) morre na semana 3, com 176 estados provados.

Duas medições que corrigem o diagnóstico anterior:

1. A semana de 22/03 **não** é o gargalo. A escala feita à mão entra nela com arraste de até 5 (C1203=5, C0035=4)
   e passa em `verificar()` com `[]`. Quem trava é a semana anterior, a ~1 000 nós por estado.
2. Ordenar as combinações para deixar menos dias seguidos no fim da semana piora muito: a semana 3 colapsa num
   único estado que consome o orçamento inteiro (16,8 s a 200 000). Descartado.

O diagnóstico de orçamento esgotado agora informa a semana e, para cada semana, nós visitados, estados distintos e
acertos de memo. O próximo passo que a medição aponta é podar pelo arraste que a semana seguinte aceita — o limite
por pessoa é monotônico e sai de `_maximo_de_dias` —, sem virar a busca de trás para frente.
