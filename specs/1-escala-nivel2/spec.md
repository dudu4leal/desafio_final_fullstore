---
name: escala-nivel2
status: created
---

# Mini-spec: Escala 5x2 (4x3 para o Otávio), nível 2 (L004, 01/03/2027 a 28/03/2027)

## 1. Objetivo

Cadastrar e listar colaboradores, montar a escala à mão e mostrar os pontos de atenção.
Entregar `saida/escala.json` e `verificar.cmd` no formato do `CONTRATO.md`.
O nível 3 (sugestão automática de folgas) só entra se sobrar tempo. Está em "Fora de escopo".

## 2. Premissas (confirmadas pelo participante)

| # | Premissa |
|---|---|
| P1 | As anotações do gerente são **preferências**, não regras. Não geram ponto de atenção. |
| P1a | Pedidos de folga atuais: Kaique (C0033) às segundas, Tatiane (C0037) às terças, Bianca (C0031) aos sábados. Qualquer pessoa pode pedir o mesmo dia que outra. **A escala entregue precisa atender todos os pedidos e fechar a cobertura.** Como são preferências, o verificador não aponta. Isso é critério de aceite da escala (T7) e do nível 3. |
| P1b | Mudança por pedido do cliente: nem todos trabalham 5x2. A carga semanal é um dado de cada colaborador (`dias_trabalho_semana`). Coluna vazia vale 5. |
| P1c | Novo colaborador **C0040 Otávio**, vendedor, admitido em 2027-03-01, `dias_trabalho_semana = 4` (4x3). É o único com carga diferente. |
| P2 | O gerente (C0030) **não entra na conta**. Não é escalado e não conta na cobertura mínima. O sistema o reconhece pelo `cargo` igual a "gerente", sem diferenciar maiúsculas. Qualquer outro cargo (inclusive "Vendedora") entra no quadro. |
| P3 | Datas fora de `AAAA-MM-DD` são corrigidas **nos CSV**: `colaboradores.csv` (C1203) e `ferias.csv` (C0036). |
| P4 | O registro duplicado do C0033 é removido. As duas linhas são idênticas. |

Premissas propostas por mim e confirmadas pelo participante:

| # | Premissa |
|---|---|
| P5 | A pasta `dados/` é a fonte de dados. O cadastro de colaborador acrescenta uma linha em `colaboradores.csv`. Não há banco. |
| P6 | O ID de quem não está no cadastro (ou o do gerente) numa escala gera o tipo novo `colaborador_desconhecido`. |
| P7 | O cargo "Vendedora" (C0036) fica como está. O sistema não usa o cargo. |

Quadro resultante: **11 colaboradores** (C0031 a C0040 e C1203).

## 3. Requisitos funcionais

| ID | O que | Aceite |
|---|---|---|
| FR-01 | Listar colaboradores (id, nome, cargo, admissão, desligamento, dias por semana) | `GET /api/colaboradores` retorna 11 itens e a tela mostra a tabela |
| FR-02 | Cadastrar colaborador (id, nome, cargo, admissão, desligamento opcional, dias por semana de 1 a 6, padrão 5) | `POST` válido grava no CSV. ID repetido ou data inválida retorna 422 |
| FR-03 | Montar a escala à mão: grade colaborador × dia, clicando para marcar ou desmarcar trabalho | A tela mostra 28 dias e salva em `saida/escala.json` |
| FR-04 | Salvar e carregar a escala no formato do contrato | O arquivo salvo é lido de volta sem perda |
| FR-05 | Mostrar os pontos de atenção da escala atual | A tela lista os pontos e destaca as células e dias afetados |
| FR-06 | `verificar.cmd <escala.json>` imprime só o JSON dos pontos de atenção | Escala sem problemas imprime `[]`. A saída é só JSON válido |

### Regras verificadas (FR-05 e FR-06)

| Regra | `tipo` | `data` | `colaborador` | Detalhe |
|---|---|---|---|---|
| 1 (generalizada) | `folgas_semana` | segunda da semana | quem | Só vale na semana em que a pessoa está disponível nos 7 dias. Problema se o total de dias trabalhados ≠ `dias_trabalho_semana` da pessoa (5, ou 4 para o Otávio). A regra fixa "5x2 para todos" do briefing deixou de existir por pedido do cliente |
| 2 | `dias_seguidos` | o 6º dia seguido | quem | Um item por sequência. Atravessa semanas. Dia indisponível conta como folga |
| 3 | `domingo_no_mes` | `null` | quem | Nenhum domingo de folga no período. Domingo indisponível conta como folga |
| 4 | `cobertura_minima` | o dia | `null` | Trabalhadores do quadro < mínimo do dia da semana. O gerente não conta. Só conta quem está escalado **e disponível** naquele dia, então escalar alguém em férias gera `indisponivel` e não esconde o buraco de cobertura |
| 5 | `indisponivel` | o dia | quem | Escalado em férias, antes da admissão ou depois do desligamento |
| extra | `colaborador_desconhecido` | o dia | o ID | Ver P6 |

Cada item também leva uma `mensagem` legível (permitido pelo contrato).

## 4. Requisitos não funcionais

- **NFR-01** Só biblioteca padrão do Python. Nenhuma dependência nova.
- **NFR-02** Roda com um comando. README com as instruções.
- **NFR-03** Sem segredos. O servidor escuta só em `127.0.0.1`.
- **NFR-04** Erros com código estável e mensagem útil (`{ "error": { "code", "detail" } }`). Nada de `except` genérico que engole erro.

## 5. Arquitetura

Camadas, com dependência `api → aplicacao → dominio ← infra`.

```
backend/
  dominio/       # Colaborador, Escala, regras e verificador (puro, sem I/O)
  aplicacao/     # casos de uso: listar, cadastrar, salvar/carregar escala, verificar
  infra/         # leitura e escrita dos CSV e do escala.json
  api/           # servidor HTTP (http.server) e a CLI do verificar
  tests/         # unittest
frontend/        # index.html, style.css, app.js (fetch na API)
verificar.cmd    # chama a CLI do verificador
```

Decisões:

- **D1** O verificador é uma função pura: `verificar(escala, quadro, ferias, cobertura) → lista de pontos`. A API e o `verificar.cmd` usam a mesma função, então não há duas fontes da verdade.
- **D2** Servidor com `http.server` da biblioteca padrão e o front estático servido por ele. Sem framework.
- **D3** `verificar.cmd` roda `python -m backend.api.cli "%~1"`. Sem `-I`: ele tira a pasta atual do caminho de módulos e o `backend` deixa de ser encontrado (testado com Python 3.14.3). Imprime só o JSON, com `ensure_ascii=True` para a `mensagem` acentuada não ser corrompida pelo console do Windows. Erros vão para o stderr, com código de saída ≠ 0.
- **D4** Disponibilidade de uma pessoa num dia: `admissão ≤ dia ≤ desligamento` (se houver) e fora de qualquer férias.

## 6. Casos de borda

- E1 Semana com férias, admissão ou desligamento: a regra 1 não se aplica. As regras 2 a 5 continuam valendo.
- E2 Sequência de trabalho que passa da semana 1 para a 2: um único `dias_seguidos`, na data do 6º dia.
- E3 Sequência de 7 ou mais dias: ainda um item só por sequência.
- E4 Data no `escala.json` fora do período, ou sem lista: tratada como dia sem ninguém.
- E5 Arquivo da escala inexistente ou JSON inválido: erro claro no stderr, sem stack trace.
- E6 Loja da escala diferente de L004: erro claro.
- E7 Datas em `dados/` fora do padrão ISO: rejeitadas com mensagem (não corrigidas em silêncio).

## 7. Estratégia de testes (`python -m unittest`)

Um teste por regra, sempre com um caso que viola e um que não viola:

1. Regra 1: semana com 4, 5 e 6 dias para quem tem 5; 4 dias é correto para o Otávio; semana com férias ou admissão no meio isenta.
2. Regra 2: 5 dias seguidos ok, 6 dias gera item. Sequência atravessando semanas. Sequência de 7 dias gera um item só.
3. Regra 3: com e sem domingo de folga. Domingo de férias conta como folga.
4. Regra 4: dia abaixo do mínimo e dia exato no mínimo. O gerente não conta.
5. Regra 5: escalado em férias, antes da admissão e depois do desligamento.
6. Escala perfeita retorna `[]`.
7. CLI: a saída é JSON puro, e o código de saída é ≠ 0 para arquivo inválido.
8. Dados reais: `dados/` carrega com 11 colaboradores e sem erro de data.
9. Pedidos de folga (P1a): na escala final da L004, Kaique não trabalha às segundas, Tatiane às terças e Bianca aos sábados. Um teste confere isso no `saida/escala.json`.

## 8. Plano de entrega (commits pequenos, em português)

| # | Cobre | Fatia | Verificação |
|---|---|---|---|
| T1 | P1a, P1c, P3, P4 | Ajustar os dados: remover a duplicata do C0033, converter as datas, criar a coluna `dias_trabalho_semana` (5 para todos), incluir o C0040 Otávio com 4 e atualizar a `anotacao_do_gerente` do Kaique (folga às segundas) e da Tatiane (folga às terças) | `Select-String -Pattern '\d\d/\d\d/\d{4}' dados\*.csv` não acha nada. `colaboradores.csv` tem 12 linhas de dados (o gerente, C0031 a C0039, C1203 e C0040) |
| T2 | FR-01, E7 | Domínio e leitura dos CSV, com testes | `python -m unittest` verde |
| T3 | Regras 1 a 5, P6 | As regras no verificador, com testes | `python -m unittest` verde |
| T4 | FR-06, E5, E6 | CLI e `verificar.cmd` | `verificar.cmd` num `escala.json` de teste imprime JSON puro |
| T5 | FR-01, FR-02, FR-04, FR-05 | API: listar e cadastrar colaboradores, salvar e carregar escala, verificar | `curl` em cada rota |
| T6 | FR-03, FR-05 | Front: tabela de colaboradores, grade da escala, painel de pontos de atenção | Teste manual no navegador |
| T7 | P1a | Montar `saida/escala.json` da L004 atendendo os pedidos de P1a, e conferir com `verificar.cmd`. **Como montar: opção (c), decidida pelo participante** (ver seção 9): a IA propõe a grade e o `verificar.cmd` confere, repetindo até dar `[]` | `verificar.cmd` imprime `[]` e o teste 9 passa |
| T8 | NFR-02 | README com os comandos | Seguir o README do zero |

O `DECISOES.md` é seu e não será tocado.

## 9. Riscos

- **Cobertura apertada.** O mínimo semanal soma 43 pessoas-dia. Em semana cheia, a capacidade é 54 (10 pessoas × 5 + o Otávio × 4). Na semana de 8 a 14 o C0035 está de férias, e nas semanas 3 e 4 há a saída da C0038, a entrada da C1203 e as férias da C0036. Com o Otávio sobra folga, mas o **sábado 20/03 não tem folga nenhuma**: sem a Bianca (P1a), só 8 pessoas estão disponíveis (Sabrina, Kaique, Lucas, Marcelo, Tatiane, Rafael, Paula e Otávio) e o mínimo é 8, então as 8 precisam trabalhar. Se não fechar, eu aviso o que sobrou.
- **Como montar a escala (T7): opção (c), decidida.** Marcar 11 pessoas × 28 dias à mão é trabalhoso e propenso a erro. Descartadas: (a) à mão pela grade e (b) um script de busca com restrições, que já é quase o nível 3. A IA propõe a grade e o `verificar.cmd` confere, repetindo até dar `[]` e os pedidos de P1a estarem atendidos. Quem confere é o `verificar.cmd`, não a IA. Se não fechar, o que sobrar é reportado.
- **Conflito com o briefing.** O `CONTRATO.md` define a regra 1 como "5 dias e 2 folgas". Por pedido do cliente ela virou "N dias por pessoa". Um verificador externo pode divergir no caso do Otávio.
- **Preferências do gerente (P1)** não são verificadas. Se quiser usá-las no nível 3, viram critério de desempate.

## 10. Fora de escopo

- **Nível 3** (folgas automáticas). Fica para depois do nível 2 estar verificado.
- Autenticação, banco de dados, Docker, múltiplas lojas, edição ou exclusão de colaborador, importação de CSV.
- Verificar as preferências do gerente.
