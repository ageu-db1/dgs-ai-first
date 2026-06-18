# Árvore de Skills — NovaTech Assistant

> Exercício 2.3 — Definição de estratégia de skills do projeto  
> Hierarquia: Foundation → Domain → Artifact

---

## Visão geral

```
skills/
├── foundation/                  # Convenções globais — base de todas as outras
│   ├── typescript-conventions.md
│   ├── error-handling.md
│   ├── logging.md
│   └── env-config.md
│
├── domain/                      # Padrões por camada
│   ├── azure-functions-endpoint.md
│   ├── rag-pipeline.md
│   ├── azure-ai-search-integration.md
│   ├── testing-patterns.md
│   └── react-components.md
│
└── artifact/                    # Receitas de geração específicas
    ├── create-rag-endpoint.md
    ├── create-integration-test.md
    ├── create-react-card.md
    ├── create-adr.md
    └── create-sdd-spec.md
```

---

## FOUNDATION — Convenções Globais

As skills de Foundation são a base do projeto. Toda skill de Domain e Artifact as referencia explicitamente. São criadas antes de qualquer código de produção.

---

### F-01 — `typescript-conventions.md`

| Campo | Valor |
|-------|-------|
| **Nome** | typescript-conventions |
| **Arquivo** | `skills/foundation/typescript-conventions.md` |
| **Descrição / Frase-ativação** | "Crie código TypeScript seguindo os padrões do projeto NovaTech" |
| **Quem cria** | Tech Lead (define) + Dev Sênior (revisa) |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot e Claude Code |
| **Frequência** | **Muito alta** — referenciada por todas as skills de Domain e Artifact; implícita em toda geração de código |

**Cobre:**
- `strict: true` habilitado; nunca usar `any`, preferir `unknown`
- Nomeação: `camelCase` para variáveis/funções, `PascalCase` para tipos/classes, `UPPER_SNAKE` para constantes de ambiente
- Imports: absolute paths via `tsconfig.json` paths aliases (`@/services`, `@/shared`)
- Exports: named exports sempre; default export apenas em módulos de entrypoint (handler.ts)
- Tipos de retorno explícitos em todas as funções públicas
- Zod para validação em boundaries externos (entrada de HTTP, leitura de env)

---

### F-02 — `error-handling.md`

| Campo | Valor |
|-------|-------|
| **Nome** | error-handling |
| **Arquivo** | `skills/foundation/error-handling.md` |
| **Descrição / Frase-ativação** | "Como tratar erros neste projeto" / "Adicione tratamento de erro ao endpoint" |
| **Quem cria** | Tech Lead |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot; QA para validar que cenários de falha são cobertos |
| **Frequência** | **Alta** — toda função que chama Azure AI Search, Azure OpenAI ou lê env precisa desta skill |

**Cobre:**
- Hierarquia de erros customizados em `src/shared/errors.ts`: `AppError (base) → SearchError, CompletionError, ValidationError, ConfigError`
- Retry com exponential backoff (3 tentativas, backoff 200ms/400ms/800ms) para chamadas Azure
- Nunca expor stack traces em respostas HTTP; logar internamente com correlation ID
- Erros esperados (ex: documento não encontrado) vs. erros inesperados (ex: Azure fora do ar): tratamentos distintos
- Pattern: `Result<T, E>` para funções que podem falhar sem exceção (serviços internos)

---

### F-03 — `logging.md`

| Campo | Valor |
|-------|-------|
| **Nome** | logging |
| **Arquivo** | `skills/foundation/logging.md` |
| **Descrição / Frase-ativação** | "Adicione logs estruturados" / "Como logar neste projeto" |
| **Quem cria** | Tech Lead |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot; Delivery Manager para entender o que está sendo monitorado |
| **Frequência** | **Alta** — todo handler e service usa pino |

**Cobre:**
- Logger instanciado em `src/shared/logger.ts` (pino, JSON output)
- Campos obrigatórios em todo log: `correlationId`, `timestamp`, `module`, `level`
- Campos proibidos em logs: tokens, conteúdo de documentos completos, dados pessoais
- Níveis: `debug` (desenvolvimento), `info` (fluxo normal), `warn` (degradação), `error` (falha tratada), `fatal` (falha irrecuperável)
- Log de latência em chamadas externas (Azure AI Search, Azure OpenAI): `{duration_ms, status}`

---

### F-04 — `env-config.md`

| Campo | Valor |
|-------|-------|
| **Nome** | env-config |
| **Arquivo** | `skills/foundation/env-config.md` |
| **Descrição / Frase-ativação** | "Como ler variáveis de ambiente" / "Configure o cliente Azure no projeto" |
| **Quem cria** | Tech Lead |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot; QA para saber quais env vars precisam ser mockadas em testes |
| **Frequência** | **Média** — lida na criação de novos serviços e endpoints |

**Cobre:**
- Toda configuração lida em `src/shared/config.ts`, validada com Zod na inicialização (fail-fast)
- Nunca acessar `process.env` diretamente fora de `config.ts`
- Nomenclatura de variáveis: `AZURE_OPENAI_ENDPOINT`, `AZURE_SEARCH_KEY`, `AZURE_SEARCH_INDEX_NAME`
- Em testes: injeção via objetos tipados — não sobrescrever `process.env` diretamente
- `.env.example` sempre atualizado; `.env` nunca comitado

---

## DOMAIN — Padrões por Camada

Skills de Domain descrevem como uma camada inteira é organizada. Referenciam as skills Foundation. São usadas para orientar Copilot/Claude quando se trabalha em uma camada específica.

---

### D-01 — `azure-functions-endpoint.md`

| Campo | Valor |
|-------|-------|
| **Nome** | azure-functions-endpoint |
| **Arquivo** | `skills/domain/azure-functions-endpoint.md` |
| **Descrição / Frase-ativação** | "Crie um endpoint Azure Functions para o projeto" / "Como estruturar um handler HTTP" |
| **Quem cria** | Tech Lead + Dev Sênior |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot e Claude Code |
| **Frequência** | **Alta** — usada para query endpoint, feedback endpoint, health check, e quaisquer futuros endpoints |

**Cobre:**
- Estrutura obrigatória de pasta: `src/functions/<nome>/handler.ts`, `validator.ts`, `response-builder.ts`
- Azure Functions v4 com `app.http()` (não o modelo v3 com `module.exports`)
- `handler.ts` é fino: orquestra, não implementa lógica de negócio
- `validator.ts` usa Zod com schema exportado (reutilizável nos testes)
- Retorno sempre tipado: `{ status: number, body: ResponseSchema }`
- Referencia: F-01 (TypeScript), F-02 (error handling), F-03 (logging)

---

### D-02 — `rag-pipeline.md`

| Campo | Valor |
|-------|-------|
| **Nome** | rag-pipeline |
| **Arquivo** | `skills/domain/rag-pipeline.md` |
| **Descrição / Frase-ativação** | "Implemente o fluxo RAG" / "Como montar o prompt com chunks e context budget" |
| **Quem cria** | Tech Lead + Dev Sênior |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot e Claude Code; QA para entender o fluxo em testes de integração |
| **Frequência** | **Alta** — core do projeto; todo teste de integração e o query endpoint dependem desta skill |

**Cobre:**
- Context budget: system prompt ~4K tokens + chunks ~8K (5 chunks × ~1.500 tokens) + pergunta + histórico ≤3 turnos
- Montagem do prompt em `src/services/prompt-builder.ts`: system prompt (de `/prompts/system-prompt.md`) + chunks ordenados por score + pergunta
- Metadado de vigência em cada chunk: `{source_document, version_date, is_superseded}`
- Instrução ao modelo: priorizar chunk com `version_date` mais recente quando houver contradição
- Embedding gerado via Azure OpenAI (mesmo endpoint, modelo `text-embedding-ada-002`)
- Retorno obrigatório: `{ answer: string, source_document: string, confidence_note?: string }`

---

### D-03 — `azure-ai-search-integration.md`

| Campo | Valor |
|-------|-------|
| **Nome** | azure-ai-search-integration |
| **Arquivo** | `skills/domain/azure-ai-search-integration.md` |
| **Descrição / Frase-ativação** | "Busque chunks no Azure AI Search" / "Como integrar com o índice de busca" |
| **Quem cria** | Dev Sênior |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot |
| **Frequência** | **Média** — criada uma vez, referenciada pelo query endpoint e pelo pipeline de ingestão |

**Cobre:**
- Cliente em `src/services/search.ts` com interface `SearchService` (facilita mock em testes)
- Busca semântica com `top: 5`, filtro por `is_superseded: false` por padrão
- Retry com backoff (ver F-02) em `SearchError`
- Campos obrigatórios no resultado: `content`, `source_document`, `version_date`, `score`
- Em testes de integração: usar `msw` para interceptar chamadas HTTP ao Azure Search — não apontar para índice real

---

### D-04 — `testing-patterns.md`

| Campo | Valor |
|-------|-------|
| **Nome** | testing-patterns |
| **Arquivo** | `skills/domain/testing-patterns.md` |
| **Descrição / Frase-ativação** | "Escreva testes para este módulo" / "Como testar endpoints/services neste projeto" |
| **Quem cria** | Tech Lead + QA |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot; QA para verificar aderência aos padrões |
| **Frequência** | **Muito alta** — toda task de implementação gera testes; QA revisa contra esta skill |

**Cobre:**
- Framework: Vitest (configurado em `vitest.config.ts`)
- **Unit tests** (`tests/unit/`): zero chamadas externas, mocks para todos os serviços via `vi.mock()`
- **Integration tests** (`tests/integration/`): mocks para APIs externas via `msw`; testa integração entre módulos internos reais
- **E2e tests** (`tests/e2e/`): com cautela — consomem tokens reais; só para smoke test do fluxo completo
- Fixtures compartilhados em `tests/fixtures/`: `chunks.ts`, `queries.ts`, `expected-responses.ts`
- Critério de aceite verificável: não testar "funcionar corretamente", testar output exato ou comportamento específico
- Nomenclatura: `describe('NomeDoMódulo')` > `it('deve <comportamento esperado> quando <condição>')`

---

### D-05 — `react-components.md`

| Campo | Valor |
|-------|-------|
| **Nome** | react-components |
| **Arquivo** | `skills/domain/react-components.md` |
| **Descrição / Frase-ativação** | "Crie um componente React para o painel web" / "Como organizar componentes no dashboard" |
| **Quem cria** | Dev Sênior (frontend) |
| **Quem consome** | Dev Pleno — via GitHub Copilot; Product Specialist para revisar aderência ao design |
| **Frequência** | **Média** — usada durante a fase de desenvolvimento do painel web |

**Cobre:**
- Localização: `src/web/src/components/<NomeComponente>/index.tsx` + `<NomeComponente>.test.tsx`
- Componentes funcionais com TypeScript; props tipadas com interface explícita
- Sem estado global: dados via props ou React Query (sem Redux)
- Componentes de display (cards, tabelas) vs. componentes de container (páginas): separação clara
- Referencia F-01 (TypeScript conventions)

---

## ARTIFACT — Receitas de Geração Específicas

Skills de Artifact são receitas passo a passo para criar um artefato completo. Referenciam Foundation e Domain. São as mais diretamente ativadas por um agente em contexto de codificação.

---

### A-01 — `create-rag-endpoint.md`

| Campo | Valor |
|-------|-------|
| **Nome** | create-rag-endpoint |
| **Arquivo** | `skills/artifact/create-rag-endpoint.md` |
| **Descrição / Frase-ativação** | "Crie um endpoint RAG" / "Implemente o query endpoint seguindo o padrão do projeto" |
| **Quem cria** | Dev Sênior |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot e Claude Code |
| **Frequência** | **Alta** — query endpoint é o core; variações futuras (feedback, health) usam a mesma receita |

**Receita (passos que o agente deve seguir):**
1. Criar pasta `src/functions/<nome>/` com `handler.ts`, `validator.ts`, `response-builder.ts`
2. Definir schema de input e output em `validator.ts` com Zod
3. Em `handler.ts`: validar input → chamar `SearchService` → chamar `PromptBuilder` → chamar `CompletionService` → retornar resposta
4. Aplicar context budget (referencia D-02)
5. Aplicar error handling (referencia F-02) e logging (referencia F-03)
6. Criar `tests/integration/<nome>.test.ts` com mock do Azure AI Search via msw

**Referencia:** F-01, F-02, F-03, D-01, D-02, D-03

---

### A-02 — `create-integration-test.md`

| Campo | Valor |
|-------|-------|
| **Nome** | create-integration-test |
| **Arquivo** | `skills/artifact/create-integration-test.md` |
| **Descrição / Frase-ativação** | "Escreva testes de integração para este endpoint" / "Crie testes que cobram os critérios de aceite da task" |
| **Quem cria** | QA + Dev Sênior |
| **Quem consome** | Dev Pleno, Dev Sênior — via GitHub Copilot; QA para validar cobertura |
| **Frequência** | **Muito alta** — toda task de implementação exige testes de integração |

**Receita (passos que o agente deve seguir):**
1. Identificar os critérios de aceite da task no `tasks.md` correspondente
2. Criar `tests/integration/<nome>.test.ts`
3. Importar fixtures de `tests/fixtures/` — não inventar dados inline
4. Configurar `msw` handlers para Azure AI Search e Azure OpenAI
5. Um `it()` por critério de aceite da task
6. Asserções: verificar status HTTP, estrutura do body (com `expect.objectContaining`), e que o log de latência foi emitido

**Referencia:** F-01, D-04

---

### A-03 — `create-react-card.md`

| Campo | Valor |
|-------|-------|
| **Nome** | create-react-card |
| **Arquivo** | `skills/artifact/create-react-card.md` |
| **Descrição / Frase-ativação** | "Crie um card de resposta no painel web" / "Implemente o componente de exibição de resposta do assistente" |
| **Quem cria** | Dev Sênior (frontend) |
| **Quem consome** | Dev Pleno — via GitHub Copilot; Product Specialist para revisar UX |
| **Frequência** | **Média** — painel web tem número finito de componentes |

**Receita (passos que o agente deve seguir):**
1. Criar `src/web/src/components/<NomeCard>/index.tsx` e `<NomeCard>.test.tsx`
2. Definir interface de props com tipo explícito (ex: `ResponseCardProps`)
3. Implementar componente funcional com display dos campos: `answer`, `source_document`, timestamp
4. Incluir estado de loading e estado de erro visível
5. Teste: renderizar com React Testing Library, verificar texto visível e estado de erro

**Referencia:** F-01, D-05

---

### A-04 — `create-adr.md`

| Campo | Valor |
|-------|-------|
| **Nome** | create-adr |
| **Arquivo** | `skills/artifact/create-adr.md` |
| **Descrição / Frase-ativação** | "Crie um ADR para esta decisão" / "Documente esta decisão arquitetural" |
| **Quem cria** | Tech Lead |
| **Quem consome** | Tech Lead, Dev Sênior — via Claude Code; Delivery Manager para comunicar decisões ao cliente |
| **Frequência** | **Baixa** — ADRs são criados pontualmente em decisões arquiteturais relevantes |

**Receita:**
1. Nomear o arquivo: `docs/adr/NNNN-titulo-da-decisao.md` (próximo número na sequência)
2. Seções obrigatórias: **Contexto** (por que esta decisão foi necessária), **Decisão** (o que foi decidido, em uma frase), **Consequências** (o que muda, incluindo trade-offs negativos), **Alternativas Consideradas** (o que foi descartado e por quê)
3. Referenciar o ADR no `AGENTS.md` em "Decisões vigentes"

---

### A-05 — `create-sdd-spec.md`

| Campo | Valor |
|-------|-------|
| **Nome** | create-sdd-spec |
| **Arquivo** | `skills/artifact/create-sdd-spec.md` |
| **Descrição / Frase-ativação** | "Escreva o requirements.md para esta feature" / "Converta este plan em tasks atômicas" |
| **Quem cria** | Product Specialist (requirements.md) + Tech Lead (plan.md) + Dev (tasks.md) |
| **Quem consome** | Todos os papéis — via Claude Code e Claude chat; é o artefato de entrada para o desenvolvimento |
| **Frequência** | **Alta** — um ciclo SDD para cada um dos 5 módulos do projeto (query, feedback, ingestão, bot, painel) |

**Receita:**
1. **requirements.md** (Product Specialist): user stories no formato "Como [papel], quero [ação] para [valor]"; critérios de aceite verificáveis; restrições de negócio (ex: context budget, documentos contraditórios)
2. **plan.md** (Tech Lead): Approach (fluxo técnico numerado), Technical Decisions, Dependencies (o que precisa estar pronto antes), referências a ADRs vigentes
3. **tasks.md** (Dev): tasks atômicas com `ID`, `descrição`, `critérios de aceite` (verificáveis), `dependências` (IDs de outras tasks), `estimativa` (P/M/G)

---

## Mapa de consumo por papel e agente

| Skill | Tech Lead | Dev Sênior | Dev Pleno | QA | Product Specialist | Delivery Manager | Copilot | Claude Code |
|-------|:---------:|:----------:|:---------:|:--:|:------------------:|:----------------:|:-------:|:-----------:|
| F-01 TypeScript | ✓ cria | ✓ revisa | ✓ consome | — | — | — | ✓ | ✓ |
| F-02 Error Handling | ✓ cria | ✓ consome | ✓ consome | ✓ valida | — | — | ✓ | ✓ |
| F-03 Logging | ✓ cria | ✓ consome | ✓ consome | ✓ valida | — | ✓ entende | ✓ | ✓ |
| F-04 Env Config | ✓ cria | ✓ consome | ✓ consome | ✓ entende | — | — | ✓ | ✓ |
| D-01 AZ Functions | ✓ cria | ✓ cria | ✓ consome | — | — | — | ✓ | ✓ |
| D-02 RAG Pipeline | ✓ cria | ✓ cria | ✓ consome | ✓ entende | — | — | ✓ | ✓ |
| D-03 AI Search | — | ✓ cria | ✓ consome | — | — | — | ✓ | — |
| D-04 Testing | ✓ orienta | ✓ cria | ✓ consome | ✓ cria | — | — | ✓ | ✓ |
| D-05 React | — | ✓ cria | ✓ consome | — | ✓ revisa | — | ✓ | — |
| A-01 RAG Endpoint | — | ✓ cria | ✓ consome | — | — | — | ✓ | ✓ |
| A-02 Integration Test | — | ✓ cria | ✓ consome | ✓ cria | — | — | ✓ | ✓ |
| A-03 React Card | — | ✓ cria | ✓ consome | — | ✓ revisa | — | ✓ | — |
| A-04 ADR | ✓ cria | ✓ consome | — | — | ✓ lê | ✓ lê | — | ✓ |
| A-05 SDD Spec | ✓ orienta | ✓ revisa | ✓ consome | ✓ valida | ✓ cria | ✓ lê | — | ✓ |

---

## Frequência de uso consolidada

| Tier | Skills | Razão |
|------|--------|-------|
| **Muito alta** | F-01, D-04, A-02 | Usadas em toda geração de código e em todo ciclo de task |
| **Alta** | F-02, F-03, D-01, D-02, A-01, A-05 | Usadas para cada endpoint novo e cada ciclo SDD |
| **Média** | F-04, D-03, D-05, A-03 | Usadas na criação de módulos específicos |
| **Baixa** | A-04 | Criada pontualmente em decisões arquiteturais |

---

## Notas de manutenção

- Skills de **Foundation** raramente mudam após a definição inicial — mudanças exigem aprovação do Tech Lead e impactam todo o projeto.
- Skills de **Domain** evoluem quando um padrão de camada muda (ex: migração de Azure Functions v4 para outra versão).
- Skills de **Artifact** são as mais voláteis — evoluem com cada novo módulo que adiciona padrões à receita.
- Toda mudança de skill deve ser registrada como commit no repositório com mensagem descritiva do que mudou e por quê.
