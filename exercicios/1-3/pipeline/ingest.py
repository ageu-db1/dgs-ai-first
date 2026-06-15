"""
Pipeline de RAG — Etapa 1: Ingestão
====================================
Lê os documentos da NovaTech, divide em chunks, gera embeddings com
sentence-transformers e armazena no ChromaDB local.

Uso:
    python ingest.py

Pré-requisitos:
    pip install -r requirements.txt
"""

import os
import re
import chromadb
from sentence_transformers import SentenceTransformer

# -- Configuração --------------------------------------------------------------

DOCS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

DOCS = [
    ("POL-001-politica-devolucao.md",         "POL-001"),
    ("PROC-042-frete-especial-v1.md",          "PROC-042-v1"),
    ("PROC-042-v2-frete-especial-revisado.md", "PROC-042-v2"),
    ("SLA-2024-tabela-sla-clientes.md",        "SLA-2024"),
    ("FAQ-atendimento.md",                     "FAQ"),
]

CHROMA_PATH    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_db")
COLLECTION     = "novatech_docs"
MODEL_NAME     = "all-MiniLM-L6-v2"
MAX_CHUNK_CHARS = 1200   # fallback para seções excepcionalmente longas


# -- Estratégia de Chunking ----------------------------------------------------
#
# Abordagem: Heading-Based Chunking (divisão por headings markdown)
#
# Justificativa:
#   1. Coerência semântica — cada heading (## ou ###) delimita uma unidade
#      temática completa (regra, procedimento, tabela). Cortes por caracteres
#      fixos quebrariam tabelas e listas no meio, perdendo o contexto.
#   2. Alinhamento com o Anexo B — os chunks de referência mapeam 1-para-1
#      com as seções dos documentos (ex.: POL-001-A = seção 3.1, etc.).
#   3. Prefixo de contexto — o título do heading é incluído no início do chunk,
#      melhorando a recuperação semântica (o embedding representa tema + conteúdo).
#   4. Granularidade controlada — ## cria chunks maiores (objetivo, escopo),
#      ### cria chunks menores e mais focados (regras individuais, tabelas).
#   5. Fallback por parágrafo — se uma seção ultrapassa MAX_CHUNK_CHARS,
#      é subdividida por parágrafos para evitar vetores de texto demasiado ruídosos.


def split_into_chunks(text: str, doc_id: str, source_file: str) -> list[dict]:
    """
    Divide o texto em chunks usando headings markdown como fronteiras naturais.

    Regras:
      - Heading # (título do documento): apenas captura o título; não gera chunk.
      - Heading ## (seção principal): inicia um novo chunk com heading_path = h2.
      - Heading ### (subseção): inicia um novo chunk com heading_path = "h2 > h3".
      - Conteúdo sem heading antes do primeiro ##: descartado (metadados de versão).
      - Chunks > MAX_CHUNK_CHARS são subdivididos por parágrafos (fallback).
    """
    lines        = text.split("\n")
    chunks: list[dict] = []

    h2            = ""
    h3            = ""
    heading_path  = ""
    current_lines: list[str] = []

    def flush():
        content = "\n".join(current_lines).strip()
        if content and heading_path:
            full_text = f"[{doc_id}] {heading_path}\n\n{content}"
            if len(full_text) > MAX_CHUNK_CHARS:
                chunks.extend(_split_by_paragraphs(full_text, doc_id, heading_path, source_file))
            else:
                chunks.append(_make_chunk(doc_id, heading_path, full_text, source_file))
        current_lines.clear()

    for line in lines:
        if re.match(r"^# [^#]", line):
            pass  # título do documento — sem chunk
        elif re.match(r"^## [^#]", line):
            flush()
            h2 = line.lstrip("#").strip()
            h3 = ""
            heading_path = h2
        elif re.match(r"^### [^#]", line):
            flush()
            h3 = line.lstrip("#").strip()
            heading_path = f"{h2} > {h3}" if h2 else h3
        else:
            current_lines.append(line)

    flush()
    return chunks


def _split_by_paragraphs(
    full_text: str, doc_id: str, heading_path: str, source_file: str
) -> list[dict]:
    """Fallback: subdivide chunks longos em sub-chunks por parágrafo."""
    header, _, body = full_text.partition("\n\n")
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    sub_chunks, buffer = [], []

    for para in paragraphs:
        buffer.append(para)
        combined = "\n\n".join(buffer)
        if len(f"{header}\n\n{combined}") >= MAX_CHUNK_CHARS // 2:
            text = f"{header}\n\n{combined}"
            sub_chunks.append(_make_chunk(doc_id, heading_path, text, source_file))
            buffer = []

    if buffer:
        body = "\n\n".join(buffer)
        text = f"{header}\n\n{body}"
        sub_chunks.append(_make_chunk(doc_id, heading_path, text, source_file))

    return sub_chunks or [_make_chunk(doc_id, heading_path, full_text, source_file)]


def _make_chunk(doc_id: str, heading: str, text: str, source: str) -> dict:
    return {"doc_id": doc_id, "heading": heading, "text": text, "source": source}


# -- Ingestão principal --------------------------------------------------------

def ingest() -> None:
    print(f"[AI] Carregando modelo de embedding: {MODEL_NAME}")
    model = SentenceTransformer(MODEL_NAME)

    client = chromadb.PersistentClient(path=CHROMA_PATH)

    # Recria a coleção para garantir ingestão limpa (idempotente)
    try:
        client.delete_collection(COLLECTION)
        print(f"[DEL]  Coleção anterior '{COLLECTION}' removida.")
    except Exception:
        pass

    collection = client.create_collection(
        COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )

    all_texts:  list[str]  = []
    all_ids:    list[str]  = []
    all_metas:  list[dict] = []
    chunk_idx = 0

    for filename, doc_id in DOCS:
        filepath = os.path.join(DOCS_DIR, filename)
        if not os.path.exists(filepath):
            print(f"  [!]  Arquivo não encontrado: {filepath}")
            continue

        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()

        chunks = split_into_chunks(text, doc_id, filename)
        print(f"  [DOC] {doc_id}: {len(chunks)} chunks")

        for chunk in chunks:
            chunk_id = f"{doc_id}-{chunk_idx:04d}"
            all_ids.append(chunk_id)
            all_texts.append(chunk["text"])
            all_metas.append({
                "doc_id":  chunk["doc_id"],
                "heading": chunk["heading"],
                "source":  chunk["source"],
            })
            chunk_idx += 1

    if not all_texts:
        print("[ERR] Nenhum chunk gerado. Verifique os arquivos de entrada.")
        return

    print(f"\n[N] Total de chunks: {len(all_texts)}")
    print("[...]  Gerando embeddings (isso pode levar alguns segundos)...")
    embeddings = model.encode(all_texts, show_progress_bar=True).tolist()

    print("[DB] Armazenando no ChromaDB...")
    collection.add(
        ids=all_ids,
        embeddings=embeddings,
        documents=all_texts,
        metadatas=all_metas,
    )

    print(f"\n[OK] Ingestão concluída!")
    print(f"   Chunks armazenados : {len(all_texts)}")
    print(f"   Localização DB     : {CHROMA_PATH}")
    print(f"   Coleção            : {COLLECTION}")


if __name__ == "__main__":
    ingest()
