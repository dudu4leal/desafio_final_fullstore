---
name: escala-base
status: implemented
---

# Tasks — Escala base

> Tarefas escritas **depois** da implementação (commit `37a5d60`). Os itens marcados foram conferidos rodando a
> validação, não por memória.

### Task 1
**Objective:** Ler os dados da loja e rejeitar o que estiver fora do padrão.
**Requirements Covered:** FR-001, P1, P6, E7
**Design References:** ADR-004, L1, L5
**Actions:**
1. `backend/dados.py` com `carregar_colaboradores`, `carregar_ferias`, `carregar_lojas`, `carregar_cobertura`.
2. `data_iso()` conferindo o regex antes de `date.fromisoformat`.
3. `acrescentar_colaborador` com `csv.writer`, `lineterminator="\r\n"` e guarda de quebra de linha.
**Validation:**
- [x] `python -m unittest backend.tests.test_dados.DadosReais` verde
- [x] `colaboradores.csv` lido com 12 linhas e `Otávio` com acento correto
- [x] data `03/08/2023` rejeitada com `DATA_INVALIDA`
**Status:** [x] done

### Task 2
**Objective:** Modelar período, colaborador, férias, cobertura e escala.
**Requirements Covered:** FR-001, P2, P3
**Design References:** ADR-001, ADR-005
**Actions:**
1. `backend/dominio/modelo.py` com `Periodo` (dias, semanas, domingos, semana inteira).
2. `Colaborador.eh_gerente` por cargo, sem caixa nem espaços.
3. `Disponibilidade` com admissão, desligamento e férias, todos inclusivos, filtrando o gerente.
**Validation:**
- [x] `python -m unittest backend.tests.test_modelo` verde
- [x] período 01–28/03/2027 dá 28 dias, 4 semanas e 4 domingos
**Status:** [x] done

### Task 3
**Objective:** Implementar as cinco regras do briefing e o tipo `colaborador_desconhecido`.
**Requirements Covered:** FR-008, P5, P7, E1, E2, E3, E8
**Design References:** ADR-002, L2, L4
**Actions:**
1. `backend/dominio/regras.py` com `verificar()` e uma função por regra.
2. `trabalhou()` exigindo escalado **e** disponível, para as regras 1, 2 e 3.
3. Cobertura contando só quem está no quadro e disponível.
**Validation:**
- [x] `python -m unittest backend.tests.test_regras` verde (23 testes)
- [x] escala sem problemas devolve `[]`
- [x] escalar alguém de férias gera `indisponivel` **e** `cobertura_minima` no mesmo dia
**Status:** [x] done

### Task 4
**Objective:** Expor os casos de uso e a API HTTP.
**Requirements Covered:** FR-001 a FR-006, NFR-003
**Design References:** ADR-001, ADR-003
**Actions:**
1. `backend/servico.py` com `listar`, `cadastrar`, `carregar`, `salvar`, `verificar`, `contexto`.
2. `backend/validacao.py` traduzindo o corpo JSON em `Colaborador` com código 422.
3. `backend/api/servidor.py` com tabela de rotas, envelope `{data}` / `{error}` e estáticos.
**Validation:**
- [x] `curl` responde 200 em `/api/contexto`, `/api/colaboradores`
- [x] `POST` de ID repetido responde 422 `ID_REPETIDO`
- [x] `GET /api/escala` sem arquivo responde 404 `ESCALA_NAO_ENCONTRADA`
**Status:** [x] done

### Task 5
**Objective:** Entregar o `verificar.cmd` do contrato.
**Requirements Covered:** FR-007, NFR-001, E5, E6
**Design References:** ADR-008
**Actions:**
1. `backend/api/cli.py` imprimindo apenas o JSON, com `ensure_ascii=True`.
2. `verificar.cmd` chamando `python -m backend.api.cli "%~1"`.
**Validation:**
- [x] saída é JSON válido (`json.loads` aceita)
- [x] escala com problema imprime a lista de pontos, nada mais
- [x] arquivo ausente: stderr com `ESCALA_NAO_ENCONTRADA` e saída 1
**Status:** [x] done

### Task 6
**Objective:** Cobrir as regras com teste automatizado.
**Requirements Covered:** NFR-005
**Design References:** Testing Strategy do design
**Actions:**
1. `backend/tests/` com apoio de cenários sintéticos.
2. Um teste por regra, com caso que viola e caso que não viola.
3. Testes de serviço sobre cópia temporária de `dados/`.
**Validation:**
- [x] `python -m unittest` roda 70 testes e passa
**Status:** [x] done

---

## Pendências desta spec

Nenhuma de escopo. O que falta é **processo**: `created` → `verified` → `audited`, marcado no roadmap.
