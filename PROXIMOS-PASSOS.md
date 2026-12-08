# Próximos passos — handoff

Documento de continuidade. **Não faz parte da entrega**: apague antes do `/terminar`, ou deixe, é inofensivo.
Escrito em 2026-12-07, 20:40, com a entrega obrigatória já válida.

> **Atualização (mesma data, mais tarde):** o problema descrito abaixo foi resolvido. O `POST
> /api/escala/sugerir` responde **200 em ~2,8 s**, a escala entregue é produzida pelo gerador e as specs 3 e 4
> estão `audited`. As seções 2 a 6 ficam como registro do diagnóstico da época, não como estado atual.

---

## 1. O que está entregue e válido

| Item | Estado |
|---|---|
| `saida/escala.json` | **válido** — `verificar.cmd saida\escala.json` imprime `[]` |
| Suíte | **123 testes, 0 falhas, 1 pulado** (`python -m unittest`) |
| `backend/` | domínio, regras, dados, serviço, API, CLI — completo |
| `frontend/` | tela do lojista (grade, EDIT, GERAR, Salvar, cadastro em 2 etapas) e painel `/painel` |
| `verificar.cmd` | contrato do `CONTRATO.md` |
| Specs 1 e 2 | `audited` |
| Spec 3 | `in-progress` — Tasks 5 e 7 abertas porque o GERAR devolve 409 |
| Spec 4 | `in-progress` — Tasks 1 a 4 feitas, 5 e 6 não |

**A escala entregue foi derivada por raciocínio, não pelo gerador.** Ela passa em `verificar()` com `[]` e atende
as três preferências. Isso é legítimo: foi a decisão registrada (solver no app, IA gera a escala).

## 2. O problema aberto

`saida\escala.json` é válido, mas o **botão GERAR não funciona**: `POST /api/escala/sugerir` responde 409.

O gerador (`backend/dominio/gerador.py`) passa as semanas 1, 2 e 3 e **esgota o orçamento na semana de 22/03**,
com 20 000, 50 000, 120 000 e 300 000 nós. Não é infactibilidade provada — a escala à mão existe.

**Causa mecânica:** a semana 4 só depende do arraste (dias consecutivos) que vem da semana 3. A busca, indo para
frente, explora as semanas 1–3 sem saber quais arrastes a semana 4 aceita. Ela adivinha.

## 3. Rota A — o que fazer agora

**Objetivo:** cortar o retrabalho com memoização de estados de arraste. Era código que existia antes da reescrita
da spec 4 e foi perdido.

O ponto-chave: no início de uma semana, **o único estado que influencia o resto da busca é o vetor de sequências**
(quantos dias seguidos cada pessoa trabalhou até o domingo anterior). Guardar os que já falharam é correto.

### Implementação

Em `gerador.py`:

1. `gerar_escala` cria `falhas = set()` **por rotação** (a atribuição do domingo muda o problema, então o memo não
   pode cruzar rotações) e passa adiante.
2. `resolver_periodo(..., falhas)` repassa para `resolver`.
3. Em `resolver(indice_semana)`:

```python
chave = (indice_semana, tuple(sequencia[p.id] for p in pessoas))
if chave in falhas:
    return False
...
# ao sair do laço sem sucesso:
falhas.add(chave)
return False
```

   `pessoas` está ordenado por id — a chave é determinística.

4. **Não** grave a chave quando a saída for por orçamento esgotado (`_OrcamentoEsgotado`): aquilo é corte por
   tempo, não prova de infactibilidade.

### Instrumentação (fazer junto, é o que decide se A basta)

Contar, por semana: nós visitados, estados distintos e acertos de memo. Se a falha continuar, o diagnóstico deve
dizer **em que semana e com quantos estados** — hoje ele só diz a semana.

## 4. Regra de parada

**21:45.** Se a L004 não fechar até lá, parar. Não começar a Rota B (resolver de trás para frente): ela é mais
forte, mas custa mais 1h de risco e você precisa de tempo para o fechamento.

Não fechando: a entrega continua válida. O registro honesto já está em
`management/specs/4-gerador-cotas/task.md` (seção "Resultado da implementação") e no roadmap.

## 5. Quando a busca fechar

1. Remover o decorador `@unittest.skip` do teste `AceiteL004` em `backend/tests/test_gerador.py`.
2. `python -m unittest` — 123+ testes verdes, 0 pulados.
3. Rodar `POST /api/escala/sugerir`, salvar em `saida/escala.json` (Task 6 da spec 4).
4. `cmd /c verificar.cmd saida\escala.json` → `[]` e conferir: C0033 sem segunda, C0037 sem terça, C0031 sem
   sábado, C0030 ausente, ninguém em 26/03.
5. `curl -m 20 -X POST .../api/escala/sugerir` deve responder em menos de 10 s (NFR-003). Se precisar de mais
   orçamento, subir `ORCAMENTO_PADRAO` mantendo o tempo abaixo de 10 s.
6. Marcar Tasks 5 e 6 da spec 4 como `[x]`, spec 4 → `implemented`, e fechar as Tasks 5 e 7 da spec 3.

## 6. Fatos para o `DECISOES.md` (seu arquivo, escreva você)

Hoje ele diz *"Não consegui realizar os testes"* — o que é falso. Fatos verificáveis:

- `python -m unittest` → 123 testes, 0 falhas (1 pulado, com motivo).
- `verificar.cmd saida\escala.json` → `[]`.
- A escala cobre 27 dias, sem ninguém em 26/03 (feriado), sem o gerente, atendendo os três pedidos de folga.
- O gerador determinístico não fecha a instância no orçamento; o GERAR responde 409 com diagnóstico.

## 7. Regras do repositório que não mudam

- **Nunca** reescrever histórico: sem `--amend` em commit enviado, sem rebase de publicado, sem squash, sem
  `push --force`. Erro se corrige com commit novo.
- O `DECISOES.md` é do participante: a IA não escreve nem altera.
- `prompts/` é registrado sozinho: não editar nem apagar; incluir nos commits.
- Só dados fictícios de `dados/`. Nenhum segredo no repositório.
- Commits pequenos, mensagem em português, uma ideia por commit.

## 8. Armadilhas que já custaram tempo

| Armadilha | Regra prática |
|---|---|
| Heredoc `<<'PY'` quebrando no bash do Git | usar `python -c` ou as ferramentas `write`/`edit` |
| **Crases dentro de `python -c "..."` entre aspas duplas** são executadas pelo shell e corrompem o arquivo | usar `python -c '...'` (aspas simples) ou, melhor, o editor |
| `edit` exige `Read` recente para pegar o `snippet_id` | reler antes de editar |
| `Falha` é truthy: devolver `Falha` de uma função que o chamador testa com `if` vira "sucesso" | conferir o tipo de retorno nas funções que mudaram de contrato |
| `resolver_periodo` devolve `bool`; não devolver `Falha` dele | idem |
| `dados.feriados.csv` é obrigatório: sem ele, toda verificação falha com `ARQUIVO_AUSENTE` | manter no git |
| Testes que criam repositório temporário copiam `ARQUIVOS_DE_DADOS` | ao adicionar CSV em `dados/`, incluir na tupla em `backend/tests/apoio.py` |

## 9. Mapa rápido do código

```
backend/dominio/modelo.py        Periodo, Colaborador, Ferias, Feriados, Cobertura, Escala, Ponto, Disponibilidade
backend/dominio/regras.py        verificar() e as cinco regras + feriado + desconhecido
backend/dominio/gerador.py       capacidade_folga, atribuir_domingos_de_folga, _preparar_semana,
                                 _cota_proporcional, _cotas_lexicograficas, _maximo_de_dias,
                                 _atribuir, gerar_escala, resolver_periodo
backend/dominio/preferencias.py  Preferencia, indice_do_dia, preferencias_atendidas
backend/dados.py                 CSV de dados/ + leitura/escrita do escala.json
backend/servico.py               casos de uso (listar, cadastrar, sugerir, alterar, verificar, contexto)
backend/api/servidor.py          rotas HTTP + estáticos + /painel
backend/api/cli.py               verificar.cmd
```

## 10. Comandos de verificação

```bash
python -m unittest                       # 123 testes
python -m compileall -q backend          # exit 0
cmd /c verificar.cmd saida\escala.json   # []
python -m backend.api.servidor 8771      # http://127.0.0.1:8771/ e /painel
```

## 11. Fechamento

`/terminar` faz o commit final, envia para o GitHub e confere se chegou. Antes dele, revisar `git status`.
