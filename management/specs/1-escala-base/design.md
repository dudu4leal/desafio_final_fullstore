---
name: escala-base
status: audited
---

# Design — Escala base

## Design Approach

Quatro camadas com o domínio no centro (ADR-001). O verificador é uma função pura que recebe tudo por
parâmetro e devolve uma lista de pontos (ADR-002). A API e a CLI são traduções finas dessa função, e nenhuma
delas tem regra própria.

Nada de framework e nada de banco: `http.server` para HTTP (ADR-003) e CSV em `dados/` para persistência
(ADR-004).

## Architecture Decisions

As decisões estão em [`management/adr.md`](../../adr.md). As que moldam esta spec:

| ADR | Efeito nesta spec |
|---|---|
| ADR-001 | `dominio` não importa `dados`, `servico` nem `api` |
| ADR-002 | `verificar()` é a única implementação das regras |
| ADR-003 | Roteamento por tabela explícita, sem framework |
| ADR-004 | Cadastro acrescenta linha no CSV, sem reescrever o arquivo |
| ADR-005 | Gerente filtrado em `verificar()` e em `Disponibilidade` |
| ADR-008 | `verificar.cmd` usa `ensure_ascii=True` e erro no stderr |

## Entidades e tipos

Todos em `backend/dominio/modelo.py`. Todos imutáveis (`@dataclass(frozen=True)`), exceto as classes de
consulta (`Disponibilidade`).

| Tipo | Campos | Regras e operações |
|---|---|---|
| `Periodo` | `inicio: date`, `fim: date` | `fim >= inicio`. `dias()` devolve o intervalo fechado; `semanas()` devolve semanas de segunda a domingo que tocam o período, cada uma com 7 datas; `domingos()`; `contem_semana_inteira(semana)` só é verdadeiro quando as 7 datas estão entre `inicio` e `fim` |
| `Colaborador` | `id: str`, `nome: str`, `loja_id: str`, `cargo: str`, `admissao: date`, `desligamento: date \| None`, `dias_trabalho_semana: int` | `dias_trabalho_semana` entre 1 e 6. `eh_gerente` compara `cargo.strip().lower() == "gerente"` |
| `Ferias` | `colaborador_id: str`, `inicio: date`, `fim: date` | `cobre(dia)` é inclusivo nas duas pontas |
| `Cobertura` | `por_dia_semana: Mapping[str, int]` | Sete chaves obrigatórias: `seg`, `ter`, `qua`, `qui`, `sex`, `sab`, `dom`. `minimo(dia)` traduz a data para o dia da semana |
| `Ponto` | `tipo: str`, `data: date \| None`, `colaborador: str \| None`, `mensagem: str` | `como_dict()` devolve `data` em ISO ou `None`. `ordem()` ordena por `(data, tipo, colaborador)`, com `date.min` no lugar de `None` |
| `Escala` | `loja: str`, `periodo: Periodo`, `trabalham: Mapping[date, Sequence[str]]` | `escalados(dia)` devolve tupla vazia para dia ausente |
| `Disponibilidade` | construída com `(quadro, ferias)` | Descarta o gerente na construção. `conhece(id)`, `colaborador(id)`, `disponivel(id, dia)` = `admissao <= dia <= desligamento` e fora de férias |

## Interfaces públicas

| Módulo | Função | Assinatura |
|---|---|---|
| `erros` | `ErroAplicacao` | `(codigo: str, detalhe: str, status: int = 422)` |
| `erros` | `CodigoErro` | constantes string; a lista é fechada e não muda de valor |
| `dominio.regras` | `verificar` | `(escala, quadro, disponibilidade, cobertura, feriados=None) -> list[Ponto]` |
| `dados` | `carregar_colaboradores` | `(caminho: Path) -> list[Colaborador]` |
| `dados` | `carregar_ferias` | `(caminho: Path) -> list[Ferias]` |
| `dados` | `carregar_lojas` | `(caminho: Path) -> dict[str, dict[str, str]]` |
| `dados` | `carregar_cobertura` | `(caminho: Path, loja_id: str) -> Cobertura` |
| `dados` | `acrescentar_colaborador` | `(caminho: Path, colaborador: Colaborador) -> None` |
| `dados` | `carregar_escala` | `(caminho: Path) -> Escala` |
| `dados` | `salvar_escala` | `(caminho: Path, escala: Escala) -> None` |
| `dados` | `escala_para_dict` / `escala_de_dict` | `(escala) -> dict` / `(bruto: Any, origem: str) -> Escala` |
| `validacao` | `colaborador_do_pedido` | `(pedido: object, loja_padrao: str) -> Colaborador` |
| `servico` | `listar_colaboradores` | `(caminhos: Caminhos) -> list[Colaborador]` |
| `servico` | `cadastrar_colaborador` | `(caminhos, pedido) -> Colaborador` |
| `servico` | `carregar_escala_da_loja` | `(caminhos, caminho: Path \| None = None) -> Escala` |
| `servico` | `salvar_escala_da_loja` | `(caminhos, escala) -> Escala` |
| `servico` | `verificar_escala` | `(caminhos, escala) -> list[Ponto]` |
| `servico` | `contexto` | `(caminhos) -> dict` |
| `api.servidor` | `colaborador_para_dict` | `(colaborador: Colaborador) -> dict` |
| `api.servidor` | `criar_servidor` | `(caminhos, porta=8000, host="127.0.0.1") -> ThreadingHTTPServer` |

## Component / Module Breakdown

| Módulo | Responsabilidade | Não faz |
|---|---|---|
| `backend/erros.py` | `ErroAplicacao` com código e status; catálogo `CodigoErro` | não formata resposta HTTP |
| `backend/dominio/modelo.py` | Entidades, `Periodo` e `Disponibilidade` | não lê arquivo |
| `backend/dominio/regras.py` | `verificar()` e as regras isoladas | não conhece HTTP nem JSON |
| `backend/dados.py` | Ler/gravar CSV e `escala.json`; mapear dict ↔ domínio | não valida regra de negócio |
| `backend/validacao.py` | Traduzir o corpo do pedido em `Colaborador` | não grava |
| `backend/servico.py` | Casos de uso e `Caminhos` | não implementa regra |
| `backend/api/servidor.py` | Tabela de rotas, envelope, estáticos | não implementa regra |
| `backend/api/cli.py` | Verificador de linha de comando | não implementa regra |

`Periodo` existe porque a aritmética de "quais semanas e quais domingos este intervalo contém" estava espalhada
dentro das regras. Agora é um valor do domínio, testado à parte.

**Nota sobre `dados.py` (SRP × KISS).** O módulo cobre dois formatos, CSV e JSON, o que pela letra da regra de
responsabilidade única seriam dois motivos para mudar. Ficaram juntos porque o motivo real de mudança é um só:
"o formato dos arquivos persistidos". **Regra de decisão:** quando um terceiro formato entrar (por exemplo
SQLite), o módulo se divide em `dados_csv.py` e `escala_json.py`. Até lá, dividir é abstração sem uso.

## Tratamento de erro

Toda falha esperada é `ErroAplicacao`. A borda traduz: a API para `{ "error": { "code", "detail" } }` com o
status do erro; a CLI para `stderr` e saída ≠ 0.

| Operação | Código | Status | Quando |
|---|---|---|---|
| Qualquer leitura de CSV | `ARQUIVO_AUSENTE` | 404 | arquivo de `dados/` não existe |
| Qualquer leitura de CSV | `CABECALHO_INVALIDO` | 422 | falta coluna obrigatória |
| Colaborador | `DATA_INVALIDA` | 422 | campo de data fora de `AAAA-MM-DD` ou data inexistente |
| Colaborador | `CARGA_INVALIDA` | 422 | `dias_trabalho_semana` não numérico ou fora de 1–6 |
| Colaborador | `COLABORADOR_INVALIDO` | 422 | linha sem `colaborador_id` |
| Colaborador | `CAMPO_OBRIGATORIO` | 422 | campo obrigatório vazio no `POST` |
| Colaborador | `ID_REPETIDO` | 422 | `POST` com ID já presente |
| Férias | `FERIAS_INVALIDA` | 422 | `fim` anterior a `inicio` |
| Cobertura | `COBERTURA_INVALIDA` | 422 | célula de dia não numérica |
| Cobertura | `LOJA_SEM_COBERTURA` | 404 | loja sem linha no CSV |
| Escala | `ESCALA_NAO_ENCONTRADA` | 404 | `saida/escala.json` ausente |
| Escala | `ESCALA_INVALIDA` | 400 | JSON inválido, campo ausente ou `fim < inicio` |
| Escala | `LOJA_DESCONHECIDA` | 404 | loja da escala não está em `lojas.csv` |
| Contexto | `LOJA_AMBIGUA` | 422 | `lojas.csv` com mais de uma loja e o chamador não informou qual |
| HTTP | `JSON_INVALIDO` | 400 | corpo do `POST` não é JSON |
| HTTP | `ROTA_DESCONHECIDA` | 404 | rota inexistente ou estático fora de `frontend/` |
| HTTP | `ERRO_INTERNO` | 500 | exceção não prevista; traceback só no stderr |

## Data Flow

```
verificar.cmd <arquivo>
  → cli.main                     lê argv, trata ErroAplicacao
  → servico.carregar_escala_da_loja
       └─ dados.carregar_escala  valida o CONTRATO
  → servico.verificar_escala
       ├─ dados.carregar_colaboradores / ferias / cobertura / lojas
       └─ dominio.regras.verificar
  → json.dumps(..., ensure_ascii=True) → stdout
```

```
GET /api/colaboradores
  → handler.rotas[("GET", rota)]
  → servico.listar_colaboradores → dados.carregar_colaboradores → filtra gerente, ordena por id
  → 200 { "data": [ ... ] }
```

```
POST /api/colaboradores
  → handler._ler_json                     400 JSON_INVALIDO se o corpo não for JSON
  → servico.cadastrar_colaborador
       ├─ dados.carregar_colaboradores    checa ID repetido
       ├─ validacao.colaborador_do_pedido 422 nos campos inválidos
       └─ dados.acrescentar_colaborador   acrescenta linha
  → 201 { "data": <colaborador> }
```

```
GET /api/escala
  → servico.carregar_escala_da_loja → dados.carregar_escala
  → 200 { "data": <escala> } | 404 ESCALA_NAO_ENCONTRADA
```

```
POST /api/escala
  → dados.escala_de_dict     valida o contrato (400 ESCALA_INVALIDA)
  → servico.salvar_escala_da_loja → dados.salvar_escala
  → 200 { "data": <escala> }
```

```
POST /api/escala/verificar
  → dados.escala_de_dict → servico.verificar_escala
  → 200 { "data": [ ...pontos ] }
```

```
GET /api/contexto
  → servico.contexto → dados.carregar_lojas + dados.carregar_cobertura
  → 200 { "data": { loja, periodo, cobertura } }
```

```
GET /<estático>
  → resolve (frontend / rota).resolve()
  → 404 se a pasta frontend/ não estiver entre os pais do caminho, ou se não for arquivo
  → 200 com o tipo por extensão; padrão application/octet-stream
```

## File / Module Layout

```
backend/
  __init__.py
  erros.py
  dominio/
    __init__.py
    modelo.py
    regras.py
  dados.py
  validacao.py
  servico.py
  api/
    __init__.py
    servidor.py
    cli.py
  tests/
    __init__.py
    apoio.py
    test_modelo.py
    test_regras.py
    test_dados.py
    test_servico.py
    test_servidor.py
frontend/              # pasta servida pelo FR-009; conteúdo vem na spec 3
saida/
  .gitkeep
  escala.json          # gerado pelo FR-004, não versionado como conteúdo fixo
verificar.cmd
```

Os `__init__.py` não são decorativos: sem eles, `python -m backend.api.cli` não encontra o pacote.

## Testing Strategy (`python -m unittest`)

| Arquivo | Cobre |
|---|---|
| `test_modelo.py` | `data_iso` recusa formatos fora do padrão; `Periodo` (28 dias, 4 semanas, 4 domingos, semana parcial); gerente por cargo; disponibilidade com admissão, desligamento e férias |
| `test_regras.py` | Uma classe por regra, com caso que viola e caso que não viola; escala perfeita devolve `[]`; ordem estável |
| `test_dados.py` | Leitura dos CSV reais, rejeição de data inválida, carga fora de faixa, ida e volta do `escala.json`, tolerâncias do contrato |
| `test_servico.py` | Casos de uso sobre cópia temporária de `dados/`: listar, cadastrar, duplicado, salvar e carregar, verificar, contexto |
| `test_servidor.py` | Servidor HTTP de ponta a ponta em porta efêmera: cada rota, os status 200/201/400/404/422/501, o estático e o caminho com `..` (FR-009, E9, E10, E11) |

Os testes nunca escrevem nos dados reais: copiam `dados/` para um diretório temporário.
Os testes de servidor sobem um `ThreadingHTTPServer` em porta efêmera, um por teste, com `poll_interval` curto
para a suíte continuar abaixo de 5 s (NFR-005).

## Riscos

- **Duas fontes de verdade.** Mitigado por ADR-002, mas exige disciplina: qualquer regra nova entra em
  `regras.py`, nunca na API.
- **`servico.py` inchando.** Toda tela nova tenta colocar lógica nele. Regra que aparece ali é regra no lugar
  errado.
- **CSV sem concorrência.** Duas gravações simultâneas podem perder linha. Aceitável para uma loja e um
  operador; documentado em ADR-004.
- **Escrita de CSV no Windows.** Exige `newline=""` e `lineterminator="\r\n"` (L6).
- **`frontend/` ausente nesta spec.** O FR-009 fica verificável apenas por 404 até a spec 3 criar os arquivos.
  É esperado, não é defeito.
