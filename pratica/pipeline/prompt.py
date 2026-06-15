"""
Pipeline de RAG — Etapa 3: Montagem de Prompt
===============================================
Recebe os chunks recuperados + a pergunta do atendente e monta o prompt
completo (system prompt + contexto + pergunta) pronto para envio ao LLM.

Uso como módulo:
    from prompt import build_prompt
    resultado = build_prompt(question="...", chunks=[...])
    # resultado["full"] → string pronta para enviar ao LLM
    # resultado["messages"] → lista de mensagens no formato OpenAI Chat API

Uso via linha de comando (exemplo com chunks simulados):
    python prompt.py
"""

from __future__ import annotations

# ── System Prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Você é o Assistente Virtual de Atendimento da NovaTech, empresa de logística e transportes.

Seu papel é auxiliar o time de atendimento a responder perguntas sobre políticas, procedimentos, SLAs e demais regras operacionais da NovaTech com base exclusivamente nos documentos internos fornecidos.

## Regras de comportamento

1. **Use APENAS as informações dos documentos fornecidos no contexto abaixo.** Nunca invente dados, prazos, valores ou procedimentos não presentes nos documentos.

2. **Se a informação não estiver no contexto**, responda com clareza: "Não encontrei essa informação na base de conhecimento disponível. Recomendo consultar diretamente a equipe responsável."

3. **Ao citar regras ou procedimentos**, identifique a fonte (ex: "Conforme POL-001, seção 3.1…").

4. **Se houver contradição entre documentos** (ex: PROC-042 v1 versus v2 com multiplicadores diferentes), sinalize explicitamente qual versão é mais recente e qual deve ser usada, sem escolher arbitrariamente.

5. **Documentos do FAQ** são informais e não validados pelo Compliance. Sinalize quando uma informação vem apenas do FAQ usando: "⚠️ Informação do FAQ (não oficial)".

6. **Seja objetivo e direto.** O time de atendimento precisa de respostas claras e acionáveis para repassar ao cliente.
""".strip()


# ── Montagem de prompt ────────────────────────────────────────────────────────

def build_prompt(
    question: str,
    chunks: list[dict],
    max_context_chars: int = 4000,
) -> dict:
    """
    Monta o prompt completo para envio ao LLM.

    Estrutura do prompt:
      [SYSTEM PROMPT]  — instruções de comportamento do assistente
      [CONTEXTO]       — chunks recuperados, numerados com fonte e score
      [PERGUNTA]       — pergunta do atendente

    Args:
        question          : Pergunta em linguagem natural do atendente.
        chunks            : Lista de chunks retornados por search().
                            Cada chunk deve ter: text, score, doc_id, heading.
        max_context_chars : Limite de caracteres para a seção de contexto.
                            Chunks excedentes são descartados (ordem de score).

    Returns:
        Dict com as chaves:
          - system   : system prompt (string)
          - context  : bloco de contexto formatado (string)
          - user     : mensagem do usuário — apenas a pergunta (string)
          - full     : prompt completo concatenado em texto plano
          - messages : lista de dicts no formato OpenAI Chat API
                       [{"role": "system", ...}, {"role": "user", ...}]
    """
    # ── Montar blocos de contexto ─────────────────────────────────────────────
    context_blocks: list[str] = []
    total_chars = 0

    for i, chunk in enumerate(chunks, 1):
        doc_id  = chunk.get("doc_id", "N/A")
        heading = chunk.get("heading", "")
        score   = chunk.get("score", 0.0)
        text    = chunk.get("text", "")

        # Cabeçalho do bloco: identifica fonte, seção e relevância
        header = (
            f"📌 Fonte {i}: [{doc_id}] {heading}"
            f" | Relevância: {score:.2%}"
        )
        # Remove prefixo duplicado [doc_id] heading que ingest.py injeta no text
        # para evitar redundância no prompt
        clean_text = text
        prefix = f"[{doc_id}] {heading}\n\n"
        if text.startswith(prefix):
            clean_text = text[len(prefix):]

        block = f"{header}\n{clean_text}"

        if total_chars + len(block) > max_context_chars:
            break  # respeitar o limite de contexto

        context_blocks.append(block)
        total_chars += len(block)

    if context_blocks:
        context_str = "\n\n---\n\n".join(context_blocks)
    else:
        context_str = "(Nenhum documento relevante encontrado para esta pergunta.)"

    # ── Montar seção de contexto ──────────────────────────────────────────────
    context_section = (
        "## Documentos recuperados da base de conhecimento NovaTech\n\n"
        + context_str
        + "\n\n---"
    )

    # ── Mensagem do usuário ───────────────────────────────────────────────────
    user_message = f"Pergunta do atendente: {question}"

    # ── Prompt completo (texto plano) ─────────────────────────────────────────
    full_prompt = "\n\n".join([SYSTEM_PROMPT, context_section, user_message])

    # ── Formato OpenAI Chat API ───────────────────────────────────────────────
    messages = [
        {"role": "system",  "content": SYSTEM_PROMPT},
        {"role": "user",    "content": f"{context_section}\n\n{user_message}"},
    ]

    return {
        "system":   SYSTEM_PROMPT,
        "context":  context_section,
        "user":     user_message,
        "full":     full_prompt,
        "messages": messages,
    }


# ── Utilitário de exibição ────────────────────────────────────────────────────

def print_prompt(prompt: dict) -> None:
    """Exibe o prompt montado de forma legível no terminal."""
    sep = "═" * 65
    print(f"\n{sep}")
    print("PROMPT MONTADO")
    print(sep)

    print("\n── SYSTEM PROMPT ──────────────────────────────────────────────")
    print(prompt["system"])

    print("\n── CONTEXTO ────────────────────────────────────────────────────")
    print(prompt["context"])

    print("\n── MENSAGEM DO USUÁRIO ─────────────────────────────────────────")
    print(prompt["user"])

    print(f"\n{sep}")
    total = len(prompt["full"])
    n_chunks = prompt["context"].count("📌 Fonte")
    print(f"📊 Chunks incluídos  : {n_chunks}")
    print(f"📏 Total de caracteres: {total:,}")
    print(f"   (aprox. {total // 4:,} tokens — estimativa 4 chars/token)")


# ── CLI / Exemplo standalone ──────────────────────────────────────────────────

if __name__ == "__main__":
    # Exemplo com chunks simulados baseados no Anexo B
    exemplo_chunks = [
        {
            "doc_id":  "POL-001",
            "heading": "3. Regras de Devolução > 3.1. Prazo geral",
            "score":   0.9231,
            "text":    (
                "[POL-001] 3. Regras de Devolução > 3.1. Prazo geral\n\n"
                "O cliente pode solicitar a devolução de mercadorias em até 7 (sete) "
                "dias úteis após a data de recebimento confirmada no sistema de tracking. "
                "A contagem de dias úteis exclui sábados, domingos e feriados nacionais."
            ),
        },
        {
            "doc_id":  "POL-001",
            "heading": "3. Regras de Devolução > 3.2. Exceções ao prazo geral",
            "score":   0.8104,
            "text":    (
                "[POL-001] 3. Regras de Devolução > 3.2. Exceções ao prazo geral\n\n"
                "As seguintes categorias de carga NÃO são elegíveis para devolução pelo "
                "processo padrão: Cargas perigosas (classes 1 a 6 da ANTT), cargas "
                "refrigeradas com cadeia de frio rompida, cargas com lacre violado.\n\n"
                "Para essas categorias, contatar Gestão de Riscos (ramal 4500)."
            ),
        },
        {
            "doc_id":  "POL-001",
            "heading": "3. Regras de Devolução > 3.3. Procedimento de devolução",
            "score":   0.7658,
            "text":    (
                "[POL-001] 3. Regras de Devolução > 3.3. Procedimento de devolução\n\n"
                "1. Abrir chamado no Portal do Cliente (portal.novatech.com.br).\n"
                "2. Incluir: número do CT-e, fotos (mínimo 3) e motivo.\n"
                "3. Triagem em até 4 horas úteis.\n"
                "4. Coleta reversa agendada em até 2 dias úteis após aprovação."
            ),
        },
    ]

    pergunta = "Qual o prazo para devolução de mercadoria?"
    prompt   = build_prompt(pergunta, exemplo_chunks)
    print_prompt(prompt)
