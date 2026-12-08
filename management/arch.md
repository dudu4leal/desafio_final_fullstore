# Arquitetura

## Estilo

Monólito modular em camadas, com o domínio no centro. Framework, HTTP e arquivos são detalhes.

```
api        →  entrada (HTTP e CLI), validação de contrato, envelope de resposta
servico    →  casos de uso; orquestra dados e domínio
dominio    →  entidades, disponibilidade e as regras (puro)
dados      →  leitura e escrita dos arquivos
```

**Regra de dependência:**

```
api → servico → dominio
                 ↑
               dados
```

- `dominio` não conhece arquivo, HTTP, JSON nem `print`.
- `servico` conhece os dois, mas não tem regra de negócio própria.
- `dados` implementa persistência e não conhece regra.
- `api` traduz HTTP/CLI para chamadas de `servico` e traduz erro para o contrato de resposta.

## Componentes

| Módulo | Responsabilidade única | Pode importar |
|---|---|---|
| `backend/erros.py` | `ErroAplicacao` e o catálogo `CodigoErro` | nada do projeto |
| `backend/dominio/modelo.py` | `Periodo`, `Colaborador`, `Ferias`, `Feriados`, `Cobertura`, `Escala`, `Ponto`, `Disponibilidade` | biblioteca padrão |
| `backend/dominio/regras.py` | `verificar()` e cada regra isolada | `modelo` |
| `backend/dominio/preferencias.py` | `Preferencia`, `indice_do_dia`, `preferencias_atendidas` | `modelo` |
| `backend/dominio/gerador.py` | Busca determinística que monta a escala, ou `Falha` com o motivo | `modelo`, `preferencias` |
| `backend/dados.py` | Ler e gravar CSV de `dados/` e o `escala.json` | `dominio`, `erros` |
| `backend/validacao.py` | Traduzir o corpo JSON em `Colaborador` | `dominio`, `erros` |
| `backend/servico.py` | Casos de uso e `Caminhos` | `dominio`, `dados`, `validacao`, `erros` |
| `backend/api/servidor.py` | Servidor HTTP, tabela de rotas, estáticos | `servico`, `dados`, `erros` |
| `backend/api/cli.py` | Verificador de linha de comando | `servico`, `erros` |
| `frontend/` | Telas e painel; nenhuma regra | `api` (por HTTP) |

## Fluxo de uma verificação

```
verificar.cmd <arquivo>
  → api/cli.py            lê o arquivo
  → dados.carregar_escala  valida o formato do CONTRATO
  → servico.verificar_escala
       ├─ dados.carregar_colaboradores / ferias / cobertura / feriados
       └─ dominio.regras.verificar  (puro)
  → json.dumps(..., ensure_ascii=True) → stdout; erro → stderr, saída ≠ 0
```

A tela usa exatamente o mesmo caminho, trocando a CLI por `POST /api/escala/verificar`. **Não existe segunda
implementação das regras** (ADR-002).

## Fluxo de uma requisição HTTP

```
POST /api/escala/verificar
  → handler: ler corpo, escolher a rota na tabela
  → dados.escala_de_dict        valida o contrato
  → servico.verificar_escala
  → 200 { "data": [ ...pontos ] }
     ou 4xx/5xx { "error": { "code", "detail" } }
```

Toda rota é uma chamada ao serviço. O servidor não tem regra de negócio.

## Contratos

**Sucesso:** `{ "data": ... }`.
**Erro:** `{ "error": { "code": "<CÓDIGO>", "detail": "<mensagem>" } }`, com código do catálogo
`CodigoErro`. O texto pode melhorar; o código não muda.

**Rotas:**

| Método | Rota | O que faz |
|---|---|---|
| GET | `/api/contexto` | loja, período e cobertura mínima para a tela |
| GET | `/api/colaboradores` | quadro sem o gerente |
| POST | `/api/colaboradores` | cadastra e grava no CSV |
| GET | `/api/escala` | escala salva |
| POST | `/api/escala` | grava a escala no contrato |
| POST | `/api/escala/verificar` | pontos de atenção de uma escala |
| POST | `/api/escala/sugerir` | proposta do gerador; não grava |
| PUT | `/api/colaboradores/<id>` | altera o colaborador ou preenche o desligamento |
| GET | `/painel` | página de leitura dos funcionários (`frontend/painel.html`) |

## Dados

Arquivos em `dados/`, sem banco (ADR-004): `lojas.csv`, `colaboradores.csv`, `cobertura_minima.csv`,
`ferias.csv`, `feriados.csv`. Saída em `saida/escala.json`. O formato e as colunas estão em
[`dados/LEIAME.md`](../dados/LEIAME.md).

## Determinismo

O verificador e, mais tarde, o gerador não usam relógio, `random` nem ordem de `set`. A mesma entrada produz a
mesma saída. Isso é o que permite o teste de ordem estável e o que torna o gerador reprodutível.

## Segurança

Servidor só em `127.0.0.1`, sem autenticação por decisão de escopo. Nenhum segredo no repositório. Caminhos de
estático são resolvidos e conferidos contra a pasta `frontend/` para não servir arquivo de fora dela.

## Testes

`python -m unittest`, sem dependência. Um teste por regra, sempre com um caso que viola e um que não viola.
Os testes não escrevem nos dados reais: copiam `dados/` para um diretório temporário.
