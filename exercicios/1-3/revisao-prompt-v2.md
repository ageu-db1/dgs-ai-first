# Revisão e Ajustes — `prompt_v2.py`

**Arquivo:** `pratica/pipeline/prompt_v2.py`
**Data:** 2026-06-14
**Contexto:** Pipeline de RAG mínimo para os documentos internos da NovaTech

---

## 1. Problemas identificados (revisão técnica)

A revisão do `prompt_v2.py` (versão intermediária) identificou **2 problemas bloqueantes** e **5 não-bloqueantes**, todos corrigidos na versão final descrita neste documento.

### 1.1 Problemas bloqueantes

| # | Problema | Impacto |
|---|----------|---------|
| B1 | Contexto (chunks recuperados) colocado na `role=system` | Chunks não-confiáveis recebiam prioridade de instrução equivalente às regras de comportamento; formato não portável para a API Anthropic/Claude nativa |
| B2 | `break` ao encontrar chunk maior que o orçamento | Se o primeiro chunk já excedesse `max_context_chars`, o loop encerrava sem incluir nenhum chunk — retornando "nenhum documento relevante" mesmo existindo chunks menores úteis |

### 1.2 Problemas não-bloqueantes

| # | Problema | Impacto |
|---|----------|---------|
| N1 | Regra 2 usava "base de conhecimento disponível" | Superestimava o escopo — o retriever retorna apenas os N chunks mais próximos, não a base inteira |
| N2 | Header dos chunks sem metadados de fonte/tipo | Regras 4 (contradição de versão) e 5 (FAQ vs doc formal) não podiam ser aplicadas sem `source` e indicação de tipo |
| N3 | `clean_text` frágil a variações de whitespace | Comparação literal `text.startswith(prefix)` falha em variações de espaço ou encoding |
| N4 | Campo `"system"` no retorno misturava regras + contexto | Enganoso para consumidores da função: `system` deveria conter apenas as regras |
| N5 | Sem validação de tipos na entrada | Tipos inesperados em `score`, `text` ou `question` causavam erros silenciosos em runtime |

---

## 2. Fixes aplicados

### Fix 1 — Guardrail de idioma *(crítico)*

**Antes:** sem instrução de idioma no system prompt.

**Depois:** Regra 7 adicionada ao `SYSTEM_PROMPT`:

```
7. Responda sempre em português formal e acessível, independentemente
   do idioma em que a pergunta foi feita.
```

---

### Fix 2 — Escalada mais acionável + wording mais preciso

**Antes (Regra 2):**
```
"Não encontrei essa informação na base de conhecimento disponível.
 Recomendo consultar diretamente a equipe responsável."
```

**Depois:**
```
"Não encontrei essa informação nos documentos recuperados para esta
 consulta. Recomendo escalar para o supervisor ou a equipe responsável
 antes de responder ao cliente."
```

**Justificativa:** "base de conhecimento disponível" superestima o escopo — o retriever consulta apenas os N chunks semanticamente mais próximos, não a base inteira. O wording correto é "documentos recuperados para esta consulta".

---

### Fix 3 — Formato de resposta definido

**Antes:** sem definição de estrutura de resposta — formato variava por query.

**Depois:** Regra 8 adicionada:

```
8. Formato de resposta: use parágrafos curtos (máximo 3 linhas cada).
   Para listas de passos ou critérios múltiplos, use bullet points ou
   numeração. Não use jargão técnico desnecessário.
```

---

### Fix 4 — Separação context/user corrigida *(bloqueante)*

Este foi o fix mais complexo. A versão intermediária havia movido o contexto para `role=system`, o que criava dois problemas:

1. Chunks recuperados são conteúdo não-confiável — elevá-los ao `system` lhes dava a mesma prioridade das instruções de comportamento.
2. A API Anthropic/Claude nativa usa `system` como parâmetro de topo (fora de `messages`), não como uma role dentro do array.

**Evolução da estrutura:**

```python
# v1 — contexto colapsado junto com a pergunta (problema original)
messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user",   "content": f"{context}\n\n{pergunta}"},
]

# versão intermediária — contexto no system (INCORRETO)
messages = [
    {"role": "system", "content": SYSTEM_PROMPT + contexto},
    {"role": "user",   "content": pergunta},
]

# v2 final — system com apenas regras; contexto na role=user (CORRETO)
openai_messages = [
    {"role": "system", "content": SYSTEM_PROMPT},          # só regras
    {"role": "user",   "content": contexto + pergunta},    # referência
]
anthropic_payload = {
    "system": SYSTEM_PROMPT,                               # parâmetro de topo
    "messages": [{"role": "user", "content": contexto + pergunta}],
}
```

O retorno da função agora expõe ambos os payloads:
- `openai_messages` → OpenAI Chat Completions API
- `anthropic_payload` → Anthropic Messages API

---

### Fix 5 — `break` substituído por `continue` com truncamento *(bloqueante)*

**Antes:**
```python
if total_chars + len(block) > max_context_chars:
    break   # descartava TODOS os chunks restantes
```

**Depois:**
```python
chars_restantes = max_context_chars - total_chars
if len(block) > chars_restantes:
    if not context_blocks:
        # Nenhum chunk incluído ainda: trunca para não retornar vazio
        block = block[:chars_restantes]
    else:
        # Já há chunks; ignora este e avalia os próximos
        continue
```

**Comportamento resultante:**

| Situação | Antes | Depois |
|----------|-------|--------|
| Primeiro chunk já excede o orçamento | Retorna contexto vazio | Trunca e inclui |
| Chunk intermediário excede | Para; ignora todos os seguintes | Ignora este, continua avaliando |
| Orçamento esgotado após N chunks | Parava corretamente | Para corretamente |

---

### Fix 6 — Metadados de fonte no header de cada chunk

**Antes:**
```
[Fonte 1] [POL-001] 3. Regras de Devolucao > 3.1. Prazo geral | Relevancia: 92.31%
```

**Depois:**
```
[Fonte 1] [DOC] POL-001 — 3. Regras de Devolucao > 3.1. Prazo geral | Arquivo: pol-001-politica-devolucoes.md | Relevancia: 92.31%
```

Campos adicionados:
- **`[DOC]` / `[FAQ]`** — tipo de documento (detectado pelo nome do arquivo)
- **`Arquivo:`** — nome do arquivo fonte

**Por que importa:** as Regras 4 e 5 do system prompt pedem ao modelo que identifique contradições de versão e sinalize informações oriundas de FAQ. Sem esses metadados no contexto, o modelo não tem base para aplicar essas regras.

---

### Fix 7 — Validação de tipos na entrada

**Adicionado:**
```python
if not isinstance(question, str):
    question = str(question)
if not isinstance(chunks, list):
    chunks = list(chunks) if chunks else []

# Por chunk:
score = float(chunk.get("score", 0.0))   # evita TypeError em format
text  = str(chunk.get("text", ""))
```

Também foi extraída a função `_clean_chunk_text()` que usa múltiplos candidatos de prefixo antes de fazer a remoção — mais robusta que a comparação literal anterior.

---

## 3. Estrutura final do retorno

```python
{
    "system_rules":      str,   # SYSTEM_PROMPT puro (somente regras)
    "rendered_context":  str,   # bloco de contexto formatado
    "user_message":      str,   # contexto + pergunta (vai na role=user)
    "full":              str,   # texto plano completo (system + user)
    "openai_messages":   list,  # payload OpenAI Chat Completions API
    "anthropic_payload": dict,  # payload Anthropic Messages API
    "chunks_included":   int,   # número de chunks efetivamente incluídos
}
```

**Antes (versão intermediária):**
```python
{
    "system":   str,   # regras + contexto misturados (enganoso)
    "context":  str,
    "user":     str,   # só a pergunta
    "full":     str,
    "messages": list,  # apenas formato OpenAI
}
```

---

## 4. Exemplo de execução

Pergunta: *"Qual o prazo para devolução de mercadoria?"*
Chunks recuperados: 3 chunks de `POL-001` (scores: 92%, 81%, 76%)

```
SYSTEM PROMPT (somente regras — sem contexto embutido)
  Você é o Assistente Virtual de Atendimento da NovaTech...
  [Regras 1-8]

CONTEXTO (role=user, delimitado como referência)
  ## Documentos recuperados para esta consulta

  [Fonte 1] [DOC] POL-001 — 3. Regras de Devolucao > 3.1. Prazo geral
  | Arquivo: pol-001-politica-devolucoes.md | Relevancia: 92.31%
  O cliente pode solicitar a devolucao de mercadorias em ate 7 (sete)...

  [Fonte 2] [DOC] POL-001 — 3.2. Excecoes ao prazo geral | Relevancia: 81.04%
  ...

  [Fonte 3] [DOC] POL-001 — 3.3. Procedimento de devolucao | Relevancia: 76.58%
  ...

Pergunta do atendente: Qual o prazo para devolucao de mercadoria?

  Chunks incluidos   : 3
  Total chars (full) : 3.006
  Aprox. tokens      : ~751  (estimativa 4 chars/token)
  Posicao contexto   : role=user  (Fix 4 corrigido — nao no system)
  Payloads disponiveis: openai_messages | anthropic_payload
```

---

## 5. Resumo das chaves do retorno por provider

| Provider | Campo a usar | Formato |
|----------|-------------|---------|
| **OpenAI** (GPT-4, etc.) | `resultado["openai_messages"]` | `list[dict]` com `role=system` + `role=user` |
| **Anthropic** (Claude) | `resultado["anthropic_payload"]` | `{"system": str, "messages": list}` |
| **Texto plano** (qualquer LLM via prompt único) | `resultado["full"]` | `str` com system + user concatenados |
