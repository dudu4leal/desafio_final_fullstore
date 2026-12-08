# Desafio final do Programa de Estágio FullStore: Escala 5x2

Repositório modelo do Bloco 3. Cada participante cria a sua cópia, privada, a partir dele.

**Comece pelo [BRIEFING.md](BRIEFING.md):** o problema, as regras da escala e o que entregar.

## Como rodar

Precisa só de **Python 3.10 ou mais novo**, executado da raiz do repositório. O sistema usa apenas a biblioteca padrão:
não há nada para instalar, nem banco, nem chave de API.

```bash
python -m unittest                      # 123 testes (1 pulado, com o motivo no decorator)
python -m backend.api.servidor          # sobe em http://127.0.0.1:8000/
python -m backend.api.servidor 8771     # ou em outra porta
```

Com o servidor no ar:

- **`/`** — tela do lojista: cadastro em duas etapas, listagem com alterar e desligar, grade do período com **EDIT** e
  **GERAR**, e o painel de pontos de atenção.
- **`/painel`** — a escala do período inteiro, somente leitura, para os funcionários.

Para conferir a escala entregue no formato do contrato, sem precisar do servidor:

```bat
verificar.cmd saida\escala.json          :: imprime [] quando a escala não tem ponto de atenção
```

O resultado esperado para a escala deste repositório é `[]`. O botão **GERAR** (nível 3) monta a escala sozinho: na
instância da L004 o `POST /api/escala/sugerir` responde em ~2,8 s e a escala devolvida passa em `verificar()` e nas
três preferências do gerente — o `saida/escala.json` deste repositório foi gerado por ele. Quando o orçamento não
basta, ele falha com **409** e o `detail` diz em que semana parou e os números de cada semana, em vez de devolver
escala inválida.

## Como começar

Faça isto antes de o tempo começar a contar:

1. Nesta página do GitHub, clique em **Use this template** e depois em **Create a new repository**.
2. Dê um nome ao repositório, marque **Private** e crie.
3. Em **Settings → Collaborators**, convide o usuário `rodrigoimenes`.
4. Clone o repositório, abra o terminal na pasta dele e rode `claude`.
5. Mande um primeiro pedido qualquer e confira se a pasta `prompts/claude-code/` apareceu.

## Regras

- Tudo vai para o repositório: código, o `DECISOES.md` e os prompts.
- Faça commits pequenos, cada um com uma ideia só, inclusive do que deu errado.
- Não apague nem reescreva o histórico: nada de squash, de `--amend` em commit já enviado ou de `push --force`.
- Use só os dados de `dados/`. São fictícios.
- A tecnologia é livre, entre as que estão instaladas neste notebook.
- Para encerrar, digite `/terminar` no Claude Code. Ele faz o commit final, envia tudo para o GitHub e confere se chegou.

## IA e prompts

O Claude Code está liberado e é esperado que você use. Tudo o que você pedir a ele é registrado e será lido pela banca:
queremos ver como você usa a IA, não só o resultado.

A cada mensagem, o prompt vai sozinho para `prompts/claude-code/<data>.md`. Não apague nem edite esses arquivos.

## Pastas

| Pasta ou arquivo | O que vai nela |
| --- | --- |
| `BRIEFING.md` | O problema, as regras e o que entregar |
| `CONTRATO.md` | Os dois formatos que o seu sistema precisa respeitar |
| `DECISOES.md` | As suas decisões, com as suas palavras |
| `dados/` | As lojas, os colaboradores, a cobertura mínima e as férias |
| `saida/` | A escala que o seu sistema gerar ou salvar |
| `prompts/` | O histórico dos prompts, preenchido sozinho |
