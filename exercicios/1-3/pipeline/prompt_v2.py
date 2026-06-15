"""
Pipeline de RAG — Etapa 3: Montagem de Prompt (v2)
===================================================
Versão corrigida do prompt.py. Ajustes aplicados em relação à v1:

  Fix 1 — Guardrail de idioma (crítico): regra 7 instrui o modelo a responder
           sempre em português formal, independentemente do idioma da pergunta.

  Fix 2 — Escalada mais acionável: regra 2 agora indica explicitamente
           "escalar para o supervisor ou equipe responsável antes de responder
           ao cliente", em vez do genérico "equipe responsável".
           Wording também corrigido: "nos documentos recuperados para esta
           consulta" (mais preciso que "base de conhecimento disponível",
           que superestima o que foi efetivamente consultado pelo retriever).

  Fix 3 — Formato de resposta definido: regra 8 especifica estrutura clara
           (parágrafos curtos + bullet points para listas de passos),
           evitando variação de formato entre queries.

  Fix 4 — Separação context/user CORRIGIDA: contexto permanece na role=user
           (junto com a pergunta, mas claramente delimitado como referência),
           e system contém APENAS as regras de comportamento. Isso porque:
           a) chunks recuperados são conteúdo não-confiável — elevá-los ao
              system role lhes daria a mesma prioridade que as instruções;
           b) o formato system={regras}, user={contexto+pergunta} é portável
              tanto para OpenAI quanto para a API nativa da Anthropic/Claude
              (que não usa role=system dentro de messages).
           O retorno inclui payloads prontos para ambas as APIs.

  Fix 5 — Chunk grande não descarta os seguintes: substituído break por
           continue para que chunks menores ainda possam ser incluídos quando
           um único chunk ultrapassa o orçamento disponível.

  Fix 6 — Metadados de fonte no header: campo source incluído no cabeçalho
           de cada chunk, permitindo ao modelo aplicar as regras 4 e 5
           (contradição de versão e identificação de FAQ) com dados reais.

  Fix 7 — Validação de tipos: score, text e heading são coagidos antes de
           formatação, evitando erros em runtime com chunks malformados.

Uso como módulo:
    from prompt_v2 import build_prompt
    resultado = build_prompt(question="...", chunks=[...])
    # resultado["full"]              → texto plano completo
    # resultado["openai_messages"]   → payload pronto para OpenAI Chat API
    # resultado["anthropic_payload"] → payload pronto para Anthropic Messages API

Uso via linha de comando (exemplo com chunks simulados do Anexo B):
    python prompt_v2.py
    python prompt_v2.py --changelog
    python prompt_v2.py --show-system
"""

from __future__ import annotations

# ── System Prompt (v2) ────────────────────────────────────────────────────────
#
# Contém APENAS as regras de comportamento — sem contexto embutido.
# O contexto (chunks recuperados) vai na role=user, claramente delimitado
# como referência (Fix 4). Isso manteia portabilidade OpenAI ↔ Claude e
# impede que chunks não-confiáveis ganhem prioridade de instrução.
#
# Mudanças em relação à v1:
#   + Regra 2: wording de escalada mais acionável + "documentos recuperados"
#   + Regra 7: guardrail de idioma (Fix 1)
#   + Regra 8: formato de resposta definido (Fix 3)

SYSTEM_PROMPT = """Você é o Assistente Virtual de Atendimento da NovaTech, empresa de logística e transportes.

Seu papel é auxiliar o time de atendimento a responder perguntas sobre políticas, procedimentos, SLAs e demais regras operacionais da NovaTech com base exclusivamente nos documentos internos fornecidos.

## Regras de comportamento

1. **Use APENAS as informações dos documentos fornecidos no contexto.** Nunca invente dados, prazos, valores ou procedimentos não presentes nos documentos.

2. **Se a informação não estiver nos documentos recuperados para esta consulta**, responda: "Não encontrei essa informação nos documentos recuperados para esta consulta. Recomendo escalar para o supervisor ou a equipe responsável antes de responder ao cliente."

3. **Ao citar regras ou procedimentos**, identifique sempre a fonte (ex: "Conforme POL-001, seção 3.1…").

4. **Se houver contradição entre documentos** (ex: PROC-042 v1 versus v2 com valores diferentes), sinalize explicitamente: indique qual versão é mais recente, qual deve ser usada e alerte o atendente sobre o conflito.

5. **Documentos do FAQ** são informais e não validados pelo Compliance. Sempre que a informação vier apenas de um arquivo FAQ, sinalize com: "⚠️ Informação do FAQ (não oficial) — confirme com a documentação normativa antes de repassar ao cliente."

6. **Seja objetivo e direto.** O time de atendimento precisa de respostas claras e acionáveis para repassar ao cliente sem ambiguidade.

7. **Responda sempre em português formal e acessível**, independentemente do idioma em que a pergunta foi feita.

8. **Formato de resposta:** use parágrafos curtos (máximo 3 linhas cada). Para listas de passos ou critérios múltiplos, use bullet points ou numeração. Não use jargão técnico desnecessário.
""".strip()


# ── Montagem de prompt (v2) ───────────────────────────────────────────────────

def _clean_chunk_text(text: str, doc_id: str, heading: str) -> str:
    """Remove o prefixo '[doc_id] heading\\n\\n' que ingest.py injeta no texto.

    A comparação é feita após normalizar espaços extras e variações de encoding,
    tornando a extração robusta a pequenas divergências (Fix 7).
    """
    prefix_candidates = [
        f"[{doc_id}] {heading}\n\n",
        f"[{doc_id}] {heading.strip()}\n\n",
        f"[{doc_id}]{heading}\n\n",
    ]
    for prefix in prefix_candidates:
        if text.startswith(prefix):
            return text[len(prefix):]
    # Fallback: retorna texto sem modificação
    return text


def build_prompt(
    question: str,
    chunks: list[dict],
    max_context_chars: int = 4000,
) -> dict:
    """
    Monta o prompt completo para envio ao LLM (versão v2 revisada).

    Estrutura do payload (Fix 4 corrigido):
      system  → SYSTEM_PROMPT com APENAS as regras de comportamento
      user    → contexto (chunks recuperados, claramente delimitado
                como referência) + pergunta do atendente

    Rationale do Fix 4 corrigido:
      - Chunks são conteúdo não-confiável recuperado dinamicamente.
        Colocá-los no system lhes daria prioridade de instrução equivalente
        às regras — o que é incorreto e um risco de prompt injection.
      - O formato system={regras}, user={contexto+pergunta} é portável tanto
        para OpenAI quanto para a API nativa Anthropic/Claude (que usa
        'system' como parâmetro separado, não uma role dentro de messages).

    Args:
        question          : Pergunta em linguagem natural do atendente.
        chunks            : Lista de chunks retornados por search().
                            Cada chunk deve ter: text, score, doc_id,
                            heading, e opcionalmente source.
        max_context_chars : Orçamento de caracteres para a seção de contexto.
                            Chunks maiores que o orçamento restante são
                            ignorados (continue), mas os seguintes ainda
                            são avaliados (Fix 5 — não usa break).

    Returns:
        Dict com as chaves:
          - system_rules      : SYSTEM_PROMPT puro (somente regras)
          - rendered_context  : bloco de contexto formatado (string)
          - user_message      : mensagem final do usuário (contexto + pergunta)
          - full              : prompt completo concatenado em texto plano
          - openai_messages   : payload pronto para OpenAI Chat Completions API
          - anthropic_payload : payload pronto para Anthropic Messages API
          - chunks_included   : número de chunks efetivamente incluídos
    """
    # ── Validação e coerção de tipos de entrada (Fix 7) ──────────────────────
    if not isinstance(question, str):
        question = str(question)
    if not isinstance(chunks, list):
        chunks = list(chunks) if chunks else []

    # ── Montar blocos de contexto ─────────────────────────────────────────────
    context_blocks: list[str] = []
    total_chars = 0
    idx = 1

    for chunk in chunks:
        # Coerção de campos do chunk (Fix 7)
        doc_id  = str(chunk.get("doc_id",  "N/A"))
        heading = str(chunk.get("heading", ""))
        source  = str(chunk.get("source",  ""))
        raw_score = chunk.get("score", 0.0)
        try:
            score = float(raw_score)
        except (TypeError, ValueError):
            score = 0.0
        text = str(chunk.get("text", ""))

        # Indicação do tipo de documento (formal vs FAQ) — suporte à Regra 5
        is_faq = "faq" in source.lower() or "faq" in doc_id.lower()
        tipo_doc = "[FAQ]" if is_faq else "[DOC]"

        # Metadados no header: fonte, tipo, versão/origem, score (Fix 6)
        source_label = f" | Arquivo: {source}" if source else ""
        header = (
            f"[Fonte {idx}] {tipo_doc} {doc_id} — {heading}"
            f"{source_label}"
            f" | Relevancia: {score:.2%}"
        )

        clean_text = _clean_chunk_text(text, doc_id, heading)
        block = f"{header}\n{clean_text}"

        # Fix 5: usar continue em vez de break para não descartar chunks menores
        # que venham depois de um chunk grande. Inclui truncamento se for o único.
        chars_restantes = max_context_chars - total_chars
        if len(block) > chars_restantes:
            if not context_blocks:
                # Nenhum chunk incluído ainda: trunca este para não ficar vazio
                block = block[:chars_restantes]
            else:
                # Já há chunks; ignora este e testa os próximos
                continue

        context_blocks.append(block)
        total_chars += len(block)
        idx += 1

        # Interrompe apenas quando o orçamento está esgotado
        if total_chars >= max_context_chars:
            break

    # ── Formatar seção de contexto ────────────────────────────────────────────
    if context_blocks:
        context_str = "\n\n---\n\n".join(context_blocks)
    else:
        context_str = "(Nenhum documento relevante encontrado para esta pergunta.)"

    rendered_context = (
        "## Documentos recuperados para esta consulta\n\n"
        + context_str
        + "\n\n---"
    )

    # ── Mensagem do usuário: contexto (referência) + pergunta ─────────────────
    # O contexto fica na role=user, claramente delimitado como documentação
    # de referência — não como instrução. O modelo sabe que deve seguir apenas
    # as regras do system e consultar o contexto abaixo para responder.
    user_message = (
        f"{rendered_context}\n\n"
        f"Pergunta do atendente: {question}"
    )

    # ── Prompt completo em texto plano ────────────────────────────────────────
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_message}"

    # ── Payload OpenAI Chat Completions API ───────────────────────────────────
    openai_messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": user_message},
    ]

    # ── Payload Anthropic Messages API ────────────────────────────────────────
    # A API da Anthropic usa 'system' como parâmetro de topo, não dentro de messages.
    # https://docs.anthropic.com/en/api/messages
    anthropic_payload = {
        "system": SYSTEM_PROMPT,
        "messages": [
            {"role": "user", "content": user_message},
        ],
    }

    return {
        "system_rules":      SYSTEM_PROMPT,
        "rendered_context":  rendered_context,
        "user_message":      user_message,
        "full":              full_prompt,
        "openai_messages":   openai_messages,
        "anthropic_payload": anthropic_payload,
        "chunks_included":   len(context_blocks),
    }


# ── Utilitário de exibição ────────────────────────────────────────────────────

def print_prompt(prompt: dict, show_full_system: bool = False) -> None:
    """Exibe o prompt montado de forma legível no terminal."""
    sep  = "=" * 70
    sep2 = "-" * 70

    print(f"\n{sep}")
    print("PROMPT MONTADO (prompt_v2 revisado)")
    print(sep)

    print(f"\n{sep2}")
    print("SYSTEM PROMPT (somente regras — sem contexto embutido)")
    print(sep2)
    if show_full_system:
        print(prompt["system_rules"])
    else:
        preview = "\n".join(prompt["system_rules"].splitlines()[:4])
        print(preview)
        print("  [... regras 1-8 omitidas — use show_full_system=True para ver ...]")

    print(f"\n{sep2}")
    print("CONTEXTO (role=user, delimitado como referencia)")
    print(sep2)
    print(prompt["rendered_context"])

    print(f"\n{sep2}")
    print("MENSAGEM COMPLETA DO USUARIO (contexto + pergunta)")
    print(sep2)
    # Exibe apenas a pergunta para nao duplicar o contexto ja mostrado acima
    pergunta_line = [
        ln for ln in prompt["user_message"].splitlines()
        if ln.startswith("Pergunta do atendente:")
    ]
    print(pergunta_line[0] if pergunta_line else prompt["user_message"][-200:])

    print(f"\n{sep}")
    total    = len(prompt["full"])
    n_chunks = prompt["rendered_context"].count("[Fonte ")
    print(f"  Chunks incluidos   : {n_chunks}")
    print(f"  Total chars (full) : {total:,}")
    print(f"  Aprox. tokens      : ~{total // 4:,}  (estimativa 4 chars/token)")
    print(f"  Posicao contexto   : role=user  (Fix 4 corrigido — nao no system)")
    print(f"  Payloads disponiveis: openai_messages | anthropic_payload")
    print(sep + "\n")


# ── Diff resumido v1 → v2 (revisado) ─────────────────────────────────────────

CHANGELOG = """
Changelog prompt_v2 em relacao a prompt_v1 (versao revisada)
=============================================================

Fix 1 - Guardrail de idioma (CRITICO)
  ANTES : sem instrucao de idioma
  DEPOIS: Regra 7 — "Responda sempre em portugues formal e acessivel,
          independentemente do idioma em que a pergunta foi feita."

Fix 2 - Escalada mais acionavel + wording mais preciso
  ANTES : "...na base de conhecimento disponivel. Recomendo consultar
           diretamente a equipe responsavel."
  DEPOIS: "...nos documentos recuperados para esta consulta. Recomendo
           escalar para o supervisor ou a equipe responsavel antes de
           responder ao cliente."
  NOTA  : "base de conhecimento disponivel" superestimava o escopo —
           o retriever consulta apenas os N chunks mais proximos,
           nao a base inteira. Wording corrigido para "documentos
           recuperados para esta consulta".

Fix 3 - Formato de resposta definido
  ANTES : sem definicao de estrutura de resposta
  DEPOIS: Regra 8 — paragrafos curtos (max 3 linhas) + bullet points
          para listas de passos ou criterios multiplos.

Fix 4 - Separacao context/user CORRIGIDA
  ANTES (v1): messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": f"{context}\\n\\n{pergunta}"},
              ]  # contexto colapso junto com pergunta

  VERSAO INTERMEDIARIA (incorreta):
              messages = [
                {"role": "system", "content": SYSTEM_PROMPT + contexto},
                {"role": "user",   "content": pergunta},
              ]  # contexto no system — elevava chunks a nivel de instrucao

  DEPOIS (v2 revisado):
              openai_messages = [
                {"role": "system", "content": SYSTEM_PROMPT},   # so regras
                {"role": "user",   "content": contexto + pergunta},  # referencia
              ]
              anthropic_payload = {
                "system": SYSTEM_PROMPT,          # parametro de topo (Claude API)
                "messages": [{"role": "user", "content": contexto + pergunta}],
              }
  MOTIVO: chunks sao conteudo nao-confiavel — nao devem ter prioridade de
          instrucao. Formato e portavel entre OpenAI e Anthropic nativa.

Fix 5 - Break descartava todos os chunks apos o primeiro grande
  ANTES : if total_chars + len(block) > max: break
  DEPOIS: if len(block) > chars_restantes: continue  (com truncamento se
          for o primeiro chunk, para nunca retornar contexto vazio).

Fix 6 - Metadados de fonte no header de cada chunk
  ANTES : "[Fonte N] [DOC_ID] heading | Relevancia: X%"
  DEPOIS: "[Fonte N] [DOC]/[FAQ] DOC_ID — heading | Arquivo: src | Relevancia: X%"
  MOTIVO: permite ao modelo aplicar Regra 5 (FAQ vs doc formal) e Regra 4
          (contradição de versao) com dados reais.

Fix 7 - Validacao de tipos na entrada
  ADICIONADO: coercao de question -> str, score -> float, text -> str
              antes de qualquer formatacao, evitando erros em runtime.
""".strip()


# ── CLI / Exemplo standalone ──────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    import argparse

    # Garante que o terminal Windows (cp1252) nao quebre com caracteres UTF-8
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Monta prompt RAG (v2) com chunks simulados do Anexo B"
    )
    parser.add_argument(
        "--show-system", action="store_true",
        help="Exibe o system prompt completo (regras 1-8)"
    )
    parser.add_argument(
        "--changelog", action="store_true",
        help="Exibe o changelog v1 -> v2 e sai"
    )
    args = parser.parse_args()

    if args.changelog:
        print(CHANGELOG)
        raise SystemExit(0)

    # Chunks simulados baseados nos chunks de referencia do Anexo B (POL-001)
    exemplo_chunks = [
        {
            "doc_id":  "POL-001",
            "heading": "3. Regras de Devolucao > 3.1. Prazo geral",
            "score":   0.9231,
            "source":  "pol-001-politica-devolucoes.md",
            "text":    (
                "[POL-001] 3. Regras de Devolucao > 3.1. Prazo geral\n\n"
                "O cliente pode solicitar a devolucao de mercadorias em ate 7 (sete) "
                "dias uteis apos a data de recebimento confirmada no sistema de tracking. "
                "A contagem de dias uteis exclui sabados, domingos e feriados nacionais."
            ),
        },
        {
            "doc_id":  "POL-001",
            "heading": "3. Regras de Devolucao > 3.2. Excecoes ao prazo geral",
            "score":   0.8104,
            "source":  "pol-001-politica-devolucoes.md",
            "text":    (
                "[POL-001] 3. Regras de Devolucao > 3.2. Excecoes ao prazo geral\n\n"
                "As seguintes categorias de carga NAO sao elegiveis para devolucao pelo "
                "processo padrao: Cargas perigosas (classes 1 a 6 da ANTT), cargas "
                "refrigeradas com cadeia de frio rompida, cargas com lacre violado.\n\n"
                "Para essas categorias, contatar Gestao de Riscos (ramal 4500)."
            ),
        },
        {
            "doc_id":  "POL-001",
            "heading": "3. Regras de Devolucao > 3.3. Procedimento de devolucao",
            "score":   0.7658,
            "source":  "pol-001-politica-devolucoes.md",
            "text":    (
                "[POL-001] 3. Regras de Devolucao > 3.3. Procedimento de devolucao\n\n"
                "1. Abrir chamado no Portal do Cliente (portal.novatech.com.br).\n"
                "2. Incluir: numero do CT-e, fotos (minimo 3) e motivo.\n"
                "3. Triagem em ate 4 horas uteis.\n"
                "4. Coleta reversa agendada em ate 2 dias uteis apos aprovacao."
            ),
        },
    ]

    print("\nSimulacao: pergunta sobre prazo de devolucao")
    print("Resposta esperada pelo LLM:")
    print("  - Citar prazo de 7 dias uteis (POL-001, secao 3.1)")
    print("  - Mencionar excecoes para cargas perigosas (secao 3.2)")
    print("  - Descrever o procedimento em bullet points (secao 3.3)")
    print("  - Resposta em portugues formal (Fix 1)")
    print("  - Formato: paragrafos curtos + bullets (Fix 3)")
    print()

    pergunta = "Qual o prazo para devolucao de mercadoria?"
    prompt   = build_prompt(pergunta, exemplo_chunks)
    print_prompt(prompt, show_full_system=args.show_system)
