# Tasks — Query Endpoint

> Gerado a partir de `specs/query-endpoint/plan.md` via Spec Driven Development.
> Cada task é atômica: pode ser implementada, testada e revisada de forma independente.

---

## Tabela de tasks

| ID | Descrição resumida | Estimativa | Depende de |
|----|--------------------|:----------:|------------|
| QE-001 | Setup do endpoint HTTP (handler + rota) | P | — |
| QE-002 | Validação de input com Zod | P | QE-001 |
| QE-003 | Configuração do cliente Azure OpenAI (embeddings) | P | — |
| QE-004 | Integração com Azure AI Search (busca top-5) | M | QE-003 |
| QE-005 | Leitura e aplicação do system prompt versionado | P | — |
| QE-006 | Montagem do prompt respeitando o context budget | M | QE-004, QE-005 |
| QE-007 | Chamada ao GPT-4o com retry e exponential backoff | M | QE-006 |
| QE-008 | Validação de output e montagem da resposta com source_document | P | QE-007 |
| QE-009 | Structured logging com pino em todas as etapas | P | QE-001 |
| QE-010 | Testes de integração do endpoint (happy path + falhas) | G | QE-008, QE-009 |

---

## Detalhamento das tasks

---

### QE-001 — Setup do endpoint HTTP (handler + rota)

**Descrição:** Criar o Azure Function HTTP trigger em `src/functions/query/handler.ts` com a rota `POST /api/query`. O handler deve receber o request, extrair o body e chamar a pipeline (stub por enquanto), e retornar 200 com body vazio. Sem lógica de negócio ainda.

**Critérios de aceite:**
- `POST /api/query` com qualquer body JSON retorna HTTP 200.
- `GET /api/query` retorna HTTP 405 (method not allowed).
- O function app inicia localmente sem erros (`func start`).
- O handler segue a assinatura do Azure Functions v4 (`app.http(...)`).

**Dependências:** nenhuma.

**Estimativa:** P

---

### QE-002 — Validação de input com Zod

**Descrição:** Criar `src/functions/query/validator.ts` com o schema Zod que valida o body do request. O campo obrigatório é `question: string` (não vazio, máximo 1.000 caracteres). O handler deve rejeitar inputs inválidos com HTTP 422 e body `{ error, details }` antes de qualquer processamento.

**Critérios de aceite:**
- `POST /api/query` sem `question` retorna HTTP 422 com `error: "VALIDATION_ERROR"`.
- `POST /api/query` com `question: ""` retorna HTTP 422.
- `POST /api/query` com `question` válida retorna HTTP 200 (handler segue o fluxo normal).
- O schema Zod exporta o tipo inferido `QueryInput` (usado pelo handler sem `as any`).
- Nenhuma chamada externa é feita antes da validação passar.

**Dependências:** QE-001.

**Estimativa:** P

---

### QE-003 — Configuração do cliente Azure OpenAI (embeddings)

**Descrição:** Criar `src/services/completion.ts` com a inicialização do cliente `@azure/openai` para embeddings. A configuração (endpoint, api-key, deployment) deve vir de variáveis de ambiente via `src/shared/config.ts`. Expor função `generateEmbedding(text: string): Promise<number[]>`.

**Critérios de aceite:**
- As variáveis `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` e `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` são lidas de `process.env` sem hard-code.
- Se qualquer variável estiver ausente, a aplicação falha no boot com mensagem clara (não em runtime).
- A função `generateEmbedding` lança `EmbeddingError` (custom error de `src/shared/errors.ts`) em caso de falha da API.
- Teste unitário com mock do cliente Azure passa (sem chamada real).

**Dependências:** nenhuma.

**Estimativa:** P

---

### QE-004 — Integração com Azure AI Search (busca top-5)

**Descrição:** Criar `src/services/search.ts` com a função `searchChunks(embedding: number[]): Promise<Chunk[]>` que consulta o Azure AI Search e retorna os top-5 chunks mais relevantes. Cada `Chunk` deve conter: `content`, `source_document`, `validity_date` (para tratamento de documentos contraditórios conforme ADR-0003).

**Critérios de aceite:**
- A função retorna exatamente 5 chunks quando o índice tem resultados suficientes (configurado via `$top=5`).
- Cada chunk retornado tem os campos `content`, `source_document` e `validity_date` tipados (não `any`).
- Se o Azure AI Search retornar erro HTTP, a função lança `SearchError` com o status original.
- O campo `validity_date` é incluído na query de seleção (`select` param).
- Teste unitário com mock do cliente `@azure/search-documents` passa.

**Dependências:** QE-003.

**Estimativa:** M

---

### QE-005 — Leitura e aplicação do system prompt versionado

**Descrição:** Criar lógica em `src/services/prompt-builder.ts` para ler o system prompt de `prompts/system-prompt.md` em tempo de boot (não a cada request). O conteúdo deve ser cacheado em memória. Expor constante `SYSTEM_PROMPT: string`.

**Critérios de aceite:**
- O arquivo `prompts/system-prompt.md` é lido uma única vez no boot (não a cada chamada).
- Se o arquivo não existir, a aplicação falha no boot com mensagem clara.
- O conteúdo do system prompt está disponível como string sem formatação Markdown extra.
- Teste unitário verifica que o arquivo é lido apenas uma vez mesmo com múltiplas chamadas.

**Dependências:** nenhuma.

**Estimativa:** P

---

### QE-006 — Montagem do prompt respeitando o context budget

**Descrição:** Implementar `buildPrompt(question: string, chunks: Chunk[]): PromptPayload` em `src/services/prompt-builder.ts`. O payload deve respeitar o context budget definido na ADR-0002: ~4K tokens para system prompt, ~8K para chunks (5 chunks de ~1.500 tokens), pergunta do usuário. Chunks de documentos contraditórios devem incluir aviso de vigência conforme ADR-0003 (priorizar `validity_date` mais recente).

**Critérios de aceite:**
- O payload resultante nunca ultrapassa 128K tokens (limite do GPT-4o).
- Chunks são ordenados por `validity_date` decrescente antes de serem incluídos no prompt.
- Se dois chunks têm o mesmo `source_document` mas `validity_date` diferente, o mais recente vem primeiro e recebe prefixo `[VERSÃO VIGENTE]`; o mais antigo recebe `[VERSÃO OBSOLETA]`.
- A função é pura (sem side-effects): mesmos inputs → mesmo output.
- Teste unitário cobre: ordenação por vigência, presença dos prefixos de contradição, e ausência de conteúdo do system prompt duplicado.

**Dependências:** QE-004, QE-005.

**Estimativa:** M

---

### QE-007 — Chamada ao GPT-4o com retry e exponential backoff

**Descrição:** Implementar `getChatCompletion(payload: PromptPayload): Promise<string>` em `src/services/completion.ts`. A função chama a Azure OpenAI com o modelo GPT-4o. Deve implementar retry com exponential backoff para erros transitórios (HTTP 429, 503): 3 tentativas, delay inicial de 1s, fator 2.

**Critérios de aceite:**
- Em caso de HTTP 429, a função espera e retenta até 3 vezes antes de lançar `CompletionError`.
- Em caso de erro não-transitório (ex: HTTP 400), a função falha imediatamente (sem retry).
- O número de retries e o delay inicial são configuráveis via `src/shared/config.ts` (não hard-coded).
- Cada tentativa é logada com pino (nível `warn`) incluindo o número da tentativa e o delay.
- Teste unitário com mock simula 2 falhas seguidas de sucesso e verifica 3 chamadas ao cliente.

**Dependências:** QE-006.

**Estimativa:** M

---

### QE-008 — Validação de output e montagem da resposta com source_document

**Descrição:** Criar `src/functions/query/response-builder.ts` com a função `buildResponse(answer: string, chunks: Chunk[]): QueryResponse`. O response body deve conter: `answer: string`, `source_documents: SourceDocument[]` (lista dos documentos usados como fonte), `timestamp: string` (ISO 8601).

**Critérios de aceite:**
- `source_documents` contém apenas os documentos cujos chunks foram incluídos no prompt (não todos os recuperados se algum foi descartado por budget).
- Documentos duplicados em `source_documents` são deduplicados por `source_document`.
- O schema Zod de output (`QueryResponse`) é validado antes de retornar ao cliente; se inválido, retorna HTTP 500.
- `timestamp` está no formato ISO 8601 UTC.
- Teste unitário verifica deduplicação e presença de todos os campos obrigatórios.

**Dependências:** QE-007.

**Estimativa:** P

---

### QE-009 — Structured logging com pino em todas as etapas

**Descrição:** Configurar `src/shared/logger.ts` com pino e adicionar log estruturado nas etapas críticas do handler: recebimento do request (nível `info`), resultado da busca (nível `debug`, incluindo IDs dos chunks), chamada ao GPT-4o (nível `info`, sem logar o conteúdo da resposta), e erros (nível `error` com stack trace). Nenhum dado sensível (pergunta do usuário, tokens de API) deve aparecer nos logs.

**Critérios de aceite:**
- Cada log tem os campos: `level`, `timestamp`, `requestId`, `msg`, e campos de contexto relevantes.
- O `requestId` é gerado no início do handler e propagado para todos os logs do request.
- O conteúdo de `question` não aparece em nenhum log de nível `info` ou superior.
- Em ambiente de teste, o logger usa nível `silent` (sem output) para não poluir a saída dos testes.
- Teste unitário verifica que o logger não loga `question` em nível `info`+.

**Dependências:** QE-001.

**Estimativa:** P

---

### QE-010 — Testes de integração do endpoint (happy path + falhas)

**Descrição:** Criar testes em `tests/integration/query-endpoint.test.ts` que exercitam o endpoint de ponta a ponta com mocks para Azure OpenAI e Azure AI Search (usando `msw`). Cobrir: happy path, input inválido, falha no search, falha no GPT-4o (após retries), e documentos contraditórios.

**Critérios de aceite:**
- Happy path: `POST /api/query` com question válida retorna HTTP 200 com `answer` e `source_documents` não vazios.
- Input inválido: question vazia retorna HTTP 422 com `error: "VALIDATION_ERROR"` (sem chamar Azure).
- Falha no search (mock retorna 503): retorna HTTP 502 com `error: "SEARCH_UNAVAILABLE"`.
- Falha no GPT-4o após 3 retries (mock retorna 429 em todas): retorna HTTP 502 com `error: "COMPLETION_UNAVAILABLE"`.
- Documentos contraditórios: resposta inclui `source_documents` com o mais recente listado primeiro.
- Todos os 5 cenários passam em CI sem chamadas reais para Azure.
- Cobertura de linha do `handler.ts` >= 90% após esta task.

**Dependências:** QE-008, QE-009.

**Estimativa:** G

---

## Ordem de implementação sugerida

```
QE-001 → QE-002 → QE-009        (setup do endpoint + validação + logging)
QE-003 → QE-004                  (clientes Azure)
QE-005 → QE-006                  (prompt building)
QE-007 → QE-008                  (completion + response)
QE-010                            (testes de integração — depende de tudo acima)
```

As tasks QE-001/QE-002/QE-009 e QE-003/QE-004/QE-005 podem ser desenvolvidas em paralelo por dois devs.
