# Visão do produto

Sistema de escala 5x2 da Rede Aurora. Uma loja de shopping, onze vendedores, um gerente e um período de
quatro semanas para montar à mão.

## Direção de desenvolvimento

Este projeto é desenvolvido, mantido e evoluído por IA autônoma. Toda decisão técnica, arquitetural,
documental e operacional é otimizada para execução por IA ao longo de todo o ciclo de vida: clareza,
rastreabilidade, previsibilidade, automação, testabilidade e baixo acoplamento. Quando houver escolha entre
uma solução elegante e implícita e outra clara e explícita, vale a segunda.

---

## V1 — A escala sai da planilha

**Problema.** O gerente mantém a escala numa planilha. Ele não tem como saber se a escala que montou quebra
alguma regra, e cada mudança é manual.

**Entrega.** Um sistema em que dá para cadastrar os colaboradores e guardar a escala do período num arquivo
com formato fixo, que qualquer ferramenta consegue ler.

**Spec.** [1 — escala-base](specs/1-escala-base/requirements.md)

## V2 — O sistema sabe dizer o que está errado

**Problema.** Uma escala com alguém em seis dias seguidos, ou com um dia abaixo da cobertura mínima, só é
descoberta quando alguém reclama.

**Entrega.** Uma verificação única, usada tanto pela tela quanto por um comando de linha, que devolve os
pontos de atenção em JSON. A mesma função é a única fonte da verdade: não existem duas implementações das
regras.

**Spec.** [1 — escala-base](specs/1-escala-base/requirements.md)

## V3 — A loja fecha em feriado, e a escala sabe

**Problema.** O desenho do sistema no papel já previa "não escalar em feriado". Sem esse dado, o sistema
escala gente num dia em que a loja não abre e cobra cobertura mínima de um dia fechado.

**Entrega.** Um calendário de feriados em `dados/`, uma regra nova e três ajustes: feriado não tem cobertura
mínima, não conta como dia trabalhado e não faz a regra de carga semanal acusar quem não tinha como cumpri-la.

**Spec.** [2 — feriado](specs/2-feriado/requirements.md)

## V4 — O gerente não monta a escala à mão

**Problema.** Marcar onze pessoas em vinte e oito dias, respeitando carga, descanso, cobertura, férias e
preferências, é trabalho repetitivo e caro. O desenho no papel pede um botão **GERAR** e chama o motor de
"uma IA que monta a escala".

**Entrega.** Um gerador determinístico que devolve uma escala já aprovada pelo próprio verificador, ou uma
falha com o motivo. Preferências do gerente entram como restrição dura, mas continuam invisíveis ao
verificador.

**Specs.** [3 — gerador-e-painel](specs/3-gerador-e-painel/requirements.md) e [4 — gerador-cotas](specs/4-gerador-cotas/requirements.md), que faz o gerador resolver a instância sozinho.

## V5 — O funcionário consulta a própria escala

**Problema.** Sem uma tela, cada funcionário pergunta ao gerente em que dia trabalha.

**Entrega.** Um painel somente leitura, sem login, com a escala do período inteiro. O gerente continua com a
tela de edição.

**Spec.** [3 — gerador-e-painel](specs/3-gerador-e-painel/requirements.md)

## V6 — A entrega é verificável

**Problema.** Uma entrega que só o autor consegue conferir não é auditável.

**Entrega.** `verificar.cmd` imprime **apenas** o JSON dos pontos de atenção, com `[]` para uma escala limpa.
É o contrato externo do desafio e a prova objetiva de que a escala entregue está correta.

**Spec.** [1 — escala-base](specs/1-escala-base/requirements.md)
