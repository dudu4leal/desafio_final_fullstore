# Decisões de arquitetura

## ADR-001: Camadas com o domínio no centro

**Status:** Aceito

**Contexto.** O sistema tem regras de negócio reais (carga semanal, descanso, cobertura, férias) e três formas
de entrada: tela, HTTP e linha de comando. Sem separação, a mesma regra apareceria em três lugares.

**Decisão.** Monólito modular em quatro camadas: `api → servico → dominio`, com `dados` implementando
persistência e sendo consumido por `servico`. O domínio não conhece arquivo, HTTP nem JSON.

**Consequências.** As regras são testáveis sem subir servidor nem tocar disco. O custo é mais arquivos; o
ganho é que a regra muda em um lugar só. `servico` não pode crescer com regra de negócio: se crescer, a regra
está no lugar errado.

---

## ADR-002: Um verificador é a única fonte da verdade

**Status:** Aceito

**Contexto.** A tela e o `verificar.cmd` precisam responder "esta escala tem problema?". Duas implementações
divergem com o tempo, e o contrato do desafio exige que o comando e a tela concordem.

**Decisão.** Uma função pura `verificar(escala, quadro, disponibilidade, cobertura, feriados) -> list[Ponto]`.
A CLI, a rota HTTP e o gerador usam a mesma função. Nenhuma regra é reimplementada em outro lugar.

**Consequências.** Qualquer divergência aparece como falha explícita, nunca como escala aceita por engano. O
gerador futuro não decide sozinho que está correto: ele é aprovado por `verificar()`.

---

## ADR-003: Python com biblioteca padrão

**Status:** Aceito

**Contexto.** O desafio é cronometrado e a banca roda o código numa máquina sem preparo. Cada dependência é um
modo de falha novo.

**Decisão.** Só biblioteca padrão: `http.server` para o servidor, `csv` e `json` para os dados, `unittest` para
os testes, `dataclasses` para os tipos.

**Consequências.** `python -m backend.api.servidor` roda em qualquer máquina com Python 3.10+. Sem framework,
o roteamento é uma tabela de rotas explícita no handler, e validação de contrato é código nosso.

---

## ADR-004: Arquivos CSV em `dados/`, sem banco

**Status:** Aceito

**Contexto.** A fonte é a planilha do gerente, exportada como CSV. O volume é de dezenas de linhas. Um banco
acrescentaria instalação, migração e estado fora do repositório.

**Decisão.** Os CSV de `dados/` são a fonte. Cadastro acrescenta uma linha sem reescrever as existentes. A
escala vive em `saida/escala.json`, no formato do `CONTRATO.md`.

**Consequências.** O estado é auditável no `git diff`. Sem concorrência nem transação: aceitável para uma
loja e uma pessoa usando. Cadastro concorrente exigiria outra decisão.

---

## ADR-005: O gerente sai do quadro pelo cargo

**Status:** Aceito

**Contexto.** O gerente (C0030) está em `colaboradores.csv` como qualquer pessoa, mas o briefing diz que ele
não entra na escala nem na cobertura mínima. Filtrar no chamador é frágil: um chamador novo esquece.

**Decisão.** A regra mora no domínio. `Colaborador.eh_gerente` compara o cargo sem diferenciar maiúsculas nem
espaços, e `Disponibilidade` e `verificar()` filtram o gerente por conta própria.

**Consequências.** Escalar o gerente produz `colaborador_desconhecido`, que é o tipo previsto para ID fora do
quadro. O cargo não é usado para mais nada, então "Vendedora" com maiúscula continua no quadro.

---

## ADR-006: Feriado é separado de disponibilidade

**Status:** Aceito — implementação na [spec 2](specs/2-feriado/requirements.md)

**Contexto.** A tentação é tratar feriado como "todo mundo indisponível". Isso isentaria automaticamente todos
os colaboradores da regra de carga semanal em qualquer semana com feriado, porque a regra não se aplica quando
a pessoa não está disponível nos sete dias.

**Decisão.** `Feriados` é um tipo próprio, recebido separadamente por `verificar()`. Feriado não interfere na
disponibilidade individual; ele zera a cobertura mínima do dia, quebra sequência de trabalho e gera o ponto
`feriado` para quem estiver escalado.

**Consequências.** A regra de carga semanal continua valendo em semana com feriado, desde que sobrem dias
abertos suficientes para cumprir a carga. Quando não sobrarem, a regra é isentada explicitamente, e não por
acidente.

---

## ADR-007: Gerador determinístico, sem LLM em runtime

**Status:** Aceito — implementação na [spec 3](specs/3-gerador-e-painel/requirements.md)

**Contexto.** O desenho no papel fala de "uma IA que monta a escala". Duas leituras possíveis: chamar um modelo
de linguagem a cada geração, ou resolver o problema como satisfação de restrições.

**Decisão.** Um gerador determinístico em Python, sem rede e sem chave de API. A "IA" do projeto é o próprio
desenvolvimento assistido, registrado no histórico do git e nos prompts.

**Consequências.** Mesma entrada, mesma escala; a banca consegue reproduzir. Sem segredo no repositório. O
preço é não ser completo: pode não encontrar solução onde existe, e nesse caso **falha com o motivo** em vez de
devolver escala inválida.

---

## ADR-008: CLI com `ensure_ascii=True` e erro no stderr

**Status:** Aceito

**Contexto.** O `verificar.cmd` roda no console do Windows, cuja página de código corrompe acentos na saída. O
contrato exige que o comando imprima **só JSON**.

**Decisão.** `json.dumps(..., ensure_ascii=True)` na saída padrão, para os acentos virarem escape ASCII válido.
Erro vai para o stderr com código de saída diferente de zero, sem stack trace.

**Consequências.** O JSON é válido em qualquer console e a mensagem acentuada continua correta depois do
`json.loads`. O log legível fica no stderr, fora do contrato.
