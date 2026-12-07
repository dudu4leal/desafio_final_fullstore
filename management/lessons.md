# Lições aprendidas

Registros do que custou tempo neste projeto. Cada lição tem o sintoma e a regra que evita repetir.

## L1 — `date.fromisoformat` é mais permissivo que o contrato

**Sintoma.** O contrato pede `AAAA-MM-DD`, mas `date.fromisoformat("20270301")` funciona a partir do Python 3.11.
Um arquivo fora do padrão passaria calado.

**Regra.** Conferir o formato com expressão regular antes de converter. `data_iso()` em
`backend/dominio/modelo.py` faz isso e levanta `ValueError` para o resto.

## L2 — Dia indisponível precisa quebrar a sequência de trabalho

**Sintoma.** Um teste falhou porque a pessoa escalada em dia de férias continuava contando para "seis dias
seguidos". O briefing diz que dia indisponível conta como dia sem trabalho.

**Regra.** Regras 2 e 3 contam **trabalho de fato** (`escalado` **e** `disponível` **e** loja aberta), não
"está na lista". Escalar alguém de férias gera `indisponivel`, e o dia não soma sequência.

## L3 — Poda de busca invertida não falha, ela trava

**Sintoma.** O script de geração rodou seis minutos e não terminou. A poda dizia "se a folga que sobra é maior
que a folga que falta, abandone o ramo" — o contrário do correto. Ela cortava os ramos viáveis e explorava os
impossíveis.

**Regra.** Poda errada não gera resultado errado: gera espera. Ao escrever poda, testar com um caso pequeno
onde a resposta é conhecida, e conferir o **sentido** da desigualdade contra um exemplo de mão.

## L4 — O gerente tem que ser filtrado no domínio

**Sintoma.** Um teste passou a lista completa de colaboradores e o gerente deixou de ser `desconhecido`: ele
passou a contar na cobertura.

**Regra.** Regra de negócio não depende do chamador lembrar. `verificar()` e `Disponibilidade` filtram o
gerente por conta própria. Quem chama pode passar tudo.

## L5 — `git add -A` arrasta as sobras da ferramenta

**Sintoma.** Um `git add -A` levou `templates/`, `package-lock.json` e `test_nuget.bat` para dentro de um commit
de refatoração.

**Regra.** Adicionar caminho por caminho (`git add backend verificar.cmd`). Como o histórico não se reescreve
(AGENTS regra 2), o conserto foi um commit novo removendo do índice e ampliando o `.gitignore`.

## L6 — CSV no Windows: CRLF e `csv` com `lineterminator`

**Sintoma.** Os CSV do projeto usam CRLF. Acrescentar linha por concatenação de texto corromperia campos com
vírgula dentro (as anotações do gerente têm).

**Regra.** Sempre usar o módulo `csv`, com `lineterminator="\r\n"` ao escrever e `newline=""` ao abrir. Antes de
acrescentar, garantir que o arquivo termina em quebra de linha.

## L7 — Console do Windows corrompe acento no stdout

**Sintoma.** A mensagem "não encontrei" saía trocada no terminal, e o contrato exige JSON puro na saída.

**Regra.** `ensure_ascii=True` na saída padrão (ADR-008). O texto legível vai para o stderr.

## L8 — Spec antes do código, mesmo com pressa

**Sintoma.** Um feriado foi implementado direto, sem spec, e precisou ser guardado no `git stash` para voltar ao
fluxo.

**Regra.** Mudança de regra de negócio entra pela spec (`CONTEXTO-IA.md` §2.3). O custo de escrever a spec é
menor que o de refazer e explicar. Se o código já existe sem spec, a spec se escreve depois como regularização
e isso fica registrado no roadmap.
