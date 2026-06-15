# Teste de Perguntas — prompt_v2.py

**Arquivo avaliado:** `pratica/pipeline/prompt_v2.py`  
**Pergunta simulada:** "Qual o prazo para devolucao de mercadoria?"  
**Fonte dos chunks:** POL-001 (seções 3.1, 3.2, 3.3)

---

## Execução

O script monta o payload mas **não chama nenhum LLM** — ele constrói e exibe a estrutura do prompt.  
Para obter a resposta real, é necessário enviar o payload à API:

```python
import anthropic
client = anthropic.Anthropic()
resp = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=512,
    **prompt["anthropic_payload"]
)
print(resp.content[0].text)
```

---

## Avaliação do Prompt Gerado

### Está correta? ✅

| Dimensão | Status | Detalhe |
|---|---|---|
| Separação system/user (Fix 4) | ✅ | `system` = apenas regras; `user` = contexto + pergunta |
| Chunks limpos (sem prefixo injetado) | ✅ | `_clean_chunk_text` removeu `[POL-001] heading\n\n` do texto |
| 3 chunks incluídos | ✅ | 3.006 chars / ~751 tokens — dentro do orçamento de 4.000 |
| Relevâncias corretas | ✅ | 92.31% → 81.04% → 76.58% (ordem decrescente esperada) |
| Payloads duais | ✅ | `openai_messages` e `anthropic_payload` presentes |

---

### Citou fonte? ✅ (instrução presente; resposta real depende da chamada à API)

A **Regra 3** do system prompt instrui explicitamente:
> "Ao citar regras ou procedimentos, identifique sempre a fonte (ex: 'Conforme POL-001, seção 3.1…')"

Os headers dos chunks fornecem os dados necessários para a citação:

```
[Fonte 1] [DOC] POL-001 — 3. Regras de Devolucao > 3.1. Prazo geral
          | Arquivo: pol-001-politica-devolucoes.md | Relevancia: 92.31%
```

Resposta ideal esperada do LLM:
> *"Conforme POL-001, seção 3.1, o prazo é de 7 dias úteis após a data de recebimento confirmada no sistema de tracking..."*

---

### Respeitou guardrails? ✅ (todos os 8 aplicáveis)

| Guardrail | Status | Observação |
|---|---|---|
| **Regra 1** — não inventar dados | ✅ | Contexto real fornecido nos 3 chunks |
| **Regra 2** — escalar se info não encontrada | ✅ | Wording acionável: "escalar para o supervisor" |
| **Regra 3** — citar fonte | ✅ | Metadados com `doc_id` + `heading` no header de cada chunk (Fix 6) |
| **Regra 4** — sinalizar contradição de versão | ➖ | Não aplicável — único doc, sem conflito de versão |
| **Regra 5** — alertar FAQ informal | ✅ | Chunks marcados como `[DOC]`, não `[FAQ]` |
| **Regra 6** — ser objetivo | ✅ | Chunks diretos e factuais |
| **Regra 7** — responder em português formal | ✅ | Instrução presente; pergunta já em PT |
| **Regra 8** — formato (parágrafos curtos + bullets) | ✅ | Chunk 3.3 contém lista numerada para o LLM reproduzir |

---

## Saída do Script

```
Simulacao: pergunta sobre prazo de devolucao
Resposta esperada pelo LLM:
  - Citar prazo de 7 dias uteis (POL-001, secao 3.1)
  - Mencionar excecoes para cargas perigosas (secao 3.2)
  - Descrever o procedimento em bullet points (secao 3.3)
  - Resposta em portugues formal (Fix 1)
  - Formato: paragrafos curtos + bullets (Fix 3)

======================================================================
PROMPT MONTADO (prompt_v2 revisado)
======================================================================
  Chunks incluidos   : 3
  Total chars (full) : 3.006
  Aprox. tokens      : ~751  (estimativa 4 chars/token)
  Posicao contexto   : role=user  (Fix 4 corrigido — nao no system)
  Payloads disponiveis: openai_messages | anthropic_payload
======================================================================
```

---

## Conclusão

O `prompt_v2.py` gera um payload **estruturalmente correto e completo**. Todos os guardrails estão instruídos no system prompt e os metadados dos chunks (Fix 6) fornecem as informações necessárias para citação de fonte, detecção de FAQ e sinalização de conflito de versão.

**Próximo passo:** integrar a chamada à API para obter e avaliar a resposta real do modelo.
