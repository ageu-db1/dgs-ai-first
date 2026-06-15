"""
Pipeline de RAG — Etapa 2: Busca por Similaridade
===================================================
Recebe uma pergunta em linguagem natural, gera seu embedding, consulta o
ChromaDB e retorna os N chunks mais similares com score de similaridade.

Uso como módulo:
    from search import search
    resultados = search("Qual o prazo de devolução?", n_results=5)

Uso via linha de comando:
    python search.py "Qual o prazo de devolução?"
    python search.py "Como calcular frete especial?" --n 4
"""

from __future__ import annotations

import os
import sys
from typing import Optional
import chromadb
from sentence_transformers import SentenceTransformer

# ── Configuração ──────────────────────────────────────────────────────────────

CHROMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_db")
COLLECTION  = "novatech_docs"
MODEL_NAME  = "all-MiniLM-L6-v2"

# Singletons: modelo e coleção carregados uma vez e reutilizados entre chamadas
_model: Optional[SentenceTransformer] = None
_collection = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def _get_collection():
    global _collection
    if _collection is None:
        if not os.path.exists(CHROMA_PATH):
            raise FileNotFoundError(
                f"Base de dados não encontrada em '{CHROMA_PATH}'.\n"
                "Execute primeiro: python ingest.py"
            )
        client      = chromadb.PersistentClient(path=CHROMA_PATH)
        _collection = client.get_collection(COLLECTION)
    return _collection


# ── Função principal de busca ─────────────────────────────────────────────────

def search(question: str, n_results: int = 5) -> list[dict]:
    """
    Busca os N chunks mais semanticamente similares à pergunta no ChromaDB.

    Fluxo:
      1. Gera o embedding da pergunta com sentence-transformers.
      2. Consulta o índice HNSW (cosine) do ChromaDB.
      3. Converte distância cosine → score de similaridade [0, 1].
      4. Retorna lista ordenada do mais para o menos similar.

    Args:
        question  : Pergunta em linguagem natural (português).
        n_results : Número de chunks a recuperar (padrão: 5).

    Returns:
        Lista de dicts com as chaves:
          - text    : texto completo do chunk
          - score   : similaridade cosine [0.0, 1.0] — maior = mais similar
          - doc_id  : identificador do documento fonte (ex: "POL-001")
          - heading : caminho do heading no documento (ex: "3. Regras > 3.1. Prazo")
          - source  : nome do arquivo original
    """
    model      = _get_model()
    collection = _get_collection()

    embedding = model.encode([question]).tolist()

    results = collection.query(
        query_embeddings=embedding,
        n_results=n_results,
        include=["documents", "distances", "metadatas"],
    )

    chunks = []
    for text, distance, meta in zip(
        results["documents"][0],
        results["distances"][0],
        results["metadatas"][0],
    ):
        # ChromaDB com hnsw:space=cosine retorna distância ∈ [0, 2]
        # onde 0 = vetores idênticos. Convertemos para similaridade ∈ [0, 1]:
        #   similarity = 1 - distance / 2
        # (equivalente a (1 + cosine_similarity) / 2, normalizado para [0,1])
        similarity = round(1.0 - distance / 2.0, 4)
        chunks.append({
            "text":    text,
            "score":   similarity,
            "doc_id":  meta.get("doc_id", ""),
            "heading": meta.get("heading", ""),
            "source":  meta.get("source", ""),
        })

    return chunks


# ── Utilitário de exibição ────────────────────────────────────────────────────

def print_results(question: str, chunks: list[dict]) -> None:
    """Exibe os resultados de busca de forma legível no terminal."""
    print(f"\n🔍 Pergunta: {question}")
    print("─" * 65)

    if not chunks:
        print("  ⚠️  Nenhum chunk encontrado.")
        return

    for i, c in enumerate(chunks, 1):
        score_bar = "█" * int(c["score"] * 10) + "░" * (10 - int(c["score"] * 10))
        print(f"\n  [{i}] {score_bar} {c['score']:.4f}")
        print(f"       📄 {c['doc_id']} — {c['heading']}")
        print(f"       🗂️  {c['source']}")
        excerpt = c["text"].replace("\n", " ")
        # Remover o prefixo [DOC_ID] heading\n\n do início para o excerpt
        if "\n\n" in c["text"]:
            excerpt = c["text"].split("\n\n", 1)[1].replace("\n", " ")
        if len(excerpt) > 200:
            excerpt = excerpt[:200] + "…"
        print(f"       💬 {excerpt}")


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Busca semântica na base NovaTech")
    parser.add_argument("question", nargs="?",
                        default="Qual o prazo para devolução de mercadoria?",
                        help="Pergunta a ser respondida")
    parser.add_argument("--n", type=int, default=5, dest="n",
                        help="Número de chunks a recuperar (padrão: 5)")
    args = parser.parse_args()

    resultados = search(args.question, n_results=args.n)
    print_results(args.question, resultados)
