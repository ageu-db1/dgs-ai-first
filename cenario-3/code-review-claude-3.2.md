# Code review (Claude) — Exercício 3.2, passo 2

Segunda revisão do mesmo `feedback-handler.ts`, feita por um agente Claude
independente (general-purpose), sem acesso à revisão humana em
`code-review-item-3.2.md`. Objetivo: comparar cobertura entre as duas
revisões, não confirmar uma revisão em cima da outra.

## Problemas identificados pelo Claude

1. **`require` dinâmico do Cosmos SDK** — Violação do AGENTS.md. Quebra
   tipagem do TS strict e mascara erros de resolução de módulo em runtime.

2. **`console.log` para logging** — Violação do AGENTS.md. Não estruturado,
   não integra com pipeline de observabilidade.

3. **Log de `attendantEmail` em texto puro** — Violação do AGENTS.md +
   Problema de segurança. Logs têm retenção/acesso mais amplos que o banco;
   vazamento expõe PII sem controle.

4. **Ausência total de validação de input (sem Zod)** — Violação do
   AGENTS.md + Bug potencial. `rating: "abc"` ou `comment` de 5MB seriam
   gravados sem checagem, corrompendo dados de análise e gerando custo/erro
   de RU excedida no Cosmos.

5. **Cast `as any`** — Violação do AGENTS.md (espírito do strict mode) + Bug
   potencial. Desliga toda a checagem de tipos sobre `body`.

6. **Nenhum tratamento de erro (try/catch)** — Bug potencial. Cobre tanto
   JSON inválido quanto `COSMOS_CONNECTION_STRING` ausente/inválida quanto
   falha do Cosmos (429, container inexistente) — sem log estruturado nem
   resposta amigável.

7. **Endpoint sem `authLevel` explícito** — Problema de segurança. Se isso
   deixar o endpoint anônimo, qualquer um pode enviar feedback falso em nome
   de qualquer `attendantEmail` (spoofing), poluindo métricas.

8. **Falta de idempotência no documento gravado** — Bug potencial. Sem `id`
   determinístico (ex.: baseado em `queryId`), um retry automático do Azure
   Functions pode duplicar o mesmo feedback no Cosmos.

9. **`CosmosClient` instanciado a cada requisição** — Bug potencial
   (eficiência/escalabilidade). Deveria ser uma instância reutilizada fora do
   handler; sob carga, recriar conexões a cada chamada degrada performance.

## Comparação com a revisão humana (`code-review-item-3.2.md`)

| Problema | Revisão humana | Claude |
|---|---|---|
| `as any` sem Zod | Sim (1 item combinado) | Sim (separado em 2 itens: falta de Zod e cast `as any`) |
| `console.log` em vez de pino | Sim | Sim |
| `attendantEmail` logado (PII) | Sim | Sim |
| `require` dinâmico | Sim | Sim |
| Falta de `try/catch` | Sim | Sim |
| `COSMOS_CONNECTION_STRING` sem checagem | Sim (item separado) | Sim (mencionado dentro do item de try/catch, não separado) |
| `authLevel` ausente | Sim, mas como "bug menor" | Sim, mas como **problema de segurança** (spoofing de feedback) |
| Falta de idempotência (retry duplica documento) | **Não identificado** | Sim |
| `CosmosClient` recriado a cada request | **Não identificado** | Sim |

### Diferenças relevantes

- **Cobertura:** o Claude encontrou 2 problemas que a revisão humana não
  viu — idempotência em retries e reinstanciação do client a cada chamada.
  Ambos são reais e relevantes para um endpoint que grava em banco.
- **Severidade do `authLevel`:** a revisão humana tratou como inconsistência
  menor de convenção; o Claude argumentou um cenário de abuso concreto
  (spoofing de feedback por falta de autenticação), o que muda a
  classificação de "bug potencial" para "problema de segurança". Esse
  cenário é plausível e vale adotar a classificação do Claude.
- **Granularidade:** o Claude separou "falta de Zod" de "cast `as any`" como
  dois problemas; a revisão humana tratou como uma coisa só — são a mesma
  causa raiz (nenhuma validação de schema), então a divisão do Claude é mais
  didática mas não muda a correção a aplicar.
- **Nenhum problema "inventado":** todos os itens do Claude são reais e
  verificáveis no código — não há alucinação de problema inexistente.
