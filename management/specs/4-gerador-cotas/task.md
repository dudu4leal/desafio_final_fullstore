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
- [ ] `python -m unittest backend.tests.test_gerador` verde
- [ ] na L004, 14/03 e 21/03 recebem no máximo 1 atribuição cada

**Status:** [ ] pending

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
- [ ] `python -m unittest backend.tests.test_gerador` verde
- [ ] para a semana 2 da L004, `sum(cota) == sum(alvo) == 44`

**Status:** [ ] pending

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
- [ ] `python -m unittest backend.tests.test_gerador` verde
- [ ] uma semana sintética com cotas fixas devolve exatamente as cotas pedidas

**Status:** [ ] pending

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
- [ ] `python -m unittest` completo verde
- [ ] orçamento de 1 nó devolve `Falha`
- [ ] duas execuções produzem JSON idêntico

**Status:** [ ] pending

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
