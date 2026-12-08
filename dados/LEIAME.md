# Dados

Dados fictícios da Aurora Shopping Centro (L004), uma loja de shopping da Rede Aurora. Nenhuma pessoa é real.
Os arquivos saíram da planilha do gerente, do jeito que ele mantém.

Os CSV usam vírgula como separador e UTF-8. No Excel, abra por Dados > De Texto/CSV.

| Arquivo | O que é |
| --- | --- |
| `lojas.csv` | A loja: nome, cidade, tipo, gerente e se abre aos domingos |
| `colaboradores.csv` | Quem trabalha na loja: cargo, admissão, desligamento e anotações do gerente |
| `cobertura_minima.csv` | Quantas pessoas a loja precisa ter, no mínimo, em cada dia da semana |
| `ferias.csv` | Ausências programadas: férias ou atestado, do primeiro ao último dia, inclusive. Para o sistema as duas coisas são a mesma: a pessoa não está disponível |
| `feriados.csv` | Dias em que a loja não abre. Vale para a loja toda |
| `preferencias.csv` | Dias da semana em que cada pessoa pediu para folgar. São restrições do gerador, não regras |

## Colunas

**`colaboradores.csv`**

| Coluna | O que é |
| --- | --- |
| `colaborador_id` | O código da pessoa, usado na escala |
| `cargo` | O cargo da pessoa |
| `data_admissao` | Quando a pessoa entrou na loja |
| `data_desligamento` | O último dia de trabalho de quem está saindo. Vazio para quem continua |
| `anotacao_do_gerente` | O que o gerente anotou sobre a pessoa, do jeito que ele escreveu. Pode estar vazio |

**`cobertura_minima.csv`**

Uma coluna por dia da semana, de `seg` a `dom`, com o número mínimo de pessoas trabalhando.

**`feriados.csv`**

| Coluna | O que é |
| --- | --- |
| `data` | O dia do feriado, em `AAAA-MM-DD` |
| `nome` | O nome do feriado, usado na mensagem do ponto de atenção. Obrigatório |

Ninguém é escalado num dia de feriado, e o dia não entra na conta de cobertura mínima. O arquivo vale para a
loja toda; se ele faltar, a verificação falha com `ARQUIVO_AUSENTE`, porque um calendário ausente produziria
escala errada em silêncio.

**`preferencias.csv`**

| Coluna | O que é |
| --- | --- |
| `colaborador_id` | O código da pessoa |
| `dia_semana` | `seg`, `ter`, `qua`, `qui`, `sex`, `sab` ou `dom` |

São pedidos do gerente: o gerador é obrigado a atendê-los, mas o verificador **não** os aponta como ponto de
atenção. Uma preferência que colida com a cobertura mínima faz o gerador falhar com o motivo, em vez de
produzir escala inválida.
