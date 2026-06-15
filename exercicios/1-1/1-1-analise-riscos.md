# 🔍 Análise de Riscos — Assistente de IA Generativa (NovaTech)

**Projeto:** Assistente de Atendimento com IA Generativa
**Cliente:** NovaTech
**Responsável:** DB1
**Data:** Junho/2026

---

## 📋 Sobre este documento

Este documento identifica os principais riscos associados ao uso de **Inteligência Artificial Generativa** no projeto de assistente de atendimento da NovaTech. Os riscos aqui descritos são inerentes à tecnologia e precisam ser compreendidos, mitigados e monitorados ao longo de todo o ciclo de vida do produto.

> 💡 **Para o leitor não técnico:** IA Generativa é um tipo de sistema de computador capaz de ler documentos e responder perguntas em linguagem natural — como se fosse um atendente que leu todos os manuais da empresa. Porém, ao contrário de um sistema tradicional que apenas consulta um banco de dados, a IA *interpreta* e *gera* respostas, o que traz comportamentos que precisam ser gerenciados com atenção.

---

## ⚠️ Riscos Identificados

---

### 🧠 Risco 1 — Alucinação: o assistente pode inventar respostas

**Nível de severidade:** 🔴 Alto

**Probabilidade:** 🟠 Média

**Impacto no projeto:** Qualidade (respostas incorretas chegam ao cliente final) · Custo (retrabalho, reclamações e, no caso de cargas perigosas, risco regulatório)

#### O que é?

IA Generativa pode, em determinadas situações, produzir respostas que *soam verdadeiras mas são falsas*. O sistema não "sabe que não sabe" — em vez de dizer "não encontrei essa informação", ele pode criar uma resposta plausível do zero.

#### No contexto da NovaTech

- Se um atendente perguntar sobre **frete para cargas abaixo de 500kg**, não há nenhum documento na base que cubra esse caso. O assistente pode inventar valores ou regras inexistentes.
- Se perguntado sobre um **tier "Platinum"** (que não existe), pode fabricar SLAs para esse tier em vez de informar que ele não existe.
- Procedimentos informais mencionados apenas no FAQ (como envio de carga perigosa com frete expresso) podem ser apresentados como políticas oficiais quando não são.

#### Impacto no negócio

Um atendente pode repassar informação errada ao cliente, gerar expectativa incorreta, ou pior: orientar incorretamente sobre **cargas perigosas**, gerando risco regulatório e de segurança.

#### Mitigação recomendada

- ✅ O sistema deve sempre indicar a **fonte do documento** na resposta (ex: "conforme POL-001, seção 3.1").
- ✅ Quando a informação não for encontrada na base, o assistente deve responder explicitamente: *"Não encontrei documentação sobre esse assunto. Recomendo consultar o responsável pela área."*
- ✅ Diferenciar visivelmente respostas baseadas em documentos formais das baseadas em fontes informais (como o FAQ).

---

### 📄 Risco 2 — Documentação contraditória gera respostas inconsistentes

**Nível de severidade:** 🔴 Alto

**Probabilidade:** 🔴 Alta (já identificada na documentação atual)

**Impacto no projeto:** Prazo (curadoria documental pela NovaTech é pré-requisito para o go-live e está fora do controle da DB1) · Qualidade (respostas inconsistentes minam a adoção pelo time de atendimento)

#### O que é?

Quando existem dois documentos com regras diferentes sobre o mesmo assunto, o assistente pode combinar informações das duas versões na mesma resposta — gerando uma resposta internamente incoerente, ou alternando entre os dois valores dependendo de como a pergunta é feita.

#### No contexto da NovaTech

A base de documentos já possui contradições confirmadas:

| Tema | PROC-042 v1 (mar/2023) | PROC-042 v2 (nov/2023) | Impacto |
|------|------------------------|------------------------|---------|
| Multiplicador Sul | 1,2 | 1,3 | Diferença de ~8% no frete |
| Fator de peso (1.001–3.000kg) | 1,2 | 1,15 | Diferença de ~4% no frete |
| Prazo adicional frete especial | +2 dias úteis | +3 dias úteis | Expectativa errada de prazo |

Nenhuma das duas versões está marcada como obsoleta no SharePoint — ambas coexistem.

#### Impacto no negócio

- Dois atendentes podem dar respostas diferentes para o mesmo cliente sobre o mesmo frete.
- O cliente pode receber um valor calculado incorretamente.
- A confiança no assistente cai rapidamente quando atendentes percebem inconsistências.

#### Mitigação recomendada

- ✅ Antes do go-live, a NovaTech deve realizar uma **revisão e unificação da documentação** — definindo qual versão é a vigente e arquivando as obsoletas.
- ✅ O assistente deve **alertar o atendente** quando detectar que o tema possui múltiplas fontes com informações divergentes.
- ✅ Estabelecer um **processo de governança documental**: toda atualização de documento deve incluir a marcação explícita da versão anterior como obsoleta.

---

### 📁 Risco 3 — Qualidade das respostas depende diretamente da qualidade dos documentos-fonte

**Nível de severidade:** 🟠 Médio

**Probabilidade:** 🔴 Alta

**Impacto no projeto:** Prazo (mapear e preencher gaps documentais exige tempo do cliente, que não está previsto no cronograma) · Qualidade (cobertura parcial da base reduz o valor percebido pelo atendente desde o dia 1)

#### O que é?

O assistente só consegue responder bem aquilo que está documentado de forma clara, atualizada e completa. Gaps na documentação — temas não cobertos, informações vagas, ou documentos apenas no conhecimento tácito da equipe — resultam diretamente em respostas incompletas ou ausentes.

#### No contexto da NovaTech

Foram identificados gaps relevantes na base atual:

- 🕳️ **Frete padrão (< 500kg):** Não há nenhum documento cobrindo esse caso, que representa potencialmente grande volume de consultas.
- 🕳️ **Carga danificada em trânsito:** O processo existe apenas no FAQ informal — sem procedimento formal (POL ou PROC).
- 🕳️ **Seguro de carga:** Mencionado apenas no FAQ, sem documento normativo.
- 🕳️ **Processo da Gestão de Riscos para cargas perigosas:** A política remete ao ramal 4500, mas não há procedimento documentado do que acontece depois.

Além disso, a NovaTech atualiza documentação mensalmente, por 3 áreas diferentes, sem processo unificado de revisão — o que significa que a base pode ficar desatualizada rapidamente após o go-live.

#### Impacto no negócio

O assistente passa a ser tão bom quanto a documentação que o alimenta. Se a documentação não for tratada como um ativo crítico do projeto, o investimento em IA retorna resultados abaixo do esperado.

#### Mitigação recomendada

- ✅ Mapear os **temas mais consultados** pelo atendimento e garantir que existam documentos formais cobrindo 100% deles antes do go-live.
- ✅ Definir um **responsável por cada domínio documental** (Operações, Comercial, Compliance) com SLA de atualização.
- ✅ Implementar um processo de **ingestão contínua**: quando um documento é atualizado no SharePoint, ele deve ser automaticamente reprocessado na base do assistente.

---

### 🎯 Risco 4 — Lacuna entre a expectativa da diretoria e o que a tecnologia entrega hoje

**Nível de severidade:** 🟠 Médio

**Probabilidade:** 🟠 Média

**Impacto no projeto:** Custo (expectativas mal calibradas geram pedidos de escopo fora do contrato) · Prazo (retrabalho para explicar limitações que deveriam ter sido alinhadas no kickoff)

#### O que é?

A diretoria da NovaTech tem como meta reduzir o tempo médio de busca de **12 para menos de 2 minutos por chamado**. Essa meta é ambiciosa e atingível — mas apenas se o assistente for entendido como uma **ferramenta de apoio à decisão**, não como um sistema que substitui totalmente o julgamento humano.

#### Expectativas que precisam ser calibradas

| Expectativa comum | Realidade da IA Generativa hoje |
|-------------------|--------------------------------|
| "O assistente sempre dá a resposta certa" | O assistente dá a melhor resposta com base nos documentos disponíveis — pode errar quando a documentação é ambígua, incompleta ou contraditória |
| "Basta ligar os documentos e funciona" | Documentação precisa ser revisada, estruturada e governada para que o assistente entregue qualidade |
| "O assistente vai substituir atendentes" | O assistente acelera o trabalho do atendente, mas o julgamento humano permanece necessário em casos complexos |
| "A qualidade vai ser estável ao longo do tempo" | Sem manutenção ativa da base documental, a qualidade degrada conforme a documentação envelhece |

#### Impacto no negócio

Expectativas não calibradas geram frustração e descrédito no produto — mesmo quando ele está funcionando dentro das suas capacidades reais.

#### Mitigação recomendada

- ✅ Apresentar à diretoria um **painel de confiança por domínio**: quais áreas têm documentação suficiente e quais ainda têm gaps.
- ✅ Estabelecer critérios claros de sucesso além do tempo médio (ex: taxa de respostas embasadas em documentos formais, taxa de escalações para humano).
- ✅ Comunicar que o projeto tem **fases de maturidade**: o assistente entrega valor crescente à medida que a documentação é enriquecida.

---

### 🌊 Risco 5 — Context Rot: degradação de qualidade quando o contexto fica grande demais

**Nível de severidade:** 🟠 Médio

**Probabilidade:** 🟡 Baixa a Média (aumenta conforme o volume documental e o uso em produção crescem)

**Impacto no projeto:** Qualidade (degradação silenciosa em produção — difícil de detectar sem monitoramento ativo) · Custo (ajustes contínuos no pipeline após o go-live não estão previstos como manutenção recorrente)

#### O que é?

Modelos de IA Generativa possuem um **orçamento de atenção** limitado — uma "janela de leitura" com capacidade máxima de texto que conseguem considerar de uma vez. Quando esse orçamento é disputado por muitos trechos de documentos, histórico de conversa e instruções do sistema, dois problemas surgem:

- **Context rot:** a IA começa a "perder o fio" das informações apresentadas no início da janela, priorizando o que está mais recente.
- **Lost in the middle:** informações posicionadas no meio de um contexto longo são processadas com menos atenção do que as do início ou do fim — mesmo que sejam as mais relevantes para a pergunta.

> 💡 **Analogia para o leitor não técnico:** É como pedir a um funcionário que leia 50 documentos ao mesmo tempo e depois responda uma pergunta. Ele provavelmente vai lembrar bem dos primeiros e dos últimos que leu, mas pode ignorar exatamente os que estavam no meio da pilha — que podem ser justamente os mais importantes.

#### No contexto da NovaTech

- A base documental tem ~1.250 fontes ao todo (800 documentos no SharePoint + 400 páginas no Confluence + 50 planilhas). Se o pipeline não for bem calibrado para selecionar apenas os trechos mais relevantes, o orçamento de atenção do modelo será desperdiçado com conteúdo irrelevante.
- A base já tem contradições entre versões. Se ambas as versões do PROC-042 forem carregadas no mesmo contexto, a IA pode priorizar a mais recente — ou, pelo efeito *lost in the middle*, usar a versão que estiver posicionada no início ou no fim da janela, independentemente de qual é a correta.
- Em sessões longas no Teams (múltiplas perguntas seguidas), o histórico da conversa cresce e compete com os documentos por espaço na janela, empurrando o conteúdo relevante para o meio — onde ele é menos processado.

#### Impacto no negócio

Respostas que eram corretas na fase de testes podem se tornar inconsistentes em produção, especialmente em consultas que envolvem múltiplos domínios (ex: devolução + frete especial + SLA do cliente ao mesmo tempo) ou em sessões de atendimento longas.

#### Mitigação recomendada

- ✅ O pipeline de RAG deve ser configurado para recuperar apenas os **3 a 5 trechos mais relevantes** por consulta — e posicioná-los no **início do contexto**, não no meio, para evitar o efeito *lost in the middle*.
- ✅ Versões obsoletas de documentos devem ser **removidas da base de busca** (não apenas arquivadas no SharePoint) e o pipeline deve registrar a data de vigência de cada trecho indexado.
- ✅ Criar um conjunto fixo de **20 a 30 perguntas de referência** cobrindo os domínios mais críticos (frete, devolução, SLA) e executá-las mensalmente contra o assistente em produção, comparando automaticamente com as respostas esperadas — qualquer desvio dispara revisão do pipeline.

---

## 📊 Resumo dos Riscos

| # | Risco | Severidade | Probabilidade | Impacto no projeto | Ação prioritária |
| --- | ------- | ------------ | --------------- | -------------------- | ------------------ |
| 1 | Alucinação | 🔴 Alto | 🟠 Média | Qualidade · Custo | Obrigar citação de fonte; resposta explícita quando sem cobertura |
| 2 | Documentação contraditória | 🔴 Alto | 🔴 Alta | Prazo · Qualidade | Revisão documental antes do go-live; alerta ao atendente |
| 3 | Dependência da qualidade documental | 🟠 Médio | 🔴 Alta | Prazo · Qualidade | Mapeamento de gaps; definir responsável documental por área |
| 4 | Expectativa vs. realidade | 🟠 Médio | 🟠 Média | Custo · Prazo | Calibração com a diretoria; critérios de sucesso mensuráveis |
| 5 | Context rot / lost in the middle | 🟠 Médio | 🟡 Baixa/Média | Qualidade · Custo | Pipeline calibrado; posicionamento correto dos chunks; perguntas de referência mensais |

---

## ✅ Considerações Finais

O projeto de assistente de IA da NovaTech tem potencial real de reduzir o tempo de consulta e padronizar as respostas do atendimento. Porém, **a qualidade do assistente é diretamente proporcional à qualidade da documentação que o alimenta**.

Os riscos listados não são impeditivos — todos têm mitigações viáveis dentro do escopo do projeto. O ponto de atenção é que **parte das mitigações é de responsabilidade da NovaTech** (revisão e governança documental), não apenas da DB1 (implementação técnica). Alinhar essas responsabilidades claramente no contrato e no plano do projeto é essencial para o sucesso.

> 📌 **Próximo passo recomendado:** Apresentar este documento à diretoria e ao time de Operações/Compliance/Comercial da NovaTech para validação e definição de responsáveis pelas mitigações prioritárias (riscos 2 e 3) antes do início do desenvolvimento.

---

## ❓ Perguntas ao Tech Lead antes de confirmar o cronograma de 3 meses

> Estas perguntas partem do entendimento de que **a qualidade do RAG depende do pipeline de dados, não apenas do modelo de IA**. Os riscos de prazo mais prováveis estão nas dependências de extração, governança documental e integração com o ecossistema Microsoft — não no modelo em si.

---

### Pergunta 1 — Extração e ingestão dos documentos-fonte

> **"Quanto tempo do cronograma está reservado exclusivamente para o pipeline de extração e ingestão — antes de qualquer linha de código do assistente? Considerando que ~15% da base são PDFs escaneados (OCR necessário), que vários documentos têm tabelas complexas e que as planilhas do Comercial têm fórmulas interdependentes, o que acontece com a qualidade das respostas se a extração de texto dessas fontes ficar para a última semana?"**

**Por que essa pergunta importa:**
A qualidade do RAG depende diretamente da qualidade do texto extraído. Um chunking feito sobre texto mal extraído (OCR errado, tabela virada em coluna única, fórmula perdida) produz respostas erradas mesmo com o melhor modelo disponível. Se esse trabalho não tiver uma fatia explícita do cronograma — com tempo para validação —, será a primeira coisa cortada quando o prazo apertar.

---

### Pergunta 2 — Dependência de governança documental fora do nosso controle

> **"O pipeline consegue funcionar com documentos contraditórios na base — como o PROC-042 v1 e v2 que coexistem sem hierarquia —, ou precisamos que a NovaTech resolva a contradição antes de indexarmos? Qual é o impacto no cronograma se a NovaTech não entregar a curadoria documental até a semana X do projeto?"**

**Por que essa pergunta importa:**
Esse é um risco de dependência externa que o cronograma provavelmente não reflete. A decisão de qual versão prevalece não é técnica — é da Diretoria Comercial ou de Operações da NovaTech. Se o projeto avançar sem essa definição, o assistente entregará respostas inconsistentes em produção e o problema será atribuído à IA, não à documentação.

---

### Pergunta 3 — Integração com o ecossistema Microsoft e aprovações de segurança

> **"A integração com o Teams e o SharePoint já tem um responsável técnico do lado da NovaTech? Há previsão de revisão de segurança ou aprovação de TI corporativa para provisionar o Azure AI Search e dar acesso ao SharePoint? Qual é o caminho crítico caso essa aprovação demore mais do que o previsto?"**

**Por que essa pergunta importa:**
Em ambientes corporativos Microsoft, provisionar serviços Azure e conectar ao SharePoint frequentemente exige aprovação do time de segurança e TI da empresa cliente — o que pode levar dias ou semanas. Se isso não estiver mapeado como dependência no cronograma, o go-live pode chegar com o assistente pronto mas sem acesso aos documentos reais.
