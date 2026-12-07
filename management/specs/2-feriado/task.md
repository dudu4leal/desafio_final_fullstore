---
name: feriado
status: created
---

# Tasks — Feriado

Ordem obrigatória: spec 1 `verified`. O domínio e as regras já existem.

---

### Task 1
**Objective:** Tornar o calendário de feriados um dado explícito.
**Requirements Covered:** FR-001, PS2, NFR-003
**Design References:** ADR-004
**Actions:**
1. Criar `dados/feriados.csv` com cabeçalho `data,nome` e a linha `2027-03-26,Sexta-feira Santa`.
2. Documentar o arquivo em `dados/LEIAME.md`: o que é, o que acontece com o dia, que vale para a loja toda.
**Validation:**
- [ ] `dados/feriados.csv` tem 1 linha de dados
- [ ] `dados/LEIAME.md` menciona `feriados.csv`

**Status:** [ ] pending

---

### Task 2
**Objective:** Modelar feriado sem misturar com disponibilidade.
**Requirements Covered:** PS3, C1
**Design References:** ADR-006
**Actions:**
1. `backend/dominio/modelo.py`: `Feriado(data, nome)` e `Feriados` com `__contains__` e `nome()`.
2. `backend/dados.py`: `carregar_feriados(caminho)`, com `DATA_INVALIDA` para formato fora do padrão.
3. Testes de leitura: arquivo real, data inválida, arquivo sem linhas.

**Validation:**
- [ ] `python -m unittest backend.tests.test_feriado` verde
- [ ] `Feriados()` vazio mantém o comportamento anterior (nenhum teste antigo quebra)

**Status:** [ ] pending

---

### Task 3
**Objective:** Aplicar o feriado nas regras.
**Requirements Covered:** FR-002, FR-003, FR-004, FR-005
**Design References:** ADR-002, tabela "Regras afetadas" do design
**Actions:**
1. `trabalhou()` recebe `feriados` e devolve falso em feriado; ajustar as chamadas das regras 1, 2 e 3.
2. Regra 4 pula dia de feriado.
3. Regra 1 isenta a semana quando `dias_abertos < carga`.
4. Nova `_feriado()` gerando o ponto com data e colaborador.
5. `verificar(..., feriados=None)` aceitando ausência para compatibilidade.

**Validation:**
- [ ] os 9 testes da estratégia de testes passam
- [ ] `python -m unittest` completo continua verde

**Status:** [ ] pending

---

### Task 4
**Objective:** Levar o feriado até a borda.
**Requirements Covered:** FR-006
**Design References:** ADR-001
**Actions:**
1. `Caminhos.feriados` apontando para `dados/feriados.csv`.
2. `servico.verificar_escala` carregando e passando os feriados.
3. `servico.contexto` devolvendo `feriados: [{ data, nome }]` para a tela e para o gerador da spec 3.

**Validation:**
- [ ] `curl /api/contexto` mostra o feriado de 26/03
- [ ] `verificar.cmd` numa escala com alguém no dia 26 imprime `tipo: "feriado"`

**Status:** [ ] pending
