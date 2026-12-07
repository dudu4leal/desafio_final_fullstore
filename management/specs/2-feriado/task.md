---
name: feriado
status: audited
---

# Tasks — Feriado

Ordem obrigatória: spec 1 `audited`. O domínio, as regras, os dados e a API já existem; esta spec os estende.

## Tasks

### Task 1
**Objective:** Tornar o calendário de feriados um dado explícito.
**Requirements Covered:** PS2, NFR-003
**Design References:** ADR-004
**Actions:**
1. Criar `dados/feriados.csv` com cabeçalho `data,nome` e a linha `2027-03-26,Sexta-feira Santa`.
2. Em `dados/LEIAME.md`, acrescentar a linha da tabela e uma nota: o arquivo vale para a loja toda, ninguém é
   escalado no dia e o dia não é cobrado na cobertura mínima.
**Validation:**
- [x] `dados/feriados.csv` tem 1 linha de dados e as 2 colunas
- [x] `dados/LEIAME.md` menciona `feriados.csv`

**Status:** [x] done

---

### Task 2
**Objective:** Modelar feriado sem misturar com disponibilidade.
**Requirements Covered:** PS3, C1
**Design References:** ADR-006
**Actions:**
1. `backend/erros.py`: acrescentar `FERIADO_INVALIDO` ao catálogo `CodigoErro`.
2. `backend/dominio/modelo.py`: `Feriado(data: date, nome: str)` e `Feriados(feriados=())` com `__contains__(dia)`
   e `nome(dia) -> str`, devolvendo `""` para dia que não é feriado. Data repetida: a última vence.
3. Não tocar em `Disponibilidade` (ADR-006).

**Validation:**
- [x] `python -c "from backend.dominio.modelo import Feriados; f = Feriados(); print('2027-03-26' in f)"` não quebra
- [x] `python -m unittest` completo continua verde (C1: `Feriados()` vazio não muda nada)

**Status:** [x] done

---

### Task 3
**Objective:** Ler o calendário do CSV.
**Requirements Covered:** FR-001, E3, E6, E7, E8
**Design References:** tabela de tratamento de erro do design, L1
**Actions:**
1. `backend/dados.py`: `carregar_feriados(caminho: Path) -> list[Feriado]`, reusando `_ler_csv` e `_data`.
2. `nome` vazio → `FERIADO_INVALIDO` citando a data; data inválida → `DATA_INVALIDA`; arquivo ausente →
   `ARQUIVO_AUSENTE`.
3. `backend/tests/test_feriado.py` com os testes 1 a 6 da estratégia.

**Validation:**
- [x] `python -m unittest backend.tests.test_feriado` verde
- [x] o CSV real devolve exatamente `[Feriado(2027-03-26, "Sexta-feira Santa")]`

**Status:** [x] done

---

### Task 4
**Objective:** Aplicar o feriado nas regras.
**Requirements Covered:** FR-002, FR-002a, FR-003, FR-004, FR-005, E1, E2, E4, E5
**Design References:** ADR-002, tabela "Regras afetadas" do design
**Actions:**
1. `trabalhou()` recebe `feriados` e devolve falso em feriado; ajustar as chamadas das regras 1, 2 e 3.
2. Regra 4 pula dia de feriado.
3. Regra 1 calcula `dias_abertos = 7 - feriados da semana` e isenta quando `dias_abertos < carga` (PS6, PS7).
4. Nova `_feriado()` gerando o ponto com a mensagem exata de FR-002a, para todo ID escalado no dia.
5. `verificar(..., feriados=None)` aceitando ausência para compatibilidade.
6. Testes 7 a 12 e 14 a 16 da estratégia em `backend/tests/test_feriado.py`.

**Validation:**
- [x] os testes 7 a 12 e 14 a 16 passam, incluindo a mensagem exata, o ID desconhecido e a convivência com férias
- [x] `python -m unittest` completo continua verde

**Status:** [x] done

---

### Task 5
**Objective:** Levar o feriado até a borda.
**Requirements Covered:** FR-006, NFR-001
**Design References:** ADR-001
**Actions:**
1. `Caminhos.feriados` devolvendo `raiz / "dados" / "feriados.csv"`.
2. `servico.verificar_escala` carregando e passando `Feriados(...)` para `verificar`.
3. `servico.contexto` devolvendo `feriados: [{ "data", "nome" }]` na ordem do arquivo.
4. Teste 13 da estratégia, em `backend/tests/test_servico.py`.

**Validation:**
- [x] `python -m unittest` verde, incluindo o teste de `contexto`
- [x] `curl /api/contexto` mostra o feriado de 26/03
- [x] `verificar.cmd` numa escala com alguém no dia 26 imprime um ponto com `tipo: "feriado"`

**Status:** [x] done
