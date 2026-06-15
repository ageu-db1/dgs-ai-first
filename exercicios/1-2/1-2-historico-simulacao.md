# Histórico de Simulação — Assistente NovaTech (Exercício 1-2)

**Data:** 06-2026
**Contexto:** Simulação do Assistente de Atendimento NovaTech com base no system prompt do exercício 1-2 e nos chunks do Anexo B.

---

## Pergunta 1

**Atendente:** Qual o prazo de devolução para carga perigosa?

**Assistente:**

[RESPOSTA DIRETA]
Carga perigosa classificada nas classes 1 a 6 da ANTT **não é elegível para devolução pelo processo padrão** — portanto, não há prazo de devolução aplicável a esse tipo de carga.

[DETALHE]
O prazo geral de 7 dias úteis (POL-001, Seção 3.1) se aplica apenas a cargas elegíveis para o processo padrão. Para cargas perigosas, o cliente deve entrar em contato com o setor de **Gestão de Riscos (ramal 4500)** para tratamento individual. Há registro de casos em que esse setor autorizou exceções, mas a decisão é tomada caso a caso — não pelo atendimento padrão.

[FONTE]
→ [POL-001, Seção 3.2 — v3.1, jan/2024]
→ [POL-001, Seção 3.1 — v3.1, jan/2024]

[ATENÇÃO]
O FAQ-Atendimento (item 3) confirma a orientação de encaminhar ao ramal 4500 e menciona a possibilidade de exceção. Essa informação é consistente com a POL-001, mas a fonte é informal. A decisão de autorizar qualquer exceção é exclusiva da Gestão de Riscos — não informe ao cliente que a devolução "pode ser feita", apenas que requer tratamento especial pelo setor competente.

---

## Pergunta 2

**Atendente:** Meu cliente é Gold, qual o SLA de resolução?

**Assistente:**

[RESPOSTA DIRETA]
Cliente Gold tem resolução em até **24 horas úteis** para chamados gerais, e em até **4 horas** para incidentes críticos.

[FONTE]
→ [SLA-2024, Seção 2 — v2024.1, jan/2024]

---

## Pergunta 3

**Atendente:** Quanto custa o frete para 600kg para Manaus?

**Assistente:**

[RESPOSTA DIRETA]
Frete = **Valor base × 1.8 × 1.0**. Manaus é região Norte (multiplicador 1.8) e 600kg se enquadra na faixa 500–1.000kg (fator de peso 1.0). O valor final depende do valor base contratual do cliente.

[FONTE]
→ [PROC-042-v2, Seção 2.1 — v2.0, nov/2023]
→ [PROC-042-v2, Seção 2 — v2.0, nov/2023]

[ATENÇÃO]
A versão anterior (PROC-042-v1) indicava multiplicador Norte de 1.6. Para chamados abertos a partir de 01/12/2023, aplica-se a v2 (multiplicador 1.8). Se o chamado foi aberto antes dessa data e ainda está em processamento, confirme com Operações qual versão se aplica ao contrato deste cliente antes de informar o valor.

---

## Observações da simulação

- As três perguntas cobriam cenários distintos do Anexo B: exceção de política (carga perigosa), consulta de SLA e cálculo de frete com risco de contradição de versão.
- O assistente aplicou corretamente a Regra 2 (conflito de versões PROC-042) na pergunta 3, sinalizando a divergência v1 vs v2 no bloco [ATENÇÃO].
- Na pergunta 1, o FAQ-03 foi usado apenas como contexto complementar, com sinalização explícita de fonte informal — conforme Regra 3.
- O formato de resposta ([RESPOSTA DIRETA], [DETALHE], [FONTE], [ATENÇÃO]) foi seguido em todas as interações.
