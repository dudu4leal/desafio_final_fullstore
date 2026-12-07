---
name: gerador-e-painel
status: created
---

# Tasks — Gerador, telas e painel

Ordem obrigatória: specs 1 e 2 `audited`. O gerador usa `verificar()` completo, com feriado.

---

### Task 1
**Objective:** Tornar as preferências um dado explícito.
**Requirements Covered:** PS2, C3
**Design References:** tabela de módulos
**Actions:**
1. Criar `dados/preferencias.csv` com `colaborador_id,dia_semana` e as três linhas: `C0033,seg`, `C0037,ter`,
   `C0031,sab`.
2. Documentar em `dados/LEIAME.md` os valores aceitos de `dia_semana`.
**Validation:**
- [ ] o arquivo tem 3 linhas de dados e usa `seg,ter,qua,qui,sex,sab,dom`
- [ ] `dados/LEIAME.md` menciona `preferencias.csv`

**Status:** [ ] pending

---

### Task 2
**Objective:** Saber se uma escala atende as preferências.
**Requirements Covered:** FR-002
**Design References:** ADR-001
**Actions:**
1. `backend/dominio/preferencias.py`: `Preferencia`, `carregar_preferencias` (em `dados.py`) e
   `preferencias_atendidas(escala, prefs) -> list[str]`.
2. Testes: preferência atendida, violada, pessoa ausente da escala.

**Validation:**
- [ ] `python -m unittest backend.tests.test_preferencias` verde
- [ ] uma escala com C0033 na segunda devolve exatamente 1 violação

**Status:** [ ] pending

---

### Task 3
**Objective:** Calcular disponibilidade, capacidade e o domingo de folga.
**Requirements Covered:** FR-001, FR-004
**Design References:** passos 0 e 1 do algoritmo, ADR-006
**Actions:**
1. `capacidade_folga(disponibilidade, cobertura, feriados, periodo)` por dia.
2. `atribuir_domingos_de_folga(...)` em ordem de ID, escolhendo o domingo com menos folgas e vaga disponível.
3. `Falha` quando não couber todo mundo.
4. Testes: pessoa com domingo indisponível não recebe atribuição; quadro sintético sem vaga falha.

**Validation:**
- [ ] na L004, 7 pessoas recebem domingo e as outras 4 ficam de fora
- [ ] `python -m unittest` verde

**Status:** [ ] pending

---

### Task 4
**Objective:** A busca que monta a semana.
**Requirements Covered:** FR-001, FR-003, FR-004, E1, E2, E4, E5, E6
**Design References:** passo 2 do algoritmo, **L3**
**Actions:**
1. `backend/dominio/gerador.py`: `gerar_escala(...) -> Proposta | Falha`.
2. Enumeração de folgas por pessoa/semana, com as seis podas do design.
3. Ordem fixa de variáveis e valores; contador de nós e orçamento.
4. **Antes de tudo:** validar a poda 5 com um caso de mão (L3). `restante < faltando` poda; o contrário trava.
5. `Falha` com `codigo` e `detalhe` (semana, dia e restrição).
6. Testes 2 a 8 da estratégia de testes.

**Validation:**
- [ ] `python -m unittest` verde
- [ ] orçamento de 1 nó devolve `Falha`, não exceção
- [ ] duas execuções produzem JSON idêntico

**Status:** [ ] pending

---

### Task 5
**Objective:** Expor o gerador pela API, com aprovação do verificador.
**Requirements Covered:** FR-001, FR-004, C1, C4, E1
**Design References:** ADR-002, fluxo de dados
**Actions:**
1. `servico.sugerir_escala`: carrega dados, chama o gerador, `verificar()`, `preferencias_atendidas()`.
2. `POST /api/escala/sugerir`: 200 com `{ data: <escala> }` ou 409 `SOLVER_SEM_SOLUCAO`.
3. Não gravar arquivo nesse caminho.
4. Testes: 200 com `verificar() == []`; 409 em instância impossível.

**Validation:**
- [ ] `curl -X POST .../api/escala/sugerir` devolve 200 e a escala
- [ ] `saida/escala.json` continua intocado depois da chamada

**Status:** [ ] pending

---

### Task 6
**Objective:** Alterar e desligar colaborador.
**Requirements Covered:** FR-006, E8, E9
**Design References:** ADR-004
**Actions:**
1. `dados.atualizar_colaborador(caminho, colaborador)`: reescreve a linha do ID, preservando as demais.
2. `PUT /api/colaboradores/<id>` com 404 `COLABORADOR_NAO_ENCONTRADO`.
3. Desligar é a mesma rota com `data_desligamento` preenchida.
4. Testes: alteração altera só a linha certa; ID inexistente dá 404.

**Validation:**
- [ ] `git diff` do CSV depois de alterar mostra uma linha modificada
- [ ] `python -m unittest` verde

**Status:** [ ] pending

---

### Task 7
**Objective:** Tela do lojista.
**Requirements Covered:** FR-005, FR-006, FR-007, FR-008, NFR-006
**Design References:** tabela de telas
**Actions:**
1. Cadastro em duas etapas: dados e depois dias/carga.
2. Listagem com alterar, desligar e trocar dia.
3. Grade de 28 dias × 11 pessoas com EDIT por célula, GERAR e Salvar.
4. Painel de pontos de atenção, destacando célula, dia e pessoa afetados.

**Validation:**
- [ ] `GET /` responde 200 e a grade mostra 28 dias e 11 pessoas
- [ ] GERAR preenche a grade e Verificar mostra `[]`
- [ ] Salvar grava `saida/escala.json`

**Status:** [ ] pending

---

### Task 8
**Objective:** Painel dos funcionários.
**Requirements Covered:** FR-009, FR-010, FR-011, PS6
**Design References:** tabela de telas
**Actions:**
1. `frontend/painel.html` servido em `/painel`, consumindo só rotas de leitura.
2. Grade do período com os dias de trabalho de cada pessoa e resumo por pessoa.
3. Estado vazio quando não há escala salva.
4. Layout utilizável em tela estreita.

**Validation:**
- [ ] `GET /painel` responde 200
- [ ] sem escala salva, mostra mensagem e não erro
- [ ] nenhum `POST` no JavaScript do painel

**Status:** [ ] pending

---

### Task 9
**Objective:** Fechar a entrega.
**Requirements Covered:** FR-012, E3
**Design References:** riscos do design
**Actions:**
1. Rodar o gerador na L004; se falhar, ler o diagnóstico e reportar o que sobrou. **O `DECISOES.md` é do
   participante**: a IA não escreve nele.
2. Salvar a proposta em `saida/escala.json`.
3. Conferir com `verificar.cmd saida\escala.json` e com o teste 9.

**Validation:**
- [ ] `verificar.cmd saida\escala.json` imprime `[]`
- [ ] C0033 sem segunda, C0037 sem terça, C0031 sem sábado
- [ ] C0030 ausente
- [ ] nenhum colaborador em 26/03
- [ ] o arquivo respeita `loja`, `inicio` e `fim` do contrato

**Status:** [ ] pending
