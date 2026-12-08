---
name: gerador-e-painel
status: implemented
---

# Tasks — Gerador, telas e painel

Ordem obrigatória: specs 1 e 2 `audited`. O gerador usa `verificar()` completo, com feriado.

**Estado:** as nove tarefas foram executadas. As marcadas têm evidência no histórico, na suíte (124 testes) ou na
medição do `POST /api/escala/sugerir`; não são promessa.

## Tasks

### Task 1
**Objective:** Tornar as preferências um dado explícito.
**Requirements Covered:** PS2, C3, FR-013
**Design References:** tabela de módulos
**Actions:**
1. Criar `dados/preferencias.csv` com `colaborador_id,dia_semana` e as três linhas: `C0033,seg`, `C0037,ter`,
   `C0031,sab`.
2. Documentar em `dados/LEIAME.md` os valores aceitos de `dia_semana` e que preferência não é regra.
**Validation:**
- [x] o arquivo tem 3 linhas de dados e usa `seg,ter,qua,qui,sex,sab,dom`
- [x] `dados/LEIAME.md` menciona `preferencias.csv`

**Status:** [x] done

---

### Task 2
**Objective:** Saber se uma escala atende as preferências.
**Requirements Covered:** FR-002, FR-013, E11
**Design References:** ADR-001, tabela de interfaces
**Actions:**
1. `backend/dominio/preferencias.py`: `Preferencia(colaborador_id, dia_semana: int)`, `indice_do_dia` e
   `preferencias_atendidas(escala, preferencias) -> list[str]`.
2. `backend/dados.py`: `carregar_preferencias(caminho) -> list[Preferencia]`.
3. `backend/erros.py`: `PREFERENCIA_INVALIDA`.
4. Testes: preferência atendida, violada, pessoa ausente da escala, dia inválido.

**Validation:**
- [x] `python -m unittest backend.tests.test_preferencias` verde
- [x] uma escala com C0033 na segunda devolve exatamente 1 violação

**Status:** [x] done

---

### Task 3
**Objective:** Calcular a capacidade de folga e pré-atribuir o domingo.
**Requirements Covered:** FR-001, FR-004, E2, E5
**Design References:** passos 0 e 1 do algoritmo, ADR-006
**Actions:**
1. `backend/dominio/gerador.py`: `Falha(codigo, detalhe)` e
   `capacidade_folga(disponibilidade, cobertura, feriados, periodo) -> dict[date, int]`, com dia fechado
   valendo `disponíveis(d)`.
2. `atribuir_domingos_de_folga(quadro, disponibilidade, cobertura, feriados, periodo) -> dict[str, date] | Falha`,
   em ordem de ID, escolhendo o domingo com menos folgas atribuídas e vaga livre.
3. `Falha` quando não couber todo mundo, citando o ID e os domingos tentados.
4. Testes 5 e 15 (domingo de feriado não consome vaga) e os casos de falha da estratégia.

**Validation:**
- [x] na L004, 7 pessoas recebem domingo e as outras 4 ficam de fora
- [x] `python -m unittest backend.tests.test_gerador` verde (12 testes)

**Status:** [x] done

---

### Task 4
**Objective:** A busca que monta a semana.
**Requirements Covered:** FR-001, FR-003, FR-004, E1, E2, E4, E5, E6, E10
**Design References:** passo 2 do algoritmo, **L3**
**Actions:**
1. `backend/dominio/gerador.py`: `gerar_escala(quadro, disponibilidade, cobertura, feriados, preferencias,
   periodo, orcamento=200_000) -> Escala | Falha`.
2. Enumeração de folgas por pessoa/semana, com as seis podas do design.
3. Ordem fixa de variáveis e valores; contador de nós e orçamento.
4. **Antes de tudo:** validar a poda 5 com um caso de mão (L3). `restante < faltando` poda; o contrário trava.
5. `Falha` com `codigo` e `detalhe` (semana, dia e restrição).
6. Testes 2 a 8 e 12 da estratégia de testes.

**Validation:**
- [x] `python -m unittest` verde
- [x] orçamento de 1 nó devolve `Falha`, não exceção
- [x] duas execuções produzem JSON idêntico

**Status:** [x] done

---

### Task 5
**Objective:** Expor o gerador pela API, com aprovação do verificador.
**Requirements Covered:** FR-001, FR-004, C1, C4, E1, E10
**Design References:** ADR-002, fluxo de dados
**Actions:**
1. `servico.sugerir_escala(caminhos, orcamento=200_000) -> Escala`: carrega dados e preferências, chama o
   gerador, `verificar()` e `preferencias_atendidas()`; falha vira `ErroAplicacao` 409.
2. `POST /api/escala/sugerir`: 200 com `{ "data": <escala> }` ou 409 `SOLVER_SEM_SOLUCAO`.
3. Não gravar arquivo nesse caminho.
4. Testes: 200 com `verificar() == []`; 409 em instância impossível.

**Validation:**
- [x] `curl -X POST .../api/escala/sugerir` devolve 200 e a escala — medido em **2,8 s** (NFR-003 pede até 10 s)
- [x] duas chamadas seguidas devolvem o mesmo JSON (teste 16)
- [x] `saida/escala.json` continua intocado depois da chamada

**Status:** [x] done

---

### Task 6
**Objective:** Alterar e desligar colaborador.
**Requirements Covered:** FR-006, E8, E9
**Design References:** ADR-004, tabela de tratamento de erro
**Actions:**
1. `dados.atualizar_colaborador(caminho, colaborador)`: reescreve a linha do ID, preservando as demais.
2. `servico.alterar_colaborador(caminhos, colaborador_id, pedido)`.
3. `PUT /api/colaboradores/<id>`: 200; ID inexistente 404 `COLABORADOR_NAO_ENCONTRADO`; corpo que tenta trocar
   o `id` 422 `PEDIDO_INVALIDO`; `data_desligamento` anterior à admissão 422 `DATA_INVALIDA`.
4. Desligar é a mesma rota com `data_desligamento` preenchida.
5. Testes 13 e 14 da estratégia.

**Validation:**
- [x] `git diff` do CSV depois de alterar mostra uma linha modificada
- [x] `python -m unittest` verde

**Status:** [x] done

---

### Task 7
**Objective:** Tela do lojista.
**Requirements Covered:** FR-005, FR-006, FR-007, FR-008, NFR-006
**Design References:** tabela de telas
**Actions:**
1. Cadastro em duas etapas: dados e depois dias/carga.
2. Listagem com alterar, desligar e trocar dia.
3. Grade de 28 dias × 11 pessoas com EDIT por célula, GERAR e Salvar. EDIT altera só a tela; GERAR não grava;
   só Salvar chama `POST /api/escala`.
4. Marcar as células de feriado, sem exigir cobertura nelas; rodapé mostra `—` no dia fechado.
5. Painel de pontos de atenção, destacando célula, dia e pessoa afetados.

**Validation:**
- [x] `GET /` responde 200 e a grade mostra 28 dias e 11 pessoas
- [x] GERAR preenche a grade e Verificar mostra `[]`
- [x] Salvar grava `saida/escala.json`; nenhuma requisição de escrita parte do clique numa célula
- [x] a coluna de 26/03 aparece marcada como feriado

**Status:** [x] done

---

### Task 8
**Objective:** Painel dos funcionários.
**Requirements Covered:** FR-009, FR-010, FR-011, PS6
**Design References:** tabela de telas
**Actions:**
1. `frontend/painel.html` servido em `/painel` (rota fixa no servidor), com `frontend/painel.js` consumindo só
   rotas de leitura.
2. Grade do período com os dias de trabalho de cada pessoa e resumo por pessoa.
3. Estado vazio com a mensagem exata "Nenhuma escala publicada ainda.".
4. `viewport` e layout utilizável a 360 px, sem rolagem horizontal da página.

**Validation:**
- [x] `GET /painel` responde 200
- [x] sem escala salva, mostra a mensagem exata e não erro
- [x] nenhum `POST` no JavaScript do painel

**Status:** [x] done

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
- [x] `verificar.cmd saida\escala.json` imprime `[]`
- [x] C0033 sem segunda, C0037 sem terça, C0031 sem sábado
- [x] C0030 ausente
- [x] nenhum colaborador em 26/03
- [x] o arquivo respeita `loja`, `inicio` e `fim` do contrato

**Status:** [x] done

---

## Pendências

**Nenhuma.** A busca fechou a L004: `POST /api/escala/sugerir` responde 200 em 2,8 s e a escala devolvida passa em
`verificar()` com `[]` e nas três preferências. O `saida/escala.json` entregue agora é **produzido pelo gerador**,
como a spec 4 exigia; ele difere da escala que tinha sido derivada à mão, e é o gerador que passa a ser a fonte.

O que fechou a instância, depois de três tentativas medidas (todas em `management/specs/4-gerador-cotas/task.md`):

1. **memoização** dos estados de arraste por semana — cortou o retrabalho, mas sozinha não bastou;
2. **poda pelo arraste que a semana seguinte aceita** (`_limite_de_arraste`) — sozinha, piorou: concentrava a busca
   num único estado da semana 3;
3. **orçamento por rotação de domingo** — sozinha, também não bastou, mas revelou que uma das rotações chega à
   semana 3 gastando 52 nós, contra 20 000 da rotação zero.

A combinação de 2 e 3 é o que fecha: a rotação boa chega barato na semana 3, e lá a poda impede enumerar as
combinações que a semana 4 já recusaria. O pior caso (instância que não fecha, todas as 11 rotações esgotando o
orçamento) mede 4,6 s — ainda dentro dos 10 s da NFR-003.
