# Code review — item 3.2 (revisão do desenvolvedor, antes do Claude)

Revisão do módulo `feedback-handler.ts` (gerado pelo Copilot, simulado no
enunciado) contra o resumo do AGENTS.md do projeto: *"TypeScript strict mode.
Zod para validação de input. pino para logging (nunca console.log). Nunca
logar dados pessoais (e-mail, nome). Imports estáticos no topo (nunca require
dinâmico)."*

## Problemas identificados

1. **`await request.json() as any` sem validação de schema**
   - Classificação: Violação do AGENTS.md (Zod obrigatório) + Bug potencial.
   - Risco: `queryId`, `rating`, `comment` podem vir ausentes ou com tipo
     errado (ex.: `rating` como string, `comment` gigante) e são gravados no
     Cosmos DB sem nenhuma checagem.

2. **`console.log('Feedback recebido:', ...)`**
   - Classificação: Violação do AGENTS.md (pino é obrigatório, `console.log`
     é proibido).

3. **`attendantEmail` incluído no objeto logado**
   - Classificação: Violação do AGENTS.md (nunca logar dado pessoal) +
     Problema de segurança.
   - Risco: e-mail do atendente fica exposto em Application Insights/log
     aggregator, com retenção e nível de acesso maiores do que o banco —
     risco de exposição indevida de PII (LGPD).

4. **`const { CosmosClient } = require('@azure/cosmos')` dentro da função**
   - Classificação: Violação do AGENTS.md (imports estáticos no topo, nunca
     `require` dinâmico).
   - Efeito colateral: perde a checagem de tipos do TS `strict` sobre o SDK
     do Cosmos.

5. **Nenhum `try/catch`**
   - Classificação: Bug potencial.
   - Risco: `request.json()` (body não é JSON válido) ou
     `container.items.create` (throttling, rede) podem lançar exceção não
     tratada, resultando em 500 genérico sem resposta padronizada.

6. **`process.env.COSMOS_CONNECTION_STRING` usado sem checar existência**
   - Classificação: Bug potencial.
   - Risco: se a variável não estiver configurada, o `CosmosClient` falha de
     forma pouco clara em runtime.

7. **`app.http('feedback', ...)` sem `authLevel` explícito**
   - Classificação: Bug potencial (menor, inconsistência de convenção — o
     `query/handler.ts` do mesmo repo define `authLevel: 'anonymous'` e
     `route` explicitamente).

## Observação

Esta lista foi construída lendo o código diretamente, sem consultar o Claude,
para depois comparar cobertura com uma segunda revisão independente (ver
`code-review-claude-3.2.md`).
