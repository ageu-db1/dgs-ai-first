"""
Teste do pipeline RAG - 5 perguntas do mapa de cobertura do Anexo B
Uso: python test_pipeline.py
"""

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")

from search import search

# Gabarito do Anexo B: pergunta -> (chunks_obrigatorios, chunks_opcionais)
COVERAGE_MAP = [
    {
        "id": "Q1",
        "question": "Qual o prazo de devolucao de mercadoria?",
        "must":  ["POL-001", "3.1"],
        "may":   ["POL-001", "3.2"],
        "anexo_b": "POL-001-A, POL-001-B",
    },
    {
        "id": "Q2",
        "question": "Posso devolver carga perigosa?",
        "must":  ["POL-001", "3.2"],
        "may":   ["FAQ", "Item 3"],
        "anexo_b": "POL-001-B | secundario: FAQ-03, POL-001-A",
    },
    {
        "id": "Q3",
        "question": "Qual o SLA do cliente Gold?",
        "must":  ["SLA-2024", "SLA"],
        "may":   ["SLA-2024", "incidente"],
        "anexo_b": "SLA-2024-B | secundario: SLA-2024-A, SLA-2024-C",
    },
    {
        "id": "Q4",
        "question": "Qual o multiplicador regional para o Sudeste?",
        "must":  ["PROC-042-v2", "Multiplicadores"],
        "may":   ["PROC-042-v1", "Multiplicadores"],
        "anexo_b": "PROC-042v2-B (correto) | risco: PROC-042-B (v1 antiga - contradicao)",
    },
    {
        "id": "Q5",
        "question": "Como calcular frete para carga de 600kg para Manaus?",
        "must":  ["PROC-042-v2", "Formula"],
        "may":   ["PROC-042-v2", "Multiplicadores"],
        "anexo_b": "PROC-042v2-A, PROC-042v2-B",
    },
    {
        "id": "Q6",
        "question": "Existe tier Platinum na NovaTech?",
        "must":  ["SLA-2024", "Classificacao"],
        "may":   ["FAQ", "Platinum"],
        "anexo_b": "SLA-2024-A (nao existem outros tiers) | secundario: FAQ-15",
    },
    {
        "id": "Q7",
        "question": "O que fazer com carga danificada em transito?",
        "must":  ["FAQ", "danificada"],
        "may":   [],
        "anexo_b": "FAQ-38 | sem documento formal - gap documentado",
    },
    {
        "id": "Q8",
        "question": "Qual o frete para carga de 300kg?",
        "must":  [],
        "may":   [],
        "anexo_b": "(sem cobertura) - frete padrao < 500kg nao documentado",
    },
]


def check_chunk(chunk: dict, keywords: list[str]) -> bool:
    """Verifica se um chunk contem todos os keywords fornecidos."""
    text  = (chunk["text"] + chunk["doc_id"] + chunk["heading"]).lower()
    return all(kw.lower() in text for kw in keywords)


def evaluate(question_data: dict, chunks: list[dict]) -> dict:
    """Avalia se os chunks recuperados batem com o gabarito do Anexo B."""
    must = question_data["must"]
    may  = question_data["may"]

    found_must = any(check_chunk(c, must) for c in chunks) if must else None
    found_may  = any(check_chunk(c, may)  for c in chunks) if may  else None

    # Verificar contradição especial: ambas versões PROC-042 presentes
    has_v1 = any("PROC-042-v1" in c["doc_id"] for c in chunks)
    has_v2 = any("PROC-042-v2" in c["doc_id"] for c in chunks)
    contradiction = has_v1 and has_v2

    return {
        "must_found": found_must,
        "may_found":  found_may,
        "contradiction": contradiction,
    }


SEP = "=" * 70

def run_tests(n_results: int = 5) -> None:
    print(f"\n{SEP}")
    print("TESTE DO PIPELINE RAG - NovaTech")
    print(f"Chunks por pergunta: {n_results}")
    print(SEP)

    all_pass = 0

    for q in COVERAGE_MAP:
        print(f"\n{'-' * 70}")
        print(f"[{q['id']}] {q['question']}")
        print(f"  Gabarito Anexo B: {q['anexo_b']}")
        print()

        chunks = search(q["question"], n_results=n_results)

        print(f"  Chunks recuperados ({len(chunks)}):")
        for i, c in enumerate(chunks, 1):
            bar = "#" * int(c["score"] * 10) + "." * (10 - int(c["score"] * 10))
            excerpt = c["text"].split("\n\n", 1)[-1].replace("\n", " ")[:120]
            print(f"    [{i}] score={c['score']:.4f} [{bar}]")
            print(f"         doc={c['doc_id']} | secao={c['heading'][:60]}")
            print(f"         \"{excerpt}...\"")
            print()

        eval_result = evaluate(q, chunks)

        # Veredicto
        if q["must"]:
            if eval_result["must_found"]:
                verdict = "[PASS] Chunk obrigatorio encontrado"
                all_pass += 1
            else:
                verdict = "[FAIL] Chunk obrigatorio NAO encontrado"
        else:
            # Caso sem cobertura: PASS se nenhum chunk tiver score > 0.55
            max_score = max((c["score"] for c in chunks), default=0)
            if max_score < 0.55:
                verdict = f"[PASS] Sem cobertura confirmada (max score={max_score:.4f} < 0.55)"
                all_pass += 1
            else:
                verdict = f"[WARN] Score alto ({max_score:.4f}) para pergunta sem cobertura"

        print(f"  VEREDICTO: {verdict}")

        if eval_result["may_found"] is not None:
            status = "sim" if eval_result["may_found"] else "nao"
            print(f"  Chunk secundario (pode aparecer): {status}")

        if eval_result["contradiction"]:
            print("  [ATENCAO] CONTRADICAO: chunks de PROC-042-v1 E v2 recuperados juntos!")
            print("            O LLM pode misturar multiplicadores antigos e novos.")

    print(f"\n{SEP}")
    print(f"RESULTADO FINAL: {all_pass}/{len(COVERAGE_MAP)} perguntas com veredicto PASS")
    print(SEP + "\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=5)
    args = parser.parse_args()
    run_tests(n_results=args.n)
