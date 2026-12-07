---
name: escala-base
status: implemented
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

## Component / Module Breakdown

| Módulo | Responsabilidade | Não faz |
|---|---|---|
| `backend/erros.py` | `ErroAplicacao` com código e status; catálogo `CodigoErro` | não formata resposta HTTP |
| `backend/dominio/modelo.py` | `Periodo` (dias, semanas, domingos), `Colaborador`, `Ferias`, `Cobertura`, `Escala`, `Ponto`, `Disponibilidade` | não lê arquivo |
| `backend/dominio/regras.py` | `verificar()` e as regras isoladas | não conhece HTTP nem JSON |
| `backend/dados.py` | Ler/gravar CSV e `escala.json`; mapear dict ↔ domínio | não valida regra de negócio |
| `backend/validacao.py` | Traduzir o corpo do pedido em `Colaborador` | não grava |
| `backend/servico.py` | Casos de uso e `Caminhos` | não implementa regra |
| `backend/api/servidor.py` | Tabela de rotas, envelope, estáticos | não implementa regra |
| `backend/api/cli.py` | Verificador de linha de comando | não implementa regra |

`Periodo` existe porque a aritmética de "quais semanas e quais domingos este intervalo contém" estava espalhada
dentro das regras. Agora é um valor do domínio, testado à parte.

## Data Flow

```
verificar.cmd <arquivo>
  → cli.main              lê argv, trata ErroAplicacao
  → dados.carregar_escala valida o CONTRATO
  → servico.verificar_escala
       ├─ dados.carregar_colaboradores / ferias / cobertura
       └─ dominio.regras.verificar
  → json.dumps(..., ensure_ascii=True) → stdout
```

```
GET /api/colaboradores
  → handler.rotas[("GET", rota)]
  → servico.listar_colaboradores → dados.carregar_colaboradores
  → 200 { "data": [ ... ] }
```

## File / Module Layout

```
backend/
  erros.py
  dominio/
    modelo.py
    regras.py
  dados.py
  validacao.py
  servico.py
  api/
    servidor.py
    cli.py
  tests/
    apoio.py
    test_modelo.py
    test_regras.py
    test_dados.py
    test_servico.py
verificar.cmd
```

## Testing Strategy (`python -m unittest`)

| Arquivo | Cobre |
|---|---|
| `test_modelo.py` | `data_iso` recusa formatos fora do padrão; `Periodo` (28 dias, 4 semanas, 4 domingos); gerente por cargo; disponibilidade com admissão, desligamento e férias |
| `test_regras.py` | Uma classe por regra, com caso que viola e caso que não viola; escala perfeita devolve `[]`; ordem estável |
| `test_dados.py` | Leitura dos CSV reais, rejeição de data inválida, carga fora de faixa, ida e volta do `escala.json`, tolerâncias do contrato |
| `test_servico.py` | Casos de uso sobre cópia temporária de `dados/`: listar, cadastrar, duplicado, salvar e carregar, verificar |

Os testes nunca escrevem nos dados reais: copiam `dados/` para um diretório temporário.

## Riscos

- **Duas fontes de verdade.** Mitigado por ADR-002, mas exige disciplina: qualquer regra nova entra em
  `regras.py`, nunca na API.
- **`servico.py` inchando.** Toda tela nova tenta colocar lógica nele. Regra que aparece ali é regra no lugar
  errado.
- **CSV sem concorrência.** Duas gravações simultâneas podem perder linha. Aceitável para uma loja e um
  operador; documentado em ADR-004.
- **Escrita de CSV no Windows.** Exige `newline=""` e `lineterminator="\r\n"` (L6).
