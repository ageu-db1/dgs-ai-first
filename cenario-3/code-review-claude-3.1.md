# Code review (Claude) — Exercício 3.1, passo 3

Revisão do módulo gerado pelo Copilot (`cenario-3/structured-output-schema.ts` +
`src/services/response-validator.ts`). Havia um review anterior
(`code-review-item-3.1.md`) cobrindo "schema aceita extras" e "regex frágil" — este
review parte do código **real** e verifica se essas correções realmente se sustentam
sob variação de texto. Os dois problemas abaixo foram confirmados executando o
código (não apenas lidos), corrigidos em `src/services/response-validator.ts`, e
cobertos por testes de regressão novos em `tests/unit/response-validator.test.ts`.

## Problema 1 — o guardrail não dispara para sinônimos/ordem não-adjacente

**Onde:** `mentionsDangerousGoodsReturn` (antes: `/\bcargas?\s+perigosas?\b/`).

O regex só reconhecia a sequência literal "carga(s) perigosa(s)", com as duas
palavras adjacentes. Isso faz o guardrail **nem ativar** — nem bloquear, nem logar —
para frases plausíveis do domínio:

```
"Materiais perigosos podem ser devolvidos normalmente em ate 7 dias."
"Esta carga, que e classificada como perigosa, pode ser devolvida normalmente."
```

Confirmado rodando a lógica isolada: `mentionsDangerousGoodsReturn` retornava
`false` para ambos, ou seja, uma resposta que afirma incorretamente que carga
perigosa pode ser devolvida passava pelo validador sem nenhum log de rejeição.

**Correção aplicada:** o termo "carga" e o adjetivo "perigosa" agora são detectados
por regexes separados (`DANGEROUS_GOODS_NOUN` = `carga(s)|material(is)|produto(s)|
mercadoria(s)`, `DANGEROUS_GOODS_ADJECTIVE` = `perigos[ao]s?`), aceitos em qualquer
ordem dentro de uma janela de até 30 caracteres. Isso cobre sinônimos comuns e frases
onde o adjetivo não vem colado ao substantivo.

**Teste de regressão:** `rejects affirmative answers that use the "materiais
perigosos" synonym` e `rejects affirmative answers where the cargo noun and
"perigosa" are not adjacent`.

## Problema 2 — a checagem de negativa é enganada por um "não" não relacionado

**Onde:** `hasRequiredNegativeStatement` (antes: buscava `nao` seguido de uma
palavra-chave em até 40 caracteres, na resposta **inteira**).

A busca por proximidade não tem noção de frase. Um "não" em qualquer parte do
texto — mesmo sem relação com a devolução — satisfazia a checagem e liberava a
resposta:

```
"O produto nao possui avaria aparente. Carga perigosa pode ser devolvida em
ate 5 dias uteis mediante autorizacao do setor."
```

Aqui o "não" pertence a "não possui avaria", mas caía dentro da janela de 40
caracteres antes de "pode" (~37 caracteres depois) e era contado como a negativa
exigida pela POL-001. Resultado real observado: a resposta — que efetivamente
afirma que a devolução é permitida — **não era bloqueada**.

**Correção aplicada:** o texto normalizado é dividido em cláusulas (por `. ! ? ;`)
e a checagem de afirmação/negativa passa a rodar **só na cláusula que menciona
carga perigosa + devolução**, em vez do texto inteiro. As referências de exceção
("gestão de riscos", "ramal 4500") continuam sendo buscadas no texto completo,
porque é razoável que apareçam em uma frase separada de instrução ao atendente.

**Teste de regressão:** `rejects an affirmative answer even when an unrelated
"nao" appears earlier in the text`, e um caso de controle para garantir que a
mudança não gera falso positivo: `accepts a compliant answer where the negative
is in the same clause as a non-adjacent mention`.

## O que já estava correto (não mexi)

- `.strict()` no schema Zod: extras são de fato rejeitados (`tests/unit/
  structured-output-schema.test.ts`, teste "rejects extra fields").
- Guardrail 1 (`source_document` ausente): já bloqueia de verdade via
  `getSchemaFailureReason`, não apenas loga.
- Fallback (`SAFE_RESPONSE`) e log da razão de rejeição antes de retornar: mantidos.

## Resultado

`npx vitest run` — 19/19 testes passando (3 arquivos), incluindo os 4 testes novos
de regressão para os dois problemas acima.

## Observação para o Tech Lead

Ainda é detecção baseada em regex/heurística de proximidade, não NLU — para
variações mais distantes de redação (ex: parafraseando a exceção sem usar nenhum
dos termos-gatilho) o guardrail pode continuar cego. O harness deveria tratar isso
como uma segunda camada (código determinístico) complementando o prompt, não como
garantia absoluta — consistente com o objetivo do exercício de separar
"probabilístico" (prompt) de "determinístico" (código), mas o código determinístico
também tem cobertura limitada e deve ser revisado sempre que novas variações forem
observadas em produção.
