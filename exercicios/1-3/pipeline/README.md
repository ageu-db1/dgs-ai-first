# Pipeline de RAG — NovaTech

Pipeline mínimo de **Retrieval-Augmented Generation** implementado em Python
com ChromaDB (vector store local) e sentence-transformers (embeddings open-source).

---

## Estrutura

```
pipeline/
├── ingest.py          ← Etapa 1: lê documentos, chunka, gera embeddings, salva no ChromaDB
├── search.py          ← Etapa 2: busca semântica por similaridade cosine
├── prompt.py          ← Etapa 3: monta o prompt completo para o LLM
├── demo.py            ← Demo end-to-end com perguntas do mapa de cobertura (Anexo B)
├── requirements.txt   ← Dependências
└── chroma_db/         ← Criado automaticamente na ingestão (ignorar no git)
```

Os 5 documentos fonte ficam na pasta `pratica/` (um nível acima):
`POL-001-politica-devolucao.md`, `PROC-042-frete-especial-v1.md`,
`PROC-042-v2-frete-especial-revisado.md`, `SLA-2024-tabela-sla-clientes.md`,
`FAQ-atendimento.md`.

---

## Setup

```bash
# Instalar dependências (Python 3.9+)
pip install -r requirements.txt

# Etapa 1 — ingestão (executar uma vez; re-executar para re-indexar)
python ingest.py

# Etapa 2 — busca (standalone)
python search.py "Qual o prazo de devolução de mercadoria?"
python search.py "Como calcular frete para 600kg ao Norte?" --n 4

# Etapa 3 — prompt (exemplo standalone com chunks simulados)
python prompt.py

# Demo completo (busca + prompt para todas as perguntas de teste)
python demo.py
python demo.py "Qual o SLA do cliente Gold?"   # pergunta específica
python demo.py --n 3 --verbose                 # 3 chunks, exibe prompt completo
```

---

## Estratégia de Chunking

**Abordagem: Heading-Based Chunking** (divisão por headings markdown).

### Regras de divisão

| Heading | Ação |
|---------|------|
| `# Título` | Captura o nome do documento; **não gera chunk** |
| `## Seção` | Inicia novo chunk com `heading_path = "nome da seção"` |
| `### Subseção` | Inicia novo chunk com `heading_path = "seção > subseção"` |
| Texto sem heading | Descartado (metadados de versão no cabeçalho do documento) |

Seções com mais de **1.200 caracteres** são subdivididas por parágrafo (fallback).

### Justificativa

1. **Coerência semântica**: cada heading delimita uma unidade temática completa
   (uma regra, um procedimento, uma tabela). Chunking por tamanho fixo quebraria
   tabelas e listas numeradas no meio, eliminando contexto crítico.

2. **Alinhamento com o Anexo B**: os chunks de referência mapeiam 1-para-1 com
   as seções dos documentos:
   - `POL-001-A` → `## 3. Regras > ### 3.1. Prazo geral`
   - `PROC-042-B` → `## 2. Fórmula > ### 2.1. Multiplicadores regionais`
   - `FAQ-03` → `### Item 3 — Devolução de carga perigosa`

3. **Prefixo de contexto**: o título do heading é incluído no texto do chunk
   (`[DOC-ID] seção > subseção\n\n<conteúdo>`). O embedding representa
   **tema + conteúdo**, não apenas conteúdo, melhorando o recall.

4. **Metadados ricos**: cada chunk carrega `doc_id`, `heading` e `source` no
   ChromaDB, permitindo filtros por documento e rastreabilidade da fonte.

5. **Sem sobreposição (overlap)**: desnecessária nesta estratégia porque os
   chunks são unidades semânticas completas por definição, não fragmentos
   arbitrários que precisam de contexto extra das bordas.

### Exemplo de chunk gerado

```
[POL-001] 3. Regras de Devolução > 3.2. Exceções ao prazo geral

As seguintes categorias de carga NÃO são elegíveis para devolução pelo
processo padrão:

- Cargas perigosas classificadas nas classes 1 a 6 da ANTT...
- Cargas refrigeradas que tenham rompido a cadeia de frio...
- Cargas com lacre de segurança violado...

Para essas categorias, o cliente deve entrar em contato com o setor de
Gestão de Riscos (ramal 4500) para tratamento individual.
```

---

## Arquitetura do Pipeline

```
Documentos .md
      │
      ▼
  ingest.py
  ┌─────────────────────────────────────────────┐
  │ 1. Lê arquivo markdown                      │
  │ 2. split_into_chunks() → heading-based      │
  │ 3. SentenceTransformer.encode() → vetores   │
  │ 4. ChromaDB.collection.add() → persiste     │
  └─────────────────────────────────────────────┘
      │
      │  (chroma_db/ gravado em disco)
      │
      ▼
  search.py  ←── pergunta (string)
  ┌─────────────────────────────────────────────┐
  │ 1. SentenceTransformer.encode(pergunta)     │
  │ 2. ChromaDB.query() → HNSW cosine search   │
  │ 3. Converte distância → similaridade [0,1] │
  │ 4. Retorna lista de chunks + scores         │
  └─────────────────────────────────────────────┘
      │
      ▼
  prompt.py  ←── chunks + pergunta
  ┌─────────────────────────────────────────────┐
  │ System Prompt (instruções do assistente)    │
  │ + Contexto (chunks numerados com fonte)     │
  │ + Pergunta do atendente                     │
  │ → dict com "full" (texto) e "messages"     │
  │   (formato OpenAI Chat API)                 │
  └─────────────────────────────────────────────┘
      │
      ▼
   LLM (ex: GPT-4, Claude, Llama) → Resposta
```

---

## Modelo de Embedding

**`all-MiniLM-L6-v2`** (sentence-transformers)

- Tamanho: ~80 MB — rápido para download e inferência
- Dimensão do vetor: 384
- Linguagem: multilíngue (funciona bem com português)
- Licença: Apache 2.0

---

## Validação contra o Anexo B

Execute `python demo.py` para rodar as perguntas do mapa de cobertura do Anexo B
e verificar se os chunks corretos são recuperados:

| Pergunta | Chunks esperados |
|----------|-----------------|
| "Qual o prazo de devolução?" | POL-001 § 3.1, § 3.2 |
| "Posso devolver carga perigosa?" | POL-001 § 3.2, FAQ § Item 3 |
| "Qual o SLA do cliente Gold?" | SLA-2024 § Tabela de SLAs |
| "Multiplicador para o Sudeste?" | PROC-042-v2 § 2.1 (+ v1 como contradição) |
| "Frete para 600kg ao Norte?" | PROC-042-v2 § Fórmula, § Multiplicadores |
| "Carga danificada em trânsito?" | FAQ § Item 38 (sem doc formal) |
| "Frete para 300kg?" | *Nenhum chunk relevante* (gap documentado) |
