---
name: escala-automatica-painel
status: created
---

# Tasks — Escala automática e painel

Ordem obrigatória: **spec 1 (T2–T5) antes desta**. O gerador usa `verificar()` e a leitura dos CSV da spec 1.

---

### Task 1
**Objective:** Tornar as preferências um dado explícito.
**Requirements Covered:** PS2, C3, C4
**Design References:** AD-2
**Actions:**
1. Criar `dados/preferencias.csv` com cabeçalho `colaborador_id,dia_semana` e uma linha por pedido:
   `C0033,seg`, `C0037,ter`, `C0031,sab`.
2. Documentar o arquivo em `dados/LEIAME.md` (o que é, o que significa cada `dia_semana`).
3. Não alterar `colaboradores.csv` nesta task.

**Validation:**
- [ ] `dados/preferencias.csv` tem exatamente 3 linhas de dados e usa `seg,ter,qua,qui,sex,sab,dom`
- [ ] `dados/LEIAME.md` menciona `preferencias.csv`
- [ ] `colaboradores.csv` sem diferença no `git diff`

**Status:** [ ] pending

---

### Task 2
**Objective:** Ler as preferências e saber se uma escala as atende.
**Requirements Covered:** FR-02
**Design References:** AD-2
**Actions:**
1. `backend/dominio/preferencias.py`: `Preferencia(colaborador_id, dia_semana)` e
   `carregar_preferencias(caminho) -> list[Preferencia]` (infra pode ficar em `backend/infra/`, se preferir
   não misturar I/O no domínio).
2. `preferencias_atendidas(escala, prefs) -> list[str]` — função pura, devolve as violações legíveis.
3. Testes: preferência respeitada, preferência violada, pessoa com preferência que não aparece na escala.

**Validation:**
- [ ] `python -m unittest` verde
- [ ] Teste que viola a preferência do C0033 retorna exatamente 1 item

**Status:** [ ] pending

---

### Task 3
**Objective:** Calcular disponibilidade e resolver o domingo de folga fora da busca.
**Requirements Covered:** FR-09, E2, E4
**Design References:** AD-4, D4 da spec 1
**Actions:**
1. `disponibilidade(quadro, ferias, periodo) -> dict[colaborador_id][data] -> bool`, com extremos inclusivos
   em admissão, desligamento e férias.
2. `atribuir_domingos_de_folga(quadro, disp, cobertura, periodo) -> dict[colaborador_id][data]`, em round-robin
   por `colaborador_id`, respeitando `disponíveis - mínimo`. Pessoas com domingo indisponível ficam de fora.
3. Devolver `Falha` quando não couber todo mundo.
4. Testes: pessoa com férias pegando domingo não recebe atribuição; quadro sintético pequeno onde não cabe.

**Validation:**
- [ ] `python -m unittest` verde
- [ ] Na L004, o resultado tem 7 pessoas atribuídas e 4 fora (C0035, C0036, C0038, C1203)

**Status:** [ ] pending

---

### Task 4
**Objective:** A busca que monta a escala.
**Requirements Covered:** FR-01, FR-03, FR-04, FR-05, E1, E3, E7
**Design References:** AD-1, AD-3, Passo 2 do solver
**Actions:**
1. `backend/dominio/gerador.py`: `gerar_escala(quadro, disp, cobertura, prefs, orcamento=200_000) -> Proposta | Falha`.
2. DFS por semana e por pessoa, com as quatro podas do design (preferência, domingo, regra 2 com carry-in,
   cobertura com `confirmados + capazes`).
3. Ordem de variáveis e de valores fixa, sem `random`. Contar nós e parar no orçamento.
4. `Falha` com `codigo` e `detalhe` (semana, dia e restrição que travou).
5. Testes 1 a 8 da estratégia de testes do design, todos com instância sintética.

**Validation:**
- [ ] `python -m unittest` verde
- [ ] Orçamento de 1 nó devolve `Falha`, não exceção
- [ ] Duas execuções produzem JSON idêntico

**Status:** [ ] pending

---

### Task 5
**Objective:** Expor o gerador pela API, com aprovação do verificador.
**Requirements Covered:** FR-01, FR-05, NFR-05, E6, E7
**Design References:** AD-1, Fluxo de dados
**Actions:**
1. `backend/aplicacao/sugerir_escala.py`: carrega CSV e preferências, chama o gerador, chama `verificar()`,
   chama `preferencias_atendidas()`.
2. Rota `POST /api/escala/sugerir` no módulo de servidor da spec 1: 200 com `{ "data": <escala> }`,
   ou 409 com `{ "error": { "code": "SOLVER_SEM_SOLUCAO", "detail": "..." } }`.
3. Não gravar arquivo nesse caminho (E6).
4. Testes: 200 com `verificar() == []`; 409 em instância sintética impossível.

**Validation:**
- [ ] `curl -X POST http://127.0.0.1:<porta>/api/escala/sugerir` devolve 200 e a escala
- [ ] `saida/escala.json` continua intocado depois da chamada
- [ ] `verificar.cmd` aplicado à proposta imprime `[]`

**Status:** [ ] pending

---

### Task 6
**Objective:** Tela read-only para os funcionários.
**Requirements Covered:** FR-06, FR-07, FR-08, PS4, PS5
**Design References:** AD-5
**Actions:**
1. `frontend/painel.html` + `frontend/painel.js`, reaproveitando `style.css`.
2. Grade dia × pessoa (28 colunas de data, 11 linhas), marcando trabalho e folga, com legenda.
3. Resumo por pessoa: total de dias trabalhados no período e quantos domingos de folga.
4. Estado vazio quando `GET /api/escala` não tem escala salva.
5. Nenhuma chamada de escrita. `GET /painel` serve a página.
6. Layout utilizável em tela estreita (celular).

**Validation:**
- [ ] `curl -i http://127.0.0.1:<porta>/painel` devolve 200
- [ ] Página mostra 28 datas e 11 pessoas
- [ ] Sem escala salva, mostra mensagem e não erro
- [ ] Nenhum `POST` no `painel.js`

**Status:** [ ] pending

---

### Task 7
**Objective:** Produzir a entrega real da L004 a partir do gerador.
**Requirements Covered:** FR-01, FR-02, FR-09
**Design References:** AD-1, Riscos
**Actions:**
1. Chamar `POST /api/escala/sugerir` sobre a L004.
2. Se falhar, usar o `detail` para saber onde travou e registrar o resultado no `DECISOES.md` — **o
   participante escreve, a IA não**.
3. Salvar a proposta com a rota de salvar da spec 1, gerando `saida/escala.json`.
4. Conferir com `verificar.cmd saida\escala.json` e com o teste 9 do design.

**Validation:**
- [ ] `verificar.cmd saida\escala.json` imprime `[]`
- [ ] Kaique sem segunda, Tatiane sem terça, Bianca sem sábado no arquivo
- [ ] C0030 ausente do arquivo
- [ ] `saida/escala.json` respeita `loja`, `inicio` e `fim` do `CONTRATO.md`

**Status:** [ ] pending

---

### Task 8
**Objective:** Deixar o sistema rodável por quem não escreveu.
**Requirements Covered:** NFR-06
**Design References:** —
**Actions:**
1. README: um comando para subir, como abrir o painel, como pedir uma sugestão, como verificar uma escala.
2. Registrar limitações reais (o que o gerador não otimiza, o que fica fora de escopo).

**Validation:**
- [ ] Seguir o README do zero, num terminal limpo, sobe e responde

**Status:** [ ] pending

---

## Definition of Done

- [ ] `python -m unittest` verde
- [ ] `verificar.cmd saida\escala.json` imprime `[]`
- [ ] `GET /painel` responde 200 e mostra a escala
- [ ] Nenhum segredo, nenhuma dependência nova
- [ ] `git status` revisado antes de cada commit
- [ ] Spec 1 não foi alterada
