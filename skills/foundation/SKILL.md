# SKILL: typescript-conventions

> **Foundation F-01** — Base de todas as skills do projeto NovaTech  
> Referenciada por: D-01, D-02, D-03, D-04, D-05, A-01, A-02, A-03  
> Frequência de uso: **Muito alta** — implícita em toda geração de código

---

## Contexto

Este projeto é o **NovaTech Assistant**, um pipeline de RAG em TypeScript rodando em Azure Functions v4. O código é consumido por agentes de IA (GitHub Copilot, Claude Code) e por desenvolvedores com níveis distintos de experiência. As convenções aqui definidas evitam os erros mais comuns que modelos de linguagem cometem ao gerar TypeScript sem instrução específica: uso de `any`, imports frágeis por caminho relativo, omissão de tipos de retorno, e validação ausente em boundaries externos.

**Stack:** TypeScript 5, Node.js 18+, Azure Functions v4, Zod 3, Vitest  
**Configuração-base:** `tsconfig.json` com `"strict": true` (nunca desativar)

---

## Regras Prescritivas

### R-01 — Nunca usar `any`; preferir `unknown` em boundaries externos

Quando o tipo não pode ser determinado em compile-time (entrada de HTTP, resposta de API externa, leitura de JSON), use `unknown` e narrowe explicitamente. O `any` desativa a checagem de tipos silenciosamente.

### R-02 — Nomeação consistente

| Contexto | Convenção | Exemplo |
|---|---|---|
| Variáveis e funções | `camelCase` | `queryInput`, `buildPrompt()` |
| Tipos, interfaces, classes | `PascalCase` | `QueryInput`, `SearchResult`, `AppError` |
| Constantes de ambiente | `UPPER_SNAKE_CASE` | `AZURE_SEARCH_KEY`, `MAX_TOKENS` |
| Arquivos de módulo | `kebab-case` | `prompt-builder.ts`, `response-builder.ts` |
| Arquivos de entrypoint | sempre `handler.ts` | `src/functions/query/handler.ts` |

### R-03 — Imports: usar path aliases, não caminhos relativos profundos

Imports com `../../..` são frágeis e dificultam refatoração. Configure aliases em `tsconfig.json` e use-os. Caminhos relativos são aceitos apenas dentro do mesmo módulo (`./validator`, `./response-builder`).

### R-04 — Exports: named exports sempre; default export apenas em entrypoints

`export default` só é permitido em `handler.ts` (entrypoint de Azure Function). Todo o resto — tipos, funções, schemas, classes — usa `export` nomeado. Isso facilita tree-shaking, importações explícitas e mocks em testes.

### R-05 — Tipos de retorno explícitos em todas as funções públicas

Funções exportadas devem declarar o tipo de retorno. Funções privadas/internas podem omitir quando a inferência é óbvia. Funções assíncronas públicas devem declarar `Promise<T>`.

### R-06 — Zod obrigatório em todos os boundaries externos

"Boundary externo" = qualquer dado que entra no sistema sem garantia de tipo em compile-time:
- Corpo de requisição HTTP (`req.json()`)
- Resposta de APIs externas (Azure AI Search, Azure OpenAI)
- Variáveis de ambiente (`process.env`)
- Leitura de arquivos JSON

Validação Zod deve ocorrer na borda — não no meio do pipeline. Schemas Zod são exportados para reuso nos testes.

### R-07 — Nunca acessar `process.env` fora de `src/shared/config.ts`

Toda configuração é centralizada em `config.ts`, validada com Zod na inicialização. Se a variável não estiver presente ou tiver valor inválido, a aplicação falha na startup (fail-fast), não em runtime.

### R-08 — `import type` para importações somente de tipo

Quando importar apenas um tipo (não um valor), usar `import type`. Isso garante que a importação é eliminada em runtime e deixa explícito que não há efeito colateral.

---

## Exemplos Concretos

### Typing de boundary externo

```typescript
// ❌ DON'T — any desativa checagem silenciosamente
async function queryHandler(req: HttpRequest): Promise<HttpResponseInit> {
  const body: any = await req.json();
  return { status: 200, jsonBody: { answer: body.answer } }; // body pode ser undefined
}

// ✅ DO — unknown + narrowing explícito via Zod
async function queryHandler(req: HttpRequest): Promise<HttpResponseInit> {
  const body: unknown = await req.json();
  const validation = validateInput(body); // validateInput usa Zod internamente
  if (!validation.success) {
    return { status: 422, jsonBody: validation.failure };
  }
  const { question } = validation.data; // tipado como QueryInput
  return { status: 200, jsonBody: { answer: await processQuery(question) } };
}
```

### Schema Zod exportado + tipo inferido

```typescript
// ❌ DON'T — tipo duplicado manualmente, schema não exportado
type QueryInput = { question: string };

function validateInput(body: unknown): QueryInput | null {
  if (typeof body === 'object' && body !== null && 'question' in body) {
    return body as QueryInput; // cast inseguro
  }
  return null;
}

// ✅ DO — schema exportado, tipo inferido, retorno discriminado
import { z } from 'zod';

export const queryInputSchema = z.object({
  question: z
    .string({ required_error: 'question is required' })
    .min(1, 'question must not be empty')
    .max(1000, 'question must not exceed 1000 characters'),
});

export type QueryInput = z.infer<typeof queryInputSchema>;

export type ValidationFailure = {
  error: 'VALIDATION_ERROR';
  details: z.ZodIssue[];
};

export function validateInput(
  body: unknown,
): { success: true; data: QueryInput } | { success: false; failure: ValidationFailure } {
  const result = queryInputSchema.safeParse(body);
  if (result.success) {
    return { success: true, data: result.data };
  }
  return { success: false, failure: { error: 'VALIDATION_ERROR', details: result.error.issues } };
}
```

### Imports e exports

```typescript
// ❌ DON'T — caminho relativo profundo, import de tipo como valor
import { SearchResult, searchDocuments } from '../../../services/search';
import { AppError } from '../../../shared/errors';

// ✅ DO — alias configurado no tsconfig, import type separado
import { searchDocuments } from '@/services/search';
import { AppError } from '@/shared/errors';
import type { SearchResult } from '@/services/search';
```

### Tipo de retorno explícito em função pública

```typescript
// ❌ DON'T — tipo de retorno omitido; mudança interna quebra callers silenciosamente
export async function buildPrompt(question: string, chunks: SearchResult[]) {
  return { system: SYSTEM_PROMPT, user: formatChunks(chunks) + question };
}

// ✅ DO — retorno explícito; contrato público visível sem ler a implementação
export type PromptPayload = { system: string; user: string };

export async function buildPrompt(
  question: string,
  chunks: SearchResult[],
): Promise<PromptPayload> {
  return { system: SYSTEM_PROMPT, user: formatChunks(chunks) + question };
}
```

### Configuração centralizada com Zod

```typescript
// ❌ DON'T — process.env acessado diretamente no serviço
export async function searchDocuments(query: string) {
  const endpoint = process.env.AZURE_SEARCH_ENDPOINT; // pode ser undefined; falha em runtime
  const client = new SearchClient(endpoint!, ...);
}

// ✅ DO — config lida e validada em src/shared/config.ts; injetada via parâmetro ou importação
// src/shared/config.ts
import { z } from 'zod';

const configSchema = z.object({
  AZURE_SEARCH_ENDPOINT: z.string().url(),
  AZURE_SEARCH_KEY: z.string().min(1),
  AZURE_SEARCH_INDEX_NAME: z.string().min(1),
  AZURE_OPENAI_ENDPOINT: z.string().url(),
  AZURE_OPENAI_KEY: z.string().min(1),
});

export type AppConfig = z.infer<typeof configSchema>;

export function loadConfig(): AppConfig {
  const result = configSchema.safeParse(process.env);
  if (!result.success) {
    throw new Error(`Invalid configuration:\n${result.error.toString()}`);
  }
  return result.data;
}

// src/services/search.ts — consome config tipada
import { loadConfig } from '@/shared/config';

export async function searchDocuments(query: string): Promise<SearchResult[]> {
  const config = loadConfig();
  const client = new SearchClient(config.AZURE_SEARCH_ENDPOINT, config.AZURE_SEARCH_INDEX_NAME, ...);
  // ...
}
```

### Named exports vs default export

```typescript
// ❌ DON'T — default export em módulo de serviço
// src/services/search.ts
export default async function search(query: string) { ... }

// src/services/prompt-builder.ts
export default function build(question: string, chunks: SearchResult[]) { ... }

// ✅ DO — named exports em serviços; default apenas em entrypoint do Azure Functions
// src/services/search.ts
export async function searchDocuments(query: string): Promise<SearchResult[]> { ... }
export type { SearchResult }; // re-exporta o tipo junto

// src/functions/query/handler.ts — ÚNICO arquivo com default na prática (app.http é o entrypoint)
import { app } from '@azure/functions';
app.http('query', { methods: ['POST'], route: 'query', handler: queryHandler });
// Nota: handler.ts não usa export default; app.http registra a função diretamente
```

### import type

```typescript
// ❌ DON'T — importa tipo como valor; gera import em runtime desnecessário
import { QueryInput } from './validator';

// ✅ DO — import type eliminado em compile-time
import type { QueryInput } from './validator';
import { validateInput, queryInputSchema } from './validator'; // valores reais separados
```

---

## Anti-Padrões

Estes são os erros mais frequentes que agentes de IA (Copilot, Claude) geram **sem esta skill**.

### AP-01 — Casting com `as` para contornar erros de tipo

```typescript
// ❌ Anti-padrão — silencia erro real de tipagem
const result = JSON.parse(rawBody) as QueryInput;
console.log(result.question.toUpperCase()); // runtime error se question for undefined

// ✅ Correto — Zod valida antes de usar
const result = queryInputSchema.safeParse(JSON.parse(rawBody));
if (!result.success) throw new ValidationError(result.error.issues);
console.log(result.data.question.toUpperCase()); // garantido em compile-time
```

### AP-02 — Tipos de union implícita em vez de discriminated union

```typescript
// ❌ Anti-padrão — union sem discriminante; narrowing por checagem de propriedade é frágil
type Result = { data: QueryInput } | { error: string };

function handle(r: Result) {
  if ('error' in r) { ... } // funciona, mas o compilador não ajuda em refactors
}

// ✅ Correto — discriminated union com literal type
type Result =
  | { success: true; data: QueryInput }
  | { success: false; failure: ValidationFailure };

function handle(r: Result) {
  if (!r.success) { ... r.failure ... } // narrowing exato; adição de novo case gera erro
}
```

### AP-03 — Interfaces inline em vez de tipos nomeados exportados

```typescript
// ❌ Anti-padrão — tipo útil enterrado dentro de função; não pode ser reutilizado nos testes
export async function buildPrompt(question: string, chunks: { content: string; score: number }[]) {
  ...
}

// ✅ Correto — tipo exportado; testes e outros módulos reusam sem duplicar
export type ChunkResult = { content: string; score: number; source_document: string };
export async function buildPrompt(question: string, chunks: ChunkResult[]): Promise<PromptPayload> {
  ...
}
```

### AP-04 — Variável de ambiente acessada diretamente no ponto de uso

```typescript
// ❌ Anti-padrão — fail silencioso em runtime; ausência de type-safety
const endpoint = process.env.AZURE_OPENAI_ENDPOINT ?? '';
const client = new OpenAIClient(endpoint, new AzureKeyCredential(process.env.AZURE_OPENAI_KEY!));

// ✅ Correto — via config.ts com validação na startup
const config = loadConfig(); // lança ConfigError se variável ausente/inválida
const client = new OpenAIClient(config.AZURE_OPENAI_ENDPOINT, new AzureKeyCredential(config.AZURE_OPENAI_KEY));
```

### AP-05 — `strict: false` ou `// @ts-ignore` para "fazer compilar"

```typescript
// ❌ Anti-padrão — desativa proteções do compilador; erros escapam para runtime
// @ts-ignore
const result = riskyOperation();

// ✅ Correto — corrigir o tipo ou usar unknown + narrowing
const result: unknown = riskyOperation();
if (typeof result === 'string') { ... }
```

### AP-06 — Tipo `object` ou `{}` em vez de interface/type específico

```typescript
// ❌ Anti-padrão — tipo opaco; intellisense inútil; erros de propriedade não são capturados
function formatResponse(data: object): object { ... }

// ✅ Correto — tipos nominais; erros detectados em compile-time
function formatResponse(data: SearchResult): HttpResponseBody { ... }
```

---

## Checklist de Code Review

Antes de aprovar qualquer PR, verificar:

- [ ] Nenhum `any` no diff; `unknown` usado em boundaries externos
- [ ] Todos os schemas Zod estão exportados (para reuso nos testes)
- [ ] Funções públicas têm tipo de retorno explícito
- [ ] Imports usam aliases (`@/services`, `@/shared`) — não `../../..`
- [ ] `process.env` só aparece em `src/shared/config.ts`
- [ ] Named exports em todos os módulos exceto `handler.ts`
- [ ] `import type` onde só tipos são importados
- [ ] Nenhum `// @ts-ignore` ou `as any` no código novo

---

## Referências

- `tsconfig.json` — configuração de base (strict, paths, target)
- `src/functions/query/validator.ts` — exemplo canônico de schema Zod + discriminated union
- `src/functions/query/handler.ts` — exemplo canônico de entrypoint Azure Functions v4
- `tests/unit/validator.test.ts` — exemplo de reuso do schema exportado nos testes
- F-02 `error-handling.md` — hierarquia de erros (`AppError → SearchError, ValidationError`)
- F-04 `env-config.md` — padrão `loadConfig()` em detalhe
