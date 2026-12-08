# Transcrição — Solução de Sistema de Escala 5x2

## Página 1

### Cabeçalho
* **Nome:** Eduardo Leal
* **Horário:** 16:48

### Enunciado (Texto impresso)
> **Instruções.** Você é a única pessoa de engenharia, de produto e de QA desta empresa. Leia a demanda e use as folhas em branco para desenhar a sua solução.
> * Escreva o seu nome em todas as folhas.
> * Não existe resposta certa: queremos ver como você pensa.
>
> **A demanda**
> Com o fim da escala 6x1, muitos lojistas vão precisar se adaptar à nova escala 5x2.
> Para isso, precisamos criar um sistema em que seja possível cadastrar os colaboradores de uma loja.
>
> **O que esperamos de você**
> 1. **Telas.** Quais telas o sistema tem, o que aparece em cada uma e como se vai de uma para outra.
> 2. **Configurações.** O que o lojista pode ajustar no sistema.
> 3. **Regras de negócio.** As regras que o sistema precisa respeitar.

### Resposta (Texto manuscrito)
Primeiro, uma tela com os campos para adicionar os dados do colaborador, como: nome, cpf, idade, etc. Após cadastrar, ele leva para os dias da semana que este colaborador vai trabalhar. Após esta etapa teremos uma tela com todos os funcionários, com as opções de alterar, desligar, trocar (caso o funcionário precise ir num dia diferente) e seus dias fixos. É importante ajustar regras para um funcionário não trabalhar em feriados, dias de folga e férias, assim conseguimos garantir que ninguém caia num dia errado. Outra regra importante que o sistema deve ter é que todo funcionário deve ter ao menos 2 dias de folga.

---

## Página 2

### Resposta (Texto manuscrito)
O motor do sistema seria uma IA que entenderia os dias que o funcionário pode trabalhar, os feriados, férias e descansos semanais e montaria a escala de forma prática e eficaz.

A escala pode ser alterada manualmente em caso de erro.

A escala fica disponível numa tela com os dias da semana para os funcionários e para o lojista, ao final do processo.

Caso ocorra algum imprevisto (como um funcionário adoecer), a escala pode ser alterada durante a semana.

### Esboços das Telas (Wireframes)
1. **Tela de cadastro:** Ícone de perfil no topo, campos de entrada `NOME` e `CPF`, e um botão `[CADASTRAR]` na parte inferior.
2. **Tela de listagem:** Lista contendo `FUNC A`, `FUNC B`, `FUNC C`, cada um com um ícone de ação/edição ao lado direito.
3. **Tela da escala:** Grade com as colunas `SEG`, `TER`, `QUA`, `QUI`, `SEX`, botão `[EDIT]` no canto inferior esquerdo e botão `[GERAR]` no canto inferior direito.

### Assinatura
* Eduardo Leal