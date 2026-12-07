# Contexto de Trabalho para IA — Desafio FullStore

> **Como usar este arquivo:** cole o conteúdo no início da conversa (ou referencie `@Desafio_FullStore/CONTEXTO-IA.md`).
> Ele descreve **como eu penso**, o **fluxo SDD** que sigo, a **arquitetura de referência** que considero boa
> e **um passo a passo para dockerizar uma aplicação nova do zero**. Trate como contrato de colaboração.

---

## 1. Como eu gosto de trabalhar

### 1.1 Princípios

| Princípio | Na prática |
|---|---|
| **Clareza acima de elegância** | Prefiro solução explícita e fácil de auditar a uma "esperta" e implícita. |
| **Plan-first** | Antes de codar: arquivos que serão tocados, decisões, riscos e como validar. |
| **Mudanças cirúrgicas** | Tocar só o necessário. Nada de refatorar código adjacente "de brinde". |
| **KISS + DRY** | Sem abstração para uso único. Se 200 linhas viram 50, reescreva. |
| **Responsabilidade única** | Um módulo/arquivo/função = um motivo para mudar. Se precisa de "e" para descrever, divida. |
| **Baixo acoplamento** | Dependência explícita e estreita. Interface no domínio, implementação na infraestrutura. |
| **Verificável** | Todo passo termina com um comando que prova que funcionou (build, teste, curl, log). |
| **Rastreável** | Requisito → decisão → tarefa → código → teste. Sem elo perdido. |
| **Sem escopo inventado** | Não implementar o que não foi pedido. Dúvida vira pergunta, não suposição silenciosa. |

### 1.2 Contrato de colaboração com a IA

**Eu espero:**
1. Ler o contexto e o código antes de propor.
2. Explicitar premissas e apresentar opções quando houver mais de uma interpretação.
3. Entregar um plano curto com arquivos, decisões e critérios de aceite **antes** de editar.
4. Implementar em incrementos pequenos e verificáveis.
5. Rodar a verificação e reportar o resultado real (não "deve funcionar").
6. Dizer o que **não** fez e por quê.

**Eu não quero:**
- Refatoração em massa sem pedido.
- Dependência nova sem justificativa.
- Segredo/credencial no código ou em arquivo versionado.
- `try/catch` genérico escondendo erro.
- Solução "pronta" sem teste ou sem forma de eu validar.

### 1.3 O que define sucesso no desafio

Uma aplicação que **roda com um comando**, tem README claro, testes mínimos, decisões justificadas e nenhum
segredo no repositório. Complexidade só entra se o problema exigir.

---

## 2. Meu fluxo SDD (Spec-Driven Development)

### 2.1 Pipeline

```mermaid
flowchart LR
    A[proposed] --> B[planned]
    B --> C[created]
    C --> D[verified]
    D --> E[in-progress]
    E --> F[implemented]
    F --> G[audited]
```

| Etapa | Comando | Resultado | Status |
|---|---|---|---|
| 1 | `/spec-plan` | Entrada no roadmap com escopo e dependências | `planned` |
| 2 | `/spec-new <n>` | `requirements.md`, `design.md`, `task.md` | `created` |
| 3 | `/spec-verify <n>` | Documentos revisados e autocorrigidos | `verified` |
| 4 | `/spec-implement <n>` | Código em branch de feature | `in-progress` → `implemented` |
| 5 | `/spec-audit <n>` | Implementação auditada e corrigida | `audited` |

- `/spec-pipe <n>` encadeia `new → verify → implement → audit`.
- `/spec-verify` e `/spec-audit` são **idempotentes**: repetir até zerar os problemas.
- `audited` significa **pronto e entregue**. Mudança posterior vira **nova spec**.
- O `roadmap.md` é a **fonte canônica** de status.

> Em desafio com tempo curto, o SDD pode ser uma **mini-spec de 1 página**: objetivo, requisitos,
> decisões e critérios de aceite. O importante é não pular a etapa de pensar antes de codar.

### 2.2 Artefatos

```
specs/
└── <N>-<slug>/
    ├── requirements.md   # o contrato (o quê e por quê)
    ├── design.md         # o como (arquitetura e plano)
    └── task.md           # execução verificável
roadmap.md                # índice mestre + status + dependências
arch.md                   # estilo arquitetural e decisões estruturais
adr.md                    # decisões de arquitetura (ADR-01, ADR-02, ...)
```

**`requirements.md`** — frontmatter + seções fixas:

```markdown
---
name: <slug>
status: created
references: [ADR-01]
---

## Value Delivery
## Functional Requirements     # FR-001: What / Why / Acceptance Criteria
## Non-Functional Requirements # NFR-001: performance, segurança, observabilidade
## Constraints                 # C1, C2...
## Edge Cases & Error States   # E1, E2...
## Dependencies
## Out of Scope
```

**`design.md`** — decisões e plano:

```markdown
## Design Approach
## Architecture Decisions   # Contexto / Decisão / Consequência
## Component / Module Breakdown
## Data Flow
## File / Module Layout
## Testing Strategy
```

**`task.md`** — execução com rastreabilidade:

```markdown
### Task 1
**Objective:** ...
**Requirements Covered:** FR-001, FR-003
**Design References:** ADR-01
**Actions:**
1. ...
**Validation:**
- [ ] comando/teste que prova
**Status:** [ ] pending
```

### 2.3 Regras

1. **Nada de código sem spec** quando a mudança é relevante (feature, contrato de API, regra de negócio).
2. **Rastreabilidade**: todo requisito aparece em pelo menos uma task; toda decisão relevante vira ADR.
3. **Aceite testável**: critério de aceite é verificável por comando, teste ou resposta HTTP.
4. **Fora de escopo é explícito**.
5. **Auditoria fecha o ciclo**: código, segurança, testes, documentação e status.

---

## 3. Arquitetura de referência

### 3.1 Estilo

**Monólito modular** com **DDD quando o domínio justifica** e **arquitetura em camadas** sempre.
O domínio é o centro; framework, banco e HTTP são detalhes.

```
Presentation/API   → entrada (HTTP/CLI/UI), validação, autenticação, contrato de resposta
Application        → casos de uso, transações, cache, eventos
Domain             → entidades, value objects, invariantes, interfaces
Infrastructure     → banco, repositórios, integrações, criptografia, filas
```

**Regra de dependência:**

```
API → Application → Domain ← Infrastructure
```

- `Application` **não** conhece `Infrastructure`.
- `Infrastructure` implementa interfaces declaradas no `Domain`.
- `Domain` não conhece banco, HTTP, JSON nem framework.

> **Não superdimensione.** Para um desafio pequeno, 3–4 projetos/pastas + testes já bastam.
> Microserviços, CQRS, event sourcing e mensageria só entram se o problema pedir.

### 3.2 Responsabilidades

| Camada | Faz | Não faz |
|---|---|---|
| **Domain** | Entidades ricas, invariantes, máquinas de estado, value objects, interfaces | Acessar banco/HTTP, serializar, depender de framework |
| **Application** | Orquestra caso de uso, define transação, cache, eventos, mapeia DTOs | Regra que pertence à entidade; SQL |
| **Infrastructure** | ORM, repositórios, autenticação, criptografia, integrações, seed | Regra de negócio |
| **API** | Contrato HTTP, validação de entrada, autorização, envelope de resposta, erros | Regra de negócio |

### 3.3 Padrões que eu aplico

**Entidades ricas, não anêmicas**
- Regra e invariante moram na entidade (`Order.confirm()`, `Account.withdraw()`), não no controller.
- Máquina de estados explícita para ciclos de vida; transições inválidas lançam erro de domínio.

**Value objects**
- Tipos pequenos e imutáveis para conceitos com regra (`Email`, `Money`, `DateRange`).

**Repositório com interface no domínio**
- Interface no `Domain`, implementação com ORM na `Infrastructure`.
- Consultas complexas e locks ficam na implementação.

**Serviço de aplicação = caso de uso**
- Orquestra: carrega agregado, valida fluxo, abre transação, persiste, invalida cache, publica evento pós-commit.

**DTOs como contrato**
- Requests/responses próprios; entidade de domínio **nunca** é serializada direto.
- Mapper explícito (estático ou classe dedicada).

**Validação na borda**
- Validação de formato na entrada (biblioteca de validação da stack).
- Erros de validação → **422** com lista de violações.

**Contrato de resposta único**

```json
{
  "data": { },
  "meta": {
    "timestamp": "2026-01-01T12:00:00Z",
    "correlationId": "uuid",
    "pagination": null
  }
}
```

**Erros com código estável**

```json
{
  "error": {
    "code": "RESOURCE_CONFLICT",
    "detail": "Mensagem legível",
    "violations": []
  }
}
```

**Observabilidade**
- `correlationId` por requisição (header + contexto).
- Log estruturado; nunca logar segredo ou dado sensível.

**Concorrência**
- Atualizações concorrentes: **optimistic locking** com `version` + `If-Match` (412/428).
- Operações críticas de criação: **lock pessimista** ou restrição única no banco.
- Escolha explícita, documentada em ADR.

**Cache**
- Só onde há ganho medido; TTL curto + invalidação em escrita.
- Nunca cachear dado sensível sem política clara.

**Autenticação**
- Access token curto (JWT) + refresh token rotativo.
- Refresh em **cookie HttpOnly** quando houver navegador; nunca em localStorage.
- Autorização por papel/recurso no backend, não só na UI.

**Dados sensíveis**
- Cifrar em repouso quando aplicável; chave fora do código (ambiente/secret manager).
- Não registrar conteúdo sensível em log.

**Seed idempotente**
- Dados iniciais só quando o registro âncora não existe; nunca sobrescrever produção.

### 3.4 Fluxo de uma requisição (exemplo genérico)

`POST /api/orders`:

1. Middleware de correlação → middleware de erro → autenticação/autorização.
2. Controller valida o contrato de entrada e extrai o usuário.
3. Validador de entrada (formato) → 422 se inválido.
4. `OrderService.CreateAsync` (caso de uso):
   - carrega dependências pelo repositório;
   - valida invariantes de fluxo;
   - abre transação, cria a entidade, persiste;
   - invalida cache e publica evento pós-commit.
5. Repositório executa a persistência.
6. Resposta `{ data, meta }` com **201**.

### 3.5 Frontend em camadas

```
src/
├── config/      # env, constantes, validações de UI
├── services/    # cliente HTTP + um serviço por domínio
├── hooks/       # estado de autenticação e dados
├── components/  # componentes reutilizáveis e guards de rota
├── pages/       # telas
└── routes       # mapa de rotas
```

**Camada de API**
- Um único cliente HTTP (`axios`/`fetch`) com base URL vinda de ambiente (`VITE_API_URL` etc.).
- Interceptor injeta token e trata 401 com **refresh silencioso** (fila para não duplicar refresh).
- Serviços por domínio concentram endpoints e normalização de erro.
- Erro exibido a partir do contrato do backend (`code`/`detail`), com fallback por status.

**Autenticação**
- Token de acesso em memória; refresh em cookie HttpOnly quando possível.
- Guard de rota valida autenticação e papel; preserva destino para retorno pós-login.

**Build**
- Variáveis `VITE_*` são **embutidas no build**; mudar em runtime exige rebuild.
- Em produção, servir estático + proxy de `/api` (evita CORS).

### 3.6 Convenções

| Tema | Convenção |
|---|---|
| JSON | camelCase na borda; atenção a desserialização case-insensitive |
| Erros | código estável + mensagem legível; sem stack trace para o cliente |
| Datas | persistir UTC; converter na exibição |
| IDs | `Guid`/UUID ou sequência, decidido e documentado |
| Configuração | ambiente/`.env`; nunca segredo hardcoded |
| Logs | estruturados, com correlação; sem dado sensível |
| Commits | conventional commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`) |
| Testes | unidade para domínio/casos de uso; integração para borda e persistência |

---

## 4. Docker — do zero ao `docker compose up`

> **Objetivo:** quando a aplicação nova estiver criada, estes passos colocam tudo para rodar em containers
> com **um comando**. A IA deve gerar os arquivos abaixo e validar cada etapa.

### 4.1 Modelo mental

| Conceito | O que é |
|---|---|
| **Imagem** | Pacote imutável com app + runtime (buildada pelo `Dockerfile`) |
| **Container** | Processo rodando a partir da imagem |
| **Volume** | Dados persistentes (banco), sobrevivem ao container |
| **Rede** | Containers do Compose se falam pelo **nome do serviço** (`api`, `db`) |
| **Compose** | Orquestra vários containers (app + banco + frontend) com um YAML |

### 4.2 Estratégia

1. **Dockerizar cedo**, antes da aplicação crescer.
2. **Um serviço por container**: `web` (frontend), `api` (backend), `db` (banco).
3. **Build multi-stage**: uma etapa compila, a final só carrega o artefato (imagem menor).
4. **Configuração por ambiente**: nada de segredo na imagem.
5. **Persistência em volume**: banco nunca dentro do container efêmero.

### 4.3 Passo a passo

**1) Mapeie os serviços**
- A stack tem frontend? → serviço `web`.
- Tem backend? → serviço `api`.
- Usa banco? → serviço `db`.
- Se for só um destes, omita os outros.

**2) Crie `.dockerignore`**
```
node_modules
dist
build
.git
.env
.env.*
*.log
```

**3) Dockerfile do backend** (escolha o template em 4.4).

**4) Dockerfile do frontend** (build + nginx) e `nginx.conf` com proxy de `/api`.

**5) `docker-compose.yml`** ligando os serviços, com healthcheck do banco e volume.

**6) `.env.example`** com as variáveis (e `.env` local, **fora do git**).

**7) Suba e verifique** (comandos em 4.6).

### 4.4 Templates

#### A) Backend Node/TypeScript

```dockerfile
FROM node:24-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN npm ci

FROM node:24-alpine AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:24-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
COPY package*.json ./
RUN npm ci --omit=dev
COPY --from=build /app/dist ./dist
USER node
EXPOSE 3000
CMD ["node", "dist/main.js"]
```

> Ajuste `dist/main.js` para o entry point real (`dist/index.js`, `dist/server.js`, etc.).

#### B) Backend .NET

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:9.0 AS build
WORKDIR /src
COPY *.csproj ./
RUN dotnet restore
COPY . .
RUN dotnet publish -c Release -o /app

FROM mcr.microsoft.com/dotnet/aspnet:9.0
WORKDIR /app
COPY --from=build /app .
ENV ASPNETCORE_HTTP_PORTS=8080
EXPOSE 8080
ENTRYPOINT ["dotnet", "App.dll"]
```

> Com vários projetos, copie os `.csproj` de cada um antes do restore e ajuste o caminho do publish.

#### C) Frontend Vite/React

```dockerfile
FROM node:24-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .

# Vazio = chamadas relativas ("/api/..."), encaminhadas pelo nginx para o serviço api.
ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL

RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

`nginx.conf`:

```nginx
server {
    listen 80;
    server_name _;

    root /usr/share/nginx/html;
    index index.html;

    # Proxy da API (mesma origem -> sem CORS no navegador).
    location /api/ {
        proxy_pass http://api:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # SPA: rotas desconhecidas caem no index.html.
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

> Para backend Node na porta 3000, troque `http://api:8080` por `http://api:3000`.

#### D) `docker-compose.yml`

```yaml
name: meu-app

services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: ${DB_NAME:-app}
      POSTGRES_USER: ${DB_USER:-app}
      POSTGRES_PASSWORD: ${DB_PASSWORD:?defina DB_PASSWORD no .env}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER:-app} -d ${DB_NAME:-app}"]
      interval: 5s
      timeout: 5s
      retries: 10

  api:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      # Exemplo Node/Express. Para .NET, use ConnectionStrings__DefaultConnection.
      DATABASE_URL: "postgres://${DB_USER:-app}:${DB_PASSWORD}@db:5432/${DB_NAME:-app}"
      JWT_SECRET: "${JWT_SECRET:?defina JWT_SECRET no .env}"
      PORT: "3000"
      NODE_ENV: production
    ports:
      - "3000:3000"
    depends_on:
      db:
        condition: service_healthy

  web:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        VITE_API_URL: ""
    ports:
      - "5173:80"
    depends_on:
      - api

volumes:
  pgdata:
```

> **.NET:** troque `ports` para `5000:8080`, use
> `ConnectionStrings__DefaultConnection: "Host=db;Port=5432;Database=${DB_NAME:-app};Username=${DB_USER:-app};Password=${DB_PASSWORD}"`
> e remova `PORT`.
>
> **Sem banco:** remova `db`, o volume e o `depends_on`.
> **Sem frontend:** remova `web`.

#### E) `.env.example`

```bash
# Copie para .env (nao versionar).
DB_NAME=app
DB_USER=app
DB_PASSWORD=troque-esta-senha
JWT_SECRET=gere-com-openssl-rand-hex-32
```

### 4.5 Checklist rápido (10 minutos)

- [ ] `.dockerignore` em cada contexto de build
- [ ] Dockerfile multi-stage (build ≠ runtime)
- [ ] Porta exposta coerente com a aplicação (`EXPOSE` + `ports`)
- [ ] `docker-compose.yml` com `db` saudável e `depends_on`
- [ ] Volume para o banco
- [ ] `.env.example` + `.env` fora do git
- [ ] Frontend com proxy `/api` e fallback SPA
- [ ] Sem segredo no Dockerfile/imagem
- [ ] `docker compose up --build -d` sobe tudo
- [ ] README com o comando único

### 4.6 Comandos e verificação

```bash
# subir tudo (build + start em background)
docker compose up --build -d

# status e logs
docker compose ps
docker compose logs -f api
docker compose logs -f web

# verificar endpoints
curl -i http://localhost:5173/            # frontend
curl -i http://localhost:5173/api/health  # proxy -> API
curl -i http://localhost:3000/health      # API direta (se exposta)

# parar
docker compose down        # mantém o volume
docker compose down -v     # apaga o volume do banco

# reiniciar só a API após mudar .env
docker compose up -d --force-recreate api

# backup do banco
docker compose exec db pg_dump -U app app > backup.sql
```

### 4.7 Armadilhas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| CORS no navegador | frontend e API em origens diferentes | proxy `/api` no nginx (mesma origem) ou CORS explícito no backend |
| `VITE_*` não muda | variável é embutida no build | rebuild da imagem |
| Container não conecta no banco | API subiu antes do banco | `depends_on` + healthcheck + retry de conexão |
| Build lento/errado | `node_modules`/`bin` copiados | `.dockerignore` + instalar dentro da imagem |
| Dados somem ao reiniciar | banco sem volume | volume nomeado |
| 404 ao atualizar rota | falta fallback SPA | `try_files ... /index.html` |
| Segredo no repositório | `.env` versionado | `.gitignore` + `.env.example` |
| Porta ocupada | serviço local rodando | mudar porta publicada ou parar o local |
| Migração concorrente | várias réplicas migrando | rodar migração uma vez/na inicialização |
| Imagem enorme | build sem multi-stage | separar build e runtime |

### 4.8 Outras stacks (referência)

| Stack | Imagem de build | Imagem de runtime | Comando de build | Start |
|---|---|---|---|---|
| Node/TS | `node:24-alpine` | `node:24-alpine` | `npm run build` | `node dist/main.js` |
| .NET | `mcr.microsoft.com/dotnet/sdk:9.0` | `mcr.microsoft.com/dotnet/aspnet:9.0` | `dotnet publish -c Release` | `dotnet App.dll` |
| Python | `python:3.13-slim` | `python:3.13-slim` | `pip install -r requirements.txt` | `uvicorn app:app --host 0.0.0.0` |
| Go | `golang:1.23` | `gcr.io/distroless/static` | `go build -o app` | `./app` |
| Java | `maven:3.9-eclipse-temurin-21` | `eclipse-temurin:21-jre` | `mvn package` | `java -jar app.jar` |

---

## 5. Como quero que a IA atue no desafio

### 5.1 Briefing recomendado

```text
Contexto: leia Desafio_FullStore/CONTEXTO-IA.md.
Desafio: <cole o enunciado>.
Restrições: <tempo, stack obrigatória, o que não pode mudar>.

Antes de codar:
1) faça perguntas de esclarecimento e liste premissas;
2) proponha a stack mínima e a estrutura de pastas;
3) escreva uma mini-spec (requisitos + decisões + critérios de aceite);
4) aguarde meu ok.

Depois:
- implemente em fatias verticais, começando pelo Docker;
- rode build/testes/curl e me mostre a evidência;
- diga o que ficou fora de escopo.
```

### 5.2 Roteiro sugerido (aplicação do zero)

1. **Entender** o enunciado e listar requisitos + critérios de aceite.
2. **Decidir** stack e arquitetura mínima (não superdimensionar).
3. **Criar o esqueleto** com Docker funcionando antes das features.
4. **Implementar fatias verticais** (uma feature por vez, do banco à tela).
5. **Testar** o que tem regra e a borda principal.
6. **Documentar** como rodar, decisões e limitações.

### 5.3 Definition of Done

- [ ] Requisito atendido e critério de aceite verificável.
- [ ] `docker compose up --build` sobe a aplicação.
- [ ] Build/typecheck/lint/testes passando.
- [ ] Sem segredo no código; configuração via ambiente.
- [ ] Sem mudança fora do escopo.
- [ ] Erros com código estável e mensagem útil.
- [ ] README com como rodar e o que foi decidido.
- [ ] `git status` revisado antes do commit.

### 5.4 Anti-padrões que eu corrijo na revisão

- Controller com regra de negócio.
- Entidade anêmica + serviço manipulando campos públicos.
- `Application` importando `Infrastructure`.
- DTO = entidade de domínio serializada.
- `catch (Exception) { }` silencioso.
- URL de API hardcoded no frontend.
- Cache sem invalidação.
- Concorrência resolvida "na sorte" (sem lock/versão).
- Teste que só cobre o caminho feliz.
- Dockerfile sem multi-stage e com segredo embutido.

---

> **Resumo em uma frase:** pense antes de codar, mantenha o domínio no centro, exponha contratos explícitos,
> verifique cada passo e entregue o ambiente reproduzível com `docker compose up`.
