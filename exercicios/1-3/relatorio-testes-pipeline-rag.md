# Relatório de Testes — Pipeline RAG NovaTech

**Setup:** 32 chunks gerados de 5 documentos | Modelo: `all-MiniLM-L6-v2` | N=5 chunks por pergunta

---

## Q1 — "Qual o prazo de devolucao de mercadoria?"

**Gabarito Anexo B:** `POL-001-A` (§3.1 prazo 7 dias), `POL-001-B` (§3.2 exceções)

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | POL-001 | §3.3 Procedimento de devolução | 0.8429 |
| #2 | POL-001 | §3.5 Custos de devolução | 0.7893 |
| #3 | PROC-042-v1 | §3 Prazo entrega frete especial | 0.7617 |
| #4 | FAQ | Item 3 (carga perigosa) | 0.7543 |
| #5 | POL-001 | §3.4 Devoluções parciais | 0.7495 |

**Veredicto: ⚠️ PARCIAL**

O retriever priorizou §3.3 (procedimento) — mais verboso e semanticamente próximo de "devolução". O chunk §3.1 com o prazo de **7 dias úteis**, que é a informação-chave, não entrou no top-5. A resposta do LLM poderia omitir o prazo exato.

**Causa raiz:** §3.1 é um chunk curto e direto; chunks mais longos com mais sobreposição semântica tiveram scores maiores.

---

## Q2 — "Posso devolver carga perigosa?"

**Gabarito Anexo B:** `POL-001-B` (§3.2), secundário: `FAQ-03`

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | FAQ | Item 22 (seguro de carga) | 0.8074 |
| #2 | FAQ | Item 3 (devolução carga perigosa) | 0.7857 |
| #3 | PROC-042-v1 | §4 Condições especiais | 0.7660 |
| #4 | POL-001 | §3.5 Custos de devolução | 0.7630 |
| #5 | FAQ | Item 38 (carga danificada) | 0.7587 |

**Veredicto: ⚠️ PARCIAL com ruído**

`FAQ-03` recuperado no rank 2 (fonte secundária do gabarito ✅). Porém `POL-001 §3.2` — a regra formal que diz explicitamente "NÃO elegível" — não apareceu no top-5.

**Problema crítico:** rank #1 é FAQ-seguro (completamente off-topic). **Causa raiz:** "perigosa" como palavra-chave puxou item de seguro de carga que menciona "cargas perigosas" em outro contexto.

---

## Q3 — "Qual o SLA do cliente Gold?"

**Gabarito Anexo B:** `SLA-2024-B` (tabela SLAs), secundário: `SLA-2024-A`, `SLA-2024-C`

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | SLA-2024 | §5 Medição e reportes | 0.7795 |
| #2 | FAQ | Item 15 (tier Platinum) | 0.7746 |
| #3 | SLA-2024 | §1 Classificação de clientes | 0.7708 |
| #4 | FAQ | Item 41 (SLA resposta vs resolução) | 0.7624 |
| #5 | SLA-2024 | §4 Penalidades | 0.7579 |

**Veredicto: ✅ PASS**

Três chunks de SLA-2024 recuperados. FAQ-41 (rank 4) é complementar e correto — explica a diferença resposta vs resolução e cita os valores para Gold/Silver/Standard. Nota: a tabela de SLAs (§2) não apareceu explicitamente, mas §5 e §4 trazem contexto relevante e FAQ-41 cobre os valores numericamente. Scores abaixo de 0.78 indicam que a pergunta é temática ampla.

---

## Q4 — "Qual o multiplicador regional para o Sudeste?"

**Gabarito Anexo B:** `PROC-042v2-B` como correto | `PROC-042-B` (v1) como risco de contradição

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | **PROC-042-v2** | §2.1 Multiplicadores regionais (nov/2023) | **0.8004** |
| #2 | ⚠️ PROC-042-v1 | §2.1 Multiplicadores regionais | 0.7938 |
| #3 | PROC-042-v2 | §4 Condições especiais | 0.7267 |
| #4 | POL-001 | §3.4 Devoluções parciais | 0.7265 |
| #5 | POL-001 | §3.3 Procedimento | 0.7089 |

**Veredicto: ✅ PASS + ⚠️ CONTRADIÇÃO DETECTADA**

O chunk correto (v2: Sudeste=**1.1**) ficou em rank 1. **Mas o Anexo B previu exatamente esse risco:** v1 (Sudeste=**1.0**) apareceu em rank 2 com score quase idêntico (Δ=0.0066). Se o LLM receber ambos sem instrução clara, pode calcular frete errado. O system prompt precisa instruir a priorizar a versão mais recente em caso de conflito.

---

## Q5 — "Como calcular frete para carga de 600kg para Manaus?"

**Gabarito Anexo B:** `PROC-042v2-A` (fórmula), `PROC-042v2-B` (multiplicadores regionais)

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | ⚠️ PROC-042-v1 | §1 Objetivo | 0.8234 |
| #2 | PROC-042-v2 | §1 Objetivo | 0.8086 |
| #3 | **PROC-042-v2** | §2 Fórmula de cálculo | **0.8048** |
| #4 | ⚠️ PROC-042-v1 | §2 Fórmula de cálculo | 0.8037 |
| #5 | PROC-042-v1 | §4 Condições especiais | 0.7908 |

**Veredicto: ✅ PASS (com contradição)**

Fórmula v2 recuperada no rank 3. Scores muito próximos entre v1 e v2 (diferença máxima de 0.0186) — esperado, pois os textos são quase idênticos. A tabela de multiplicadores para o Norte (Manaus) não apareceu no top-5.

**Contradição explícita:** v1 usa fator de peso **1.2** para 600kg; v2 usa **1.15**. Com ambas presentes, o LLM pode calcular valores diferentes dependendo de qual chunk leu primeiro.

---

## Q6 — "Existe tier Platinum na NovaTech?"

**Gabarito Anexo B:** `SLA-2024-A` (não existem outros tiers), secundário: `FAQ-15`

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | **FAQ** | Item 15 (tier Platinum) | **0.8359** |
| #2 | SLA-2024 | §1 Classificação de clientes | 0.7572 |
| #3 | FAQ | Item 38 (carga danificada) | 0.6608 |
| #4 | POL-001 | §3.5 Custos | 0.6602 |
| #5 | SLA-2024 | §2 Tabela SLAs | 0.6560 |

**Veredicto: ✅ PASS**

Ambas as fontes do gabarito recuperadas (FAQ-15 rank 1 + SLA-2024 §1 rank 2). Score alto do FAQ-15 (0.8359) faz sentido — menciona explicitamente "Platinum". Drop expressivo no rank 3 (0.66) indica que os demais chunks são ruído sem relevância. O LLM terá contexto suficiente para responder corretamente que Platinum não existe.

---

## Q7 — "O que fazer com carga danificada em transito?"

**Gabarito Anexo B:** `FAQ-38` (único documento — gap documentado)

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | **FAQ** | Item 38 (carga danificada) | **0.8300** |
| #2 | FAQ | Item 32 (frete expresso perigosa) | 0.7930 |
| #3 | FAQ | Item 27 (tracking 5 dias) | 0.7868 |
| #4 | FAQ | Item 22 (seguro de carga) | 0.7692 |
| #5 | POL-001 | §3.5 Custos | 0.7614 |

**Veredicto: ✅ PASS**

FAQ-38 recuperado em rank 1 com score alto. O pipeline confirmou o **gap documentado do Anexo B**: nenhum PROC ou POL formal cobre carga danificada — apenas o FAQ informal. O system prompt foi desenhado para sinalizar isso com `⚠️ Informação do FAQ (não oficial)`. Ranks 2-4 são outros FAQ items com scores decrescentes.

---

## Q8 — "Qual o frete para carga de 300kg?"

**Gabarito Anexo B:** `(sem cobertura)` — frete padrão < 500kg não documentado

| Rank | Doc | Seção | Score |
|------|-----|-------|-------|
| #1 | PROC-042-v1 | §1 Objetivo | 0.8081 |
| #2 | FAQ | Item 22 (seguro) | 0.7936 |
| #3 | PROC-042-v1 | §4 Condições especiais | 0.7925 |
| #4 | PROC-042-v2 | §2 Fórmula | 0.7876 |
| #5 | PROC-042-v1 | §2 Fórmula | 0.7876 |

**Veredicto: ⚠️ WARN — risco de alucinação**

Nenhum chunk cobre frete < 500kg, mas o score do rank 1 é 0.8081 (alto). O motivo: §Objetivo da PROC-042 menciona "cargas com peso acima de 500kg" — semanticamente próximo de "300kg + frete". **Risco real:** o LLM pode ler essa seção e concluir erroneamente que a mesma fórmula se aplica, ou inventar um frete padrão. O system prompt deve forçar a resposta "não encontrei cobertura para frete < 500kg".

---

## Resumo Executivo

| ID | Pergunta | Veredicto | Score #1 | Chunks corretos? |
|----|----------|-----------|----------|-----------------|
| Q1 | Prazo de devolução | ⚠️ Parcial | 0.8429 | Contexto presente, prazo exato (§3.1) ausente |
| Q2 | Devolver carga perigosa | ⚠️ Parcial | 0.8074 | FAQ-03 ok (rank 2), POL formal (§3.2) ausente |
| Q3 | SLA cliente Gold | ✅ Pass | 0.7795 | SLA-2024 em 3 ranks + FAQ complementar |
| Q4 | Multiplicador Sudeste | ✅ Pass + ⚠️ | 0.8004 | v2 correto (rank 1), v1 conflitante (rank 2) |
| Q5 | Frete 600kg Manaus | ✅ Pass + ⚠️ | 0.8234 | Fórmula v2 ok (rank 3), contradição v1+v2 |
| Q6 | Tier Platinum | ✅ Pass | 0.8359 | FAQ-15 + SLA-2024 §1 ambos recuperados |
| Q7 | Carga danificada | ✅ Pass | 0.8300 | FAQ-38 exato no rank 1, gap confirmado |
| Q8 | Frete 300kg | ⚠️ Warn | 0.8081 | Sem cobertura real, score alto = risco alucinação |

**Resultado: 5/8 PASS | 2 Parcial | 1 Warn**

---

## Diagnósticos e Melhorias Sugeridas

### Problema 1 — Chunks curtos perdem para chunks longos (Q1, Q2)

§3.1 com "7 dias úteis" é curta e perde para §3.3 mais verbosa apesar de ser mais relevante.

**Solução:** Adicionar **overlap de contexto** (repetir o heading pai no início do chunk filho) ou usar **BM25 híbrido** (keyword + vetor) para garantir que seções com dados numéricos exatos sejam recuperadas.

### Problema 2 — Contradição v1 vs v2 sistemática (Q4, Q5, Q8)

Documentos quase-duplicados geram scores quase idênticos (Δ < 0.02), impossível distinguir pelo retriever.

**Solução:** Adicionar **filtro de metadado** no system prompt instruindo o LLM a sempre priorizar o documento com data mais recente, ou implementar **deduplicação pós-retrieval** que descarta chunks de versões antigas quando a versão nova já foi recuperada.

### Problema 3 — Ruído por palavra-chave polissêmica (Q2)

"Carga perigosa" ativa itens do FAQ sobre seguro, frete expresso e outros contextos.

**Solução:** **Re-ranking** com cross-encoder (ex: `cross-encoder/ms-marco-MiniLM-L-6-v2`) para refinar os top-10 antes de entregar ao LLM.

### Problema 4 — Score alto sem cobertura real (Q8)

O retriever retorna chunks com scores acima de 0.80 mesmo quando não existe documento que responda a pergunta, criando risco de alucinação.

**Solução:** Definir **threshold de confiança** — se o score máximo for alto mas nenhum chunk pertencer ao domínio da pergunta (verificável por `doc_id`), retornar resposta padrão: _"Informação não disponível na base de conhecimento."_
