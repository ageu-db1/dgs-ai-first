# Revisão Crítica — Código Gerado pelo Copilot

> **Exercício 2.2 — Implementação de spec com Spec Driven Development**  
> Tasks implementadas: QE-001 (handler + rota) e QE-002 (validação Zod)  
> Arquivos revisados: `src/functions/query/handler.ts`, `src/functions/query/validator.ts`

---

## Problema 1 — `authLevel: 'anonymous'` sem justificativa

**Arquivo:** `src/functions/query/handler.ts`, linha 37  
**Severidade:** 🔴 Alta — Segurança

### Código gerado

```typescript
app.http('query', {
  methods: ['POST'],
  authLevel: 'anonymous', // qualquer request externo passa sem autenticação
  route: 'query',
  handler: queryHandler,
});
```

### Por que é um problema

O NovaTech Assistant é uma ferramenta **interna** usada por atendentes. `anonymous` significa que o endpoint aceita chamadas de qualquer origem sem nenhuma chave de autenticação — um agente externo poderia fazer milhares de chamadas consumindo tokens do Azure OpenAI sem controle.

### Ajuste proposto

```typescript
app.http('query', {
  methods: ['POST'],
  authLevel: 'function', // mínimo aceitável; idealmente AAD/EasyAuth com Managed Identity
  route: 'query',
  handler: queryHandler,
});
```

---

## Problema 2 — `ZodIssue[]` interno exposto diretamente na resposta HTTP

**Arquivo:** `src/functions/query/validator.ts`, linhas 12–15  
**Severidade:** 🟡 Média — Contrato de API / Vazamento de informação

### Código gerado

```typescript
export type ValidationFailure = {
  error: 'VALIDATION_ERROR';
  details: z.ZodIssue[]; // tipo interno do Zod vaza para o contrato da API
};
```

### Por que é um problema

`ZodIssue` é um tipo interno com campos como `code`, `unionErrors`, `received`, `expected` que variam entre versões do Zod. Isso cria dois problemas concretos:

1. **Contrato instável** — um upgrade de `zod@3.x` para `3.y` pode mudar o shape dos objetos que chegam ao cliente sem que o time perceba.
2. **Vazamento de informação** — campos como `received` devolvem o valor recebido no request, podendo expor dados inesperados nos logs ou em respostas de erro.

### Ajuste proposto

Definir um tipo próprio e mapear `ZodIssue` para ele antes de serializar:

```typescript
// src/shared/types.ts
export type FieldError = { field: string; message: string };

export type ValidationFailure = {
  error: 'VALIDATION_ERROR';
  details: FieldError[];
};

// src/functions/query/validator.ts
function toFieldErrors(issues: z.ZodIssue[]): FieldError[] {
  return issues.map(issue => ({
    field: issue.path.join('.') || 'root',
    message: issue.message,
  }));
}

return {
  success: false,
  failure: {
    error: 'VALIDATION_ERROR',
    details: toFieldErrors(result.error.issues),
  },
};
```

---

## Problema 3 — `context.log` cria tech debt contra o plano de pino (QE-009)

**Arquivo:** `src/functions/query/handler.ts`, linha 28  
**Severidade:** 🟡 Média — Tech debt / Arquitetura

### Código gerado

```typescript
context.log(`Query received, length=${question.length}`);
```

### Por que é um problema

O `plan.md` é explícito: _"Structured logging com pino"_. O `context.log` do Azure Functions:

- não gera JSON estruturado (apenas string)
- não suporta `requestId` propagado por request
- não tem níveis (`debug`, `info`, `warn`, `error`) consistentes com pino

Se outros desenvolvedores usarem o handler como referência antes de QE-009 ser implementada, `context.log` se espalhará pelo código e a migração para pino exigirá busca e substituição em múltiplos arquivos.

### Ajuste proposto

Sem log no stub, ou com interface de logger noop que será substituída em QE-009:

```typescript
// handler.ts — sem context.log no stub
// o log estruturado será adicionado em QE-009 via src/shared/logger.ts (pino)

// Pipeline stub — logging será adicionado em QE-009
const { question } = validation.data;
```

---

## Problema 4 — `local.settings.json` sem `.gitignore` pode ser commitado com segredos

**Arquivo:** `local.settings.json` (raiz do projeto)  
**Severidade:** 🔴 Alta — Segurança

### Código gerado

```json
{
  "Values": {
    "AZURE_OPENAI_API_KEY": "",
    "AZURE_SEARCH_API_KEY": ""
  }
}
```

### Por que é um problema

Não existe `.gitignore` no repositório. O arquivo `local.settings.json` é gerado pelo Azure Functions core tools com convenção de ser excluído do git — mas sem o `.gitignore` correto, um `git add .` inadvertido expõe chaves de API no histórico do repositório. Segredos commitados no git são difíceis de remover com segurança e exigem rotação imediata das chaves.

### Ajuste proposto

Criar `.gitignore` na raiz:

```
node_modules/
dist/
local.settings.json
.env
*.env.local
```

---

## Resumo

| # | Arquivo | Severidade | Tipo | Bloqueante para merge? |
|---|---------|:----------:|------|:---:|
| 1 | `handler.ts` — `authLevel: 'anonymous'` | 🔴 Alta | Segurança | Sim |
| 2 | `validator.ts` — `ZodIssue[]` no response | 🟡 Média | Contrato de API | Sim |
| 3 | `handler.ts` — `context.log` vs pino | 🟡 Média | Tech debt | Sim |
| 4 | `local.settings.json` sem `.gitignore` | 🔴 Alta | Segurança | Sim |

Os problemas **1 e 4** são bloqueantes por risco de segurança imediato.  
Os problemas **2 e 3** não são questões de estilo — são decisões de design com consequências concretas em produção e devem ser resolvidas antes do merge.
