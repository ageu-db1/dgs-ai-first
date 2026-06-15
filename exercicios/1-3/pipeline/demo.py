"""
Pipeline de RAG — Demo Completo
================================
Demonstra o pipeline end-to-end: busca semântica → montagem de prompt.

Pré-requisito: execute python ingest.py antes de rodar este script.

Uso:
    python demo.py                         # roda todas as perguntas de teste
    python demo.py "Qual o SLA do Gold?"   # roda uma pergunta específica
    python demo.py --n 3                   # usa 3 chunks por pergunta
"""

from __future__ import annotations

import os
import sys
import argparse

# Garante que o diretório do pipeline está no path para imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from search import search, print_results
from prompt import build_prompt, print_prompt

# ── Perguntas de teste baseadas no mapa de cobertura do Anexo B ───────────────

TEST_QUESTIONS = [
    # Cobertura direta — chunks existem e são claros
    ("Qual o prazo de devolução de mercadoria?",        ["POL-001-A", "POL-001-B"]),
    ("Posso devolver carga perigosa?",                  ["POL-001-B", "FAQ-03"]),
    ("Qual o SLA do cliente Gold?",                     ["SLA-2024-B", "SLA-2024-C"]),
    ("Qual o multiplicador regional para o Sudeste?",   ["PROC-042v2-B", "PROC-042-B*"]),
    ("Como calcular frete para carga de 600kg ao Norte?", ["PROC-042v2-A", "PROC-042v2-B"]),

    # Casos especiais — contradição, FAQ informal, pergunta sem cobertura
    ("Existe tier Platinum na NovaTech?",              ["SLA-2024-A", "FAQ-15"]),
    ("O que fazer com carga danificada em trânsito?",  ["FAQ-38"]),
    ("Qual o frete para carga de 300kg?",              ["(sem cobertura)"]),
]


# ── Runner principal ──────────────────────────────────────────────────────────

def run_question(question: str, n: int = 5, verbose_prompt: bool = False) -> None:
    """Executa busca + montagem de prompt para uma pergunta."""
    print(f"\n{'═' * 65}")
    print(f"  PERGUNTA: {question}")
    print(f"{'═' * 65}")

    # Etapa 2: busca semântica
    chunks = search(question, n_results=n)
    print_results(question, chunks)

    # Etapa 3: montagem de prompt
    prompt = build_prompt(question, chunks)

    if verbose_prompt:
        print_prompt(prompt)
    else:
        # Exibição resumida do prompt
        print(f"\n📝 PROMPT PRONTO ({len(prompt['full']):,} chars | "
              f"~{len(prompt['full']) // 4:,} tokens)")
        print("─" * 65)
        # Mostra apenas o contexto (sem repetir o system prompt inteiro)
        ctx_preview = prompt["context"][:600]
        if len(prompt["context"]) > 600:
            ctx_preview += "\n  [… contexto truncado para exibição …]"
        print(ctx_preview)
        print(f"\n  → {prompt['user']}")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Demo do pipeline de RAG — NovaTech"
    )
    parser.add_argument(
        "question", nargs="?", default=None,
        help="Pergunta específica (se omitida, roda todas as perguntas de teste)"
    )
    parser.add_argument(
        "--n", type=int, default=4,
        help="Número de chunks a recuperar por pergunta (padrão: 4)"
    )
    parser.add_argument(
        "--verbose", action="store_true",
        help="Exibe o prompt completo incluindo o system prompt"
    )
    args = parser.parse_args()

    if args.question:
        run_question(args.question, n=args.n, verbose_prompt=args.verbose)
    else:
        print("\n🚀 Rodando todas as perguntas de teste do mapa de cobertura (Anexo B)")
        print(f"   Chunks por pergunta: {args.n}")
        print(f"   Total de perguntas : {len(TEST_QUESTIONS)}\n")

        for i, (question, expected_refs) in enumerate(TEST_QUESTIONS, 1):
            print(f"\n[{i}/{len(TEST_QUESTIONS)}] Chunks esperados pelo Anexo B: {', '.join(expected_refs)}")
            run_question(question, n=args.n, verbose_prompt=args.verbose)

            if i < len(TEST_QUESTIONS):
                try:
                    input("\n  ⏎  Pressione Enter para a próxima pergunta… "
                          "(Ctrl+C para sair)\n")
                except KeyboardInterrupt:
                    print("\n\nInterrompido pelo usuário.")
                    break

    print(f"\n{'═' * 65}")
    print("  Demo concluído.")
    print(f"{'═' * 65}\n")


if __name__ == "__main__":
    main()
