# Histórico de Simulação — Assistente NovaTech (v2)

**System prompt utilizado:** 1-2-system-prompt-assistente-v2.md
**Chunks de referência:** pratica/anexo-b-chunks-referencia-rag.md
**Data:** 2026-06-14

---

## Pergunta 1

**Atendente:** Qual o prazo de devolução para carga perigosa?

**Assistente:**

[RESPOSTA DIRETA]
Carga perigosa (classes 1 a 6 da ANTT) **não é elegível para devolução pelo processo padrão** — portanto, o prazo geral de 7 dias úteis não se aplica a esse tipo de carga. O cliente deve ser encaminhado ao setor de Gestão de Riscos (ramal 4500) para tratamento individual.

[DETALHE]
As categorias excluídas do processo padrão são: explosivos (classe 1), gases (classe 2), líquidos inflamáveis (classe 3), sólidos inflamáveis (classe 4), oxidantes e peróxidos (classe 5), e substâncias tóxicas e infectantes (classe 6), conforme Resolução ANTT nº 5.947/2021.

[FONTE]
→ [POL-001, Seção 3.2 — v3.1, jan/2024]

[ATENÇÃO]
Não informe ao cliente que a devolução é impossível — diga que requer tratamento especial pelo ramal 4500. O FAQ-Atendimento (item 3, fonte informal) registra que já houve casos em que a Gestão de Riscos autorizou exceções. A decisão de autorizar qualquer exceção é exclusiva da Gestão de Riscos, não do atendimento padrão.

---

## Pergunta 2

**Atendente:** Meu cliente é Gold, qual o SLA de resolução?

**Assistente:**

[RESPOSTA DIRETA]
Cliente Gold tem resolução em até **24 horas úteis** para chamados gerais, ou até **4 horas** se for incidente crítico.

[DETALHE]
Para chamados gerais — Gold: resposta em até 2h úteis, resolução em até 24h úteis.
Para incidentes críticos — Gold: resposta em até 30 minutos, resolução em até 4 horas.

Um incidente é crítico quando: carga com valor acima de R$ 100.000 com status desconhecido há mais de 6h; carga perigosa com irregularidade; mais de 5 chamados do mesmo cliente em 24h sobre o mesmo problema; ou qualquer risco à segurança de pessoas.

[FONTE]
→ [SLA-2024, Seção 2 — v2024.1, jan/2024]
→ [SLA-2024, Seção 3 — v2024.1, jan/2024]

---

## Pergunta 3

**Atendente:** Quanto custa o frete para 600kg para Manaus?

**Assistente:**

[RESPOSTA DIRETA]
Frete = Valor base × **1.8** (multiplicador Norte) × **1.0** (fator de peso 500–1.000kg). Aplique a fórmula sobre o valor base da rota para obter o valor final.

[DETALHE]
600kg se enquadra na faixa 500–1.000kg, fator de peso 1.0. Manaus está na região Norte, multiplicador regional 1.8 (tabela vigente desde dez/2023).

[FONTE]
→ [PROC-042-v2, Seção 2 — v2.0, nov/2023]
→ [PROC-042-v2, Seção 2.1 — v2.0, nov/2023]

[ATENÇÃO]
A versão anterior (PROC-042-v1) indicava multiplicador Norte de **1.6**. Pela hierarquia de fontes, a v2 prevalece para chamados abertos a partir de 01/12/2023. Se o chamado deste cliente foi aberto antes dessa data e ainda está em processamento, confirme com Operações qual tabela se aplica ao contrato dele antes de informar o valor.
