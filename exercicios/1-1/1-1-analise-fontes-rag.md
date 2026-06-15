# 📂 Análise de Fontes — Desafios para o Pipeline de RAG (NovaTech)

**Projeto:** Assistente de Atendimento com IA Generativa
**Cliente:** NovaTech
**Responsável:** DB1
**Data:** Junho/2026

---

## 📋 Sobre este documento

Este documento analisa cada tipo de fonte documental da NovaTech sob a ótica do pipeline de RAG (*Retrieval-Augmented Generation*): o mecanismo que recupera trechos relevantes de documentos para responder às perguntas dos atendentes.

Para cada tipo de fonte são descritos: o desafio técnico de processamento, o impacto direto na qualidade das respostas geradas, e a estratégia de tratamento recomendada.

> 💡 **Para o leitor não técnico:** Um pipeline de RAG funciona como um bibliotecário que, ao receber uma pergunta, localiza os trechos mais relevantes da documentação e os entrega ao assistente de IA para formular a resposta. A qualidade da resposta depende diretamente de quão bem o bibliotecário conseguiu *ler e organizar* cada tipo de documento. Se o documento chegou "bagunçado" para o sistema, a resposta sairá bagunçada — independentemente de quão inteligente seja a IA.

---

## 🗂️ Mapa das fontes da NovaTech

| Fonte | Volume | Exemplos na base da NovaTech |
|-------|--------|------------------------------|
| PDFs com tabelas complexas | ~800 documentos (SharePoint) | SLA-2024 (tabela de SLA por tier), PROC-042 (tabelas de multiplicadores de frete) |
| PDFs escaneados (OCR) | Subconjunto do SharePoint (~15% estimado) | Documentos físicos digitalizados, contratos mais antigos |
| Wiki com links internos (Confluence) | ~400 páginas | Procedimentos operacionais com links cruzados entre etapas |
| Planilhas com fórmulas (Excel) | ~50 arquivos | Tabela mensal de frete-base, cálculos de multiplicadores regionais |

---

## 1. 📊 PDFs com Tabelas Complexas

### O desafio para o pipeline de RAG

PDFs com tabelas são um dos formatos mais problemáticos para extração de texto. A estrutura visual de uma tabela (linhas, colunas, células mescladas) é representada no PDF como coordenadas de posicionamento, não como dados estruturados. Ao extrair o texto, a maioria das ferramentas serializa a tabela de forma linear — coluna por coluna ou linha por linha —, destruindo a relação entre cabeçalho e valor.

**Exemplo real na NovaTech — SLA-2024:**

A tabela de SLA tem esta estrutura:

| Métrica | Gold | Silver | Standard |
|---------|------|--------|----------|
| Primeira resposta (geral) | 2h úteis | 4h úteis | 8h úteis |
| Resolução (geral) | 24h úteis | 48h úteis | 72h úteis |

Após extração ingênua de um PDF, o texto pode virar:

```
Métrica Gold Silver Standard Primeira resposta (geral) 2h úteis 4h úteis 8h úteis Resolução (geral) 24h úteis 48h úteis 72h úteis
```

O contexto da associação "Gold → 2h" se perde. O modelo passa a receber texto sem estrutura, aumentando o risco de misturar valores entre tiers.

**Problema adicional — tabelas de 15+ colunas:**
As tabelas de frete têm mais de 15 colunas (rotas, pesos, regiões). Quando achatadas em texto plano, se tornam incompreensíveis para o sistema de busca semântica, que não consegue associar corretamente "qual é o multiplicador do Norte para carga acima de 3.000kg".

### Impacto na qualidade das respostas

- ❌ O assistente pode retornar o valor de um tier errado (ex: dizer que o Silver tem resposta em 2h quando o correto é 4h).
- ❌ Perguntas sobre cálculo de frete específico (combinação de região + peso) têm alta probabilidade de resposta incorreta.
- ❌ Chunks gerados de tabelas mal extraídas têm baixa semelhança semântica com a pergunta, resultando em retrieval pobre — o chunk relevante não é recuperado.

### Estratégia de tratamento

1. **Usar extração estruturada de tabelas** em vez de extração de texto puro. Ferramentas como Azure Document Intelligence (disponível no ambiente Microsoft da NovaTech) ou `pdfplumber` identificam a estrutura tabular e exportam como CSV/JSON antes do chunking.

2. **Converter tabelas para Markdown estruturado** antes de criar chunks. A representação em Markdown mantém o relacionamento cabeçalho-valor de forma legível por modelos de linguagem:
   ```
   SLA Gold — Primeira resposta: 2h úteis | Resolução: 24h úteis
   SLA Silver — Primeira resposta: 4h úteis | Resolução: 48h úteis
   ```

3. **Criar um chunk por grupo de linhas relacionadas** (não um único chunk para a tabela inteira, e não uma linha isolada). Uma única linha como "Gold: 2h úteis" tem ~10 tokens — pequeno demais para gerar um embedding semântico preciso. O chunk deve incluir o cabeçalho da tabela + a linha relevante + uma linha acima e abaixo para contexto: "SLA por tier — Gold: resposta em 2h úteis, resolução em 24h úteis | Silver: resposta em 4h úteis, resolução em 48h úteis." Isso mantém a relação entre tiers sem explodir o tamanho do chunk. Alvo: 150–300 tokens por grupo de linhas de tabela (subconjunto da faixa geral de 400–600 tokens, justificado pela alta densidade informacional de tabelas).

4. **Validar a extração** comparando o número de células antes e depois do processamento — divergência indica que a tabela foi perdida.

---

## 2. 🖨️ PDFs Escaneados (OCR necessário)

### O desafio para o pipeline de RAG

PDFs escaneados são imagens digitalizadas de documentos físicos. Não contêm texto algum — apenas pixels. Para extrair o texto, é necessário aplicar OCR (*Optical Character Recognition*), que analisa a imagem e tenta identificar os caracteres.

O problema: OCR não é perfeito. A qualidade do resultado depende da resolução da digitalização, da qualidade do documento original (manchas, dobras, caneta sobre texto), e do tipo de conteúdo (tabelas, cabeçalhos manuscritos, fontes não convencionais).

**Erros comuns de OCR com impacto crítico na NovaTech:**

| Texto original | OCR pode produzir | Impacto |
|----------------|-------------------|---------|
| `7 dias úteis` | `1 dias úteis` | Prazo de devolução errado |
| `classe 1 a 6` | `classe l a 6` | Classificação de carga perigosa incorreta |
| `R$ 100.000` | `R$ 100,000` | Valor de referência alterado |
| `ramal 4500` | `ramal 4500` (pode ser `4$00` em documentos de baixa qualidade) | Contato errado |

Além disso, layouts de duas colunas — comuns em contratos e procedimentos formais — podem ser lidos em ordem errada pelo OCR (misturando coluna esquerda e direita).

### Impacto na qualidade das respostas

- ❌ Erros de OCR em números e datas corrompem silenciosamente informações críticas. O sistema não sabe que houve erro — ele indexa o texto errado com confiança total.
- ❌ O assistente responde com base no texto corrompido, e a resposta parece plausível (vem de um documento citado), tornando o erro difícil de detectar.
- ❌ Documentos físicos mais antigos (que podem ter as regras originais de contratos legados) são os mais propensos a problemas — exatamente os documentos que teriam valor como referência histórica.

### Estratégia de tratamento

1. **Inventariar e priorizar PDFs escaneados** antes de iniciar o pipeline. Classificar por criticidade (documentos normativos > documentos de apoio) e por qualidade visual (alta/baixa resolução).

2. **Usar OCR com validação de confiança por token.** Ferramentas como Azure Document Intelligence retornam um score de confiança por palavra reconhecida. Palavras com confiança abaixo de 85% devem ser sinalizadas para revisão humana antes da indexação.

3. **Não indexar documentos escaneados com qualidade insuficiente** sem revisão. É melhor o assistente dizer "não encontrei essa informação" do que responder com texto corrompido.

4. **Criar metadado de origem** em cada chunk: `"tipo_extracao": "ocr"`. Isso permite que o sistema alerte o atendente quando a resposta vier de um documento digitalizado, incentivando confirmação manual em casos críticos.

5. **Planejar reprocessamento periódico** à medida que a qualidade das digitalizações melhorar (ex: quando a NovaTech re-digitalizar documentos com scanner de maior resolução).

---

## 3. 🔗 Wiki com Links Internos (Confluence)

### O desafio para o pipeline de RAG

Wikis corporativas como o Confluence organizam o conhecimento em rede: uma página frequentemente referencia outras páginas por meio de links internos, macros e inclusions. O conteúdo de uma página, isolado do seu contexto de rede, pode ser incompleto ou ambíguo.

**Problema específico na NovaTech — dependência de contexto cross-página:**

Uma página de procedimento no Confluence pode conter:

```
Para processar a devolução, siga o fluxo descrito em [Procedimento de Devolução → Cargas Especiais].
O prazo aplicável está na [Tabela de SLA por Tier].
```

Quando esse chunk é extraído isoladamente para o RAG, ele contém apenas referências a outras páginas, não o conteúdo em si. O modelo recebe o chunk, tenta responder sobre prazo de devolução, mas não tem o conteúdo da página vinculada — e pode alucinar ou dizer que não encontrou a informação.

**Problema adicional — macros customizadas do Confluence:**

Macros como `{excerpt}`, `{include}`, `{status}` e `{jira}` são renderizadas visualmente no Confluence, mas exportam como código bruto em texto plano:

```
{status:colour=Red|title=Em revisão} {include:Política de Devolução|nopanel=true}
```

Esse texto sem sentido é indexado como parte do chunk, poluindo o conteúdo semântico e reduzindo a precisão da busca.

### Impacto na qualidade das respostas

- ❌ Chunks que são apenas referências a outras páginas geram respostas vazias ou alucinadas — o modelo não tem o conteúdo, mas tenta responder assim mesmo.
- ❌ Macros exportadas como código bruto corrompem o embedding semântico dos chunks, fazendo com que eles não sejam recuperados para perguntas relevantes.
- ❌ A estrutura em rede do Confluence significa que a mesma informação pode estar fragmentada em 3-4 páginas, exigindo que o retrieval recupere todas elas para uma resposta completa — o que raramente acontece com um único query de similaridade.

### Estratégia de tratamento

1. **Resolver links internos com cautela — não incluir o conteúdo completo das páginas linkadas.** Incluir o texto integral de todas as páginas referenciadas dentro de um único chunk pode gerar chunks de 5.000–10.000 tokens, destruindo a precisão do retrieval. A estratégia correta é: (a) indexar cada página como seus próprios chunks independentes; (b) adicionar ao chunk de origem um resumo de uma frase do que a página linkada contém — não o conteúdo completo; (c) garantir que o retrieval recupere chunks de múltiplas páginas quando necessário (multi-hop retrieval). Exemplo: em vez de embutir a tabela SLA completa no chunk de procedimento, adicionar: `"Para SLAs por tier, ver [SLA-2024, seção 2 — chunk indexado separadamente]"`.

2. **Pré-processar e remover macros** usando a API do Confluence (que exporta conteúdo em formato limpo) em vez de exportar HTML ou PDF. A API REST do Confluence permite extrair conteúdo em formato storage (XML) que separa metadado de conteúdo textual.

3. **Indexar páginas com seus metadados de hierarquia** (espaço > seção > página). Isso permite que o retrieval filtre por domínio (ex: "apenas páginas do espaço Operações") antes da busca semântica.

4. **Criar chunks com contexto explícito de localização:** em vez de apenas o texto da seção, incluir no início do chunk: `[Confluence > Operações > Devoluções > Cargas Especiais]` — assim o modelo sabe de onde vem a informação mesmo sem ver a estrutura da wiki.

5. **Monitorar páginas "órfãs"** (sem links de entrada) e páginas desatualizadas (sem edição há mais de 6 meses), pois frequentemente contêm informações obsoletas que não foram formalmente arquivadas.

---

## 4. 🧮 Planilhas com Fórmulas (Excel)

### O desafio para o pipeline de RAG

Planilhas Excel são estruturas de dados bidimensionais onde o valor final de uma célula pode depender de outras células, abas ou planilhas externas. Quando uma planilha é extraída para texto plano, as fórmulas são perdidas — o sistema vê apenas os valores calculados (ou erros `#REF!` se a planilha não estiver com todos os dados carregados).

**Problema crítico na NovaTech — planilha de frete-base mensal:**

A tabela de frete referenciada nos procedimentos (`\\novatech-fs\comercial\tabelas\frete-base-AAAAMM.xlsx`) é a base do cálculo de todos os fretes especiais:

```
Valor do frete = Valor base × Multiplicador regional × Fator de peso
```

O "Valor base" vem dessa planilha. Se o pipeline extrai os valores de uma versão de janeiro, mas os fretes estão sendo calculados em junho, o assistente responderá com valores desatualizados — sem saber que estão errados.

**Problema adicional — fórmulas interdependentes:**

Células com `=SE(B3>500; B3*C5*D2; 0)` exportam apenas o resultado numérico. O contexto da fórmula — que explica as condições e relações entre variáveis — é perdido. Se o atendente perguntar "como o frete é calculado para 700kg?", o assistente pode ter o número correto mas não conseguir explicar o raciocínio por trás dele.

**Exemplo de extração problemática — PROC-042:**

| Situação | Planilha original | Texto extraído |
|----------|------------------|----------------|
| Frete Sul, 600kg | `=B_BASE*1.3*1.0` → R$ 850,00 | `850` (sem contexto) |
| Frete Norte, 2.000kg | `=B_BASE*1.8*1.15` → R$ 2.070,00 | `2070` (sem contexto) |

O modelo recebe `850` e `2070` sem saber que são resultados de fórmulas com parâmetros específicos.

### Impacto na qualidade das respostas

- ❌ Valores extraídos de planilhas ficam desatualizados toda vez que a planilha é atualizada — e a NovaTech atualiza a tabela de frete-base mensalmente. Sem reindexação automática, o assistente responde com valores do mês anterior.
- ❌ O assistente não consegue explicar como chegou ao valor calculado, apenas citar o resultado — o que é insuficiente quando o cliente questiona o cálculo.
- ❌ Fórmulas com erros (`#REF!`, `#N/A`) são indexadas como texto de erro, poluindo os chunks e potencialmente sendo recuperados como se fossem conteúdo válido.

### Estratégia de tratamento

1. **Não indexar planilhas diretamente.** Em vez disso, criar documentos de referência em Markdown que representem o conteúdo das planilhas de forma legível e contextualizada — como os documentos PROC-042 e SLA-2024 já fazem para as tabelas principais.

2. **Para planilhas de atualização frequente** (como a tabela mensal de frete-base), implementar um processo automatizado de conversão: a cada atualização da planilha no SharePoint, um script extrai os valores relevantes, gera um documento Markdown com data de vigência e reindexia apenas esse documento.

3. **Preservar o contexto das fórmulas** criando chunks explicativos: em vez de indexar o valor `850`, indexar: `"Frete Sul, 600kg (outubro/2024): R$ 850,00. Calculado como: R$ 650 (valor base) × 1,3 (multiplicador Sul) × 1,0 (fator 500–1.000kg)."` Isso permite ao assistente explicar o cálculo.

4. **Criar metadado de vigência** em cada chunk derivado de planilha: `"vigencia": "2024-10"`. Quando a data de vigência estiver vencida, o sistema pode alertar o atendente de que a informação pode estar desatualizada.

5. **Excluir da indexação** células de suporte interno (células auxiliares de cálculo, metadados de controle) e focar apenas nas células de conteúdo que o atendente realmente precisaria consultar.

---

## 📊 Resumo Comparativo — Impacto por Tipo de Fonte

| Tipo de fonte | Principal risco de extração | Impacto na resposta | Estratégia-chave |
|---------------|----------------------------|---------------------|------------------|
| 📊 PDFs com tabelas | Destruição da estrutura tabular | Valores trocados entre linhas/colunas (ex: SLA Gold vs Silver) | Extração estruturada + chunk por linha |
| 🖨️ PDFs escaneados | Erros silenciosos de OCR | Números e datas corrompidos sem sinalização | OCR com score de confiança + metadado de origem |
| 🔗 Wiki com links | Chunks sem contexto + macros como ruído | Respostas incompletas ou alucinadas | Resolução de links + remoção de macros + hierarquia nos chunks |
| 🧮 Planilhas | Valores sem contexto + desatualização mensal | Cálculos corretos mas inexplicáveis + valores vencidos | Conversão para Markdown documentado + reindexação automática |

---

## 5. 🔢 Estimativa do tamanho da base em tokens

Antes de definir qualquer estratégia de retrieval, é preciso entender a escala do problema: quantos tokens a base da NovaTech representa no total, e o que isso significa na prática para o pipeline.

> 💡 **Regra prática utilizada:** 1 token ≈ 0,75 palavras (padrão OpenAI). Ou seja: **tokens = palavras ÷ 0,75**. Um texto de 750 palavras (aproximadamente uma página densa) gera cerca de 1.000 tokens.

### Cálculo por fonte

**📊 PDFs no SharePoint**

| Parâmetro | Valor |
|-----------|-------|
| Quantidade de documentos | ~800 |
| Média de páginas por documento | 10 páginas |
| Média de palavras por página | ~250 palavras |
| Total de palavras | 800 × 10 × 250 = **2.000.000 palavras** |
| Total de tokens | 2.000.000 ÷ 0,75 = **~2.667.000 tokens** |

**🔗 Wiki do Confluence**

| Parâmetro | Valor |
|-----------|-------|
| Quantidade de páginas | ~400 |
| Média de palavras por página | 1.500 palavras |
| Total de palavras | 400 × 1.500 = **600.000 palavras** |
| Total de tokens | 600.000 ÷ 0,75 = **~800.000 tokens** |

**🧮 Planilhas Excel**

| Parâmetro | Valor |
|-----------|-------|
| Quantidade de planilhas | ~50 |
| Estimativa de conteúdo textual útil por planilha | **Incerto: 200–2.000 palavras** (depende do tipo de planilha — veja nota abaixo) |
| Total de palavras (estimativa central) | 50 × 800 = **40.000 palavras** |
| Total de tokens | 40.000 ÷ 0,75 = **~53.000 tokens** |

> ⚠️ **Nota — alta incerteza nesta estimativa:** Planilhas de logística têm perfis muito distintos. Uma planilha de tabela de frete com 500 rotas × 8 faixas de peso tem ~4.000 células de dados, mas 90% são números sem contexto textual — o conteúdo semântico útil pode ser 200 palavras (apenas cabeçalhos e rótulos). Já uma planilha de controle operacional com comentários em células e abas descritivas pode ter 3.000 palavras de conteúdo relevante. **Recomendação:** amostrar 5–10 planilhas reais da NovaTech antes de refinar essa estimativa. O impacto no total da base é pequeno (planilhas representam <2% do total estimado), mas o custo de processamento pode ser desproporcional se a estratégia de conversão para Markdown for manual.

### Total da base

| Fonte | Tokens estimados |
|-------|-----------------|
| PDFs (SharePoint) | ~2.667.000 |
| Wiki (Confluence) | ~800.000 |
| Planilhas | ~53.000 |
| **TOTAL** | **~3.520.000 tokens (~3,5M)** |

> ⚠️ **Margem de erro:** A estimativa de PDFs assume 250 palavras por página, mas documentos técnicos de logística com tabelas de 15+ colunas, fluxogramas e imagens embutidas têm densidade textual menor — possivelmente 120–180 palavras de texto real por página. Isso significa que a estimativa de ~2,7M tokens para PDFs pode estar **50–100% acima da realidade** (range realista: 1,3M–2,7M tokens). O total da base tem intervalo de confiança de **~2,1M a ~3,5M tokens**. Para o dimensionamento da infraestrutura de embedding, usar o teto.

### O que esse número significa

A base completa da NovaTech tem cerca de **3,5 milhões de tokens**. O GPT-4o tem uma janela de contexto de 128.000 tokens. Isso significa que a base é **27× maior do que o que qualquer modelo consegue ler de uma vez** — e isso é exatamente o motivo pelo qual RAG existe.

O sistema nunca vai "ler tudo" para responder uma pergunta. Ele vai selecionar, a cada query, apenas uma fração minúscula da base — os chunks mais relevantes — e entregar ao modelo apenas esses trechos. **A qualidade dessa seleção é o coração do sistema.**

---

## 6. 📐 Análise de orçamento de contexto

### Quanto espaço temos por query?

Com o GPT-4o (128K tokens de janela), o orçamento disponível para cada pergunta do atendente é distribuído assim:

| Componente | Tokens consumidos |
|------------|------------------|
| System prompt + guardrails + instruções | ~2.000 tokens |
| Histórico da conversa (em sessões longas no Teams) | 500–5.000 tokens (variável) — **ver nota abaixo** |
| Pergunta do atendente | ~50–100 tokens |
| **Disponível para chunks de documentos** | **~121.000–125.500 tokens** |

Matematicamente, com chunks de ~500 tokens, cabem até **242–251 chunks por query**.

### Por que não usar todos os 242 chunks disponíveis?

Porque espaço na janela de contexto ≠ atenção do modelo. Há dois fenômenos que limitam a quantidade útil de chunks:

**Fenômeno 1 — Lost in the Middle:**
Pesquisas com modelos de linguagem demonstram que a atenção do modelo é distribuída de forma desigual ao longo do contexto. Informações posicionadas no **início** e no **fim** da janela recebem significativamente mais peso do que as posicionadas no **meio**. Com 242 chunks, os chunks do intervalo 10–232 estão todos no "meio" — e têm alta probabilidade de serem subponderados.

```
Atenção do modelo ao longo do contexto:

Alta  ████                                                    ████
      ████                                                    ████
Média ████  ████████████████████████████████████████████████  ████
      ████  ████████████████████████████████████████████████  ████
Baixa ████  ████████████████████████████████████████████████  ████
      [início]          [meio — zona de esquecimento]         [fim]
```

Se o chunk com a informação crítica cair no meio de um contexto com 200+ chunks, o modelo pode desconsiderá-lo mesmo que tenha sido recuperado corretamente.

**Fenômeno 2 — Diluição semântica:**
Quanto mais chunks irrelevantes estão no contexto junto com o chunk correto, maior a chance de o modelo se distrair com informações tangenciais e gerar uma resposta que mistura várias fontes de forma incoerente.

No caso da NovaTech: se PROC-042 v1 e v2 estiverem ambas no contexto (em chunks diferentes), o modelo pode combinar multiplicadores das duas versões na mesma resposta — exatamente a contradição identificada como risco crítico.

### Orçamento recomendado por query

| Componente | Tokens alocados | Justificativa |
|------------|----------------|---------------|
| System prompt + guardrails | 2.000 | Fixo |
| Histórico da conversa | Máximo 2.000 (com estratégia de compressão — ver nota) | Preservar contexto crítico; limitar ruído |
| Pergunta do atendente | ~100 | Fixo |
| **Chunks de documentos** | **3–5 chunks × 500 tokens = 1.500–2.500 tokens** | Evitar *lost in the middle* |
| **Total utilizado por query** | **~5.600–6.600 tokens** | Menos de 6% da janela disponível |

Usar apenas 6% da janela pode parecer desperdício — mas é a estratégia que maximiza a qualidade das respostas para o perfil de perguntas da NovaTech.

> ⚠️ **Nota — histórico da conversa não é só custo:** Truncar o histórico a 2.000 tokens resolve o problema de orçamento, mas cria um risco de contexto perdido. Em um atendimento real no Teams, o atendente pode informar no início da sessão que "o cliente é Gold, carga de 800kg" e fazer várias perguntas subsequentes que assumem esse contexto. Se o histórico for truncado, o assistente pode perguntar novamente ou responder sem considerar o tier do cliente.
>
> **Estratégia recomendada:** em vez de truncar o histórico linearmente (descartando as mensagens mais antigas), usar **compressão semântica do histórico** — resumir as mensagens mais antigas em um bloco de "contexto da sessão" de ~200 tokens: `"Sessão atual: cliente Gold, carga 800kg, rota SP→Manaus. Perguntas anteriores: prazo de frete (respondido), documentação necessária (respondida)."` Isso preserva o contexto crítico sem acumular tokens brutos.

---

## 7. 🎯 Estratégia de chunking recomendada

### Qual é o perfil de perguntas do atendente?

Para definir a estratégia de chunking, é preciso entender como o atendente vai usar o sistema. Com base no cenário da NovaTech, as perguntas se dividem em dois perfis:

**Perfil A — Consulta pontual (~60% das perguntas estimadas — ver nota):**
> "Qual o prazo de devolução?"
> "Qual o SLA do cliente Gold para incidentes críticos?"
> "Qual o multiplicador de frete para a região Norte?"

Essas perguntas têm uma única resposta em um único trecho do documento. Precisam de um chunk pequeno, preciso e com alta densidade de informação relevante.

**Perfil B — Consulta multi-domínio (~40% das perguntas — ver nota):**
> "Cliente Gold, carga de 700kg para Manaus, qual o prazo e o custo total?"
> "Posso devolver carga perigosa? Qual o SLA para esse chamado?"

Essas perguntas cruzam múltiplos documentos. Precisam de 3–5 chunks de domínios diferentes sendo recuperados e compostos corretamente pelo modelo.

> ⚠️ **Nota — a proporção 80/20 original era otimista:** Em atendimento de logística, perguntas raramente são isoladas. O atendente frequentemente combina tipo de cliente + tipo de carga + destino + prazo em uma única consulta. Com base no cenário da NovaTech (320 chamados/dia, temas de frete + devolução + SLA entrelaçados), a proporção mais realista é **60% pontual / 40% multi-domínio**. Isso é relevante para a estratégia de retrieval: o sistema precisa ser robusto em composição multi-chunk, não apenas em consultas simples.

### Estratégia recomendada: chunking semântico por seção, com tamanho de 400–600 tokens

**Por que 400–600 tokens (e não chunks maiores ou menores)?**

- **Menor que 400 tokens:** chunks muito pequenos perdem contexto de interpretação. Uma seção que diz "exceto cargas perigosas (ver seção 3.2)" precisa incluir o que está na seção 3.2 para ser útil — um chunk de 200 tokens pode cortar isso.
- **Maior que 600 tokens:** chunks grandes reduzem a precisão do retrieval (a busca semântica fica menos acurada quando o chunk tem muitos assuntos) e deixam menos espaço para trazer 3–5 chunks por query.
- **400–600 tokens:** equilibra contexto suficiente com precisão de retrieval. Corresponde aproximadamente a uma seção completa de um procedimento da NovaTech.

**Regras de chunking por tipo de pergunta:**

| Tipo de conteúdo | Estratégia de chunking | Exemplo |
|-----------------|------------------------|---------|
| Regras e prazos (POL, PROC) | 1 chunk por seção/subseção numerada | "Seção 3.1 — Prazo geral: 7 dias úteis..." |
| Tabelas de SLA | 1 chunk por tier × tipo de chamado | "SLA Gold — Chamados gerais: resposta 2h, resolução 24h" |
| Tabelas de multiplicadores | 1 chunk por linha (região + fator) | "Multiplicador Norte: 1,8 (PROC-042-v2, nov/2023)" |
| Procedimentos com etapas | 1 chunk por procedimento completo (manter sequência) | "Procedimento de devolução: etapas 1 a 5..." |
| FAQ | 1 chunk por item, com marcação de fonte informal | "FAQ-08 [FONTE NÃO FORMAL]: ..." |

### Como o posicionamento dos chunks evita o lost in the middle

Para perguntas do Perfil A (consulta pontual), a estratégia é:

```
[System prompt — ~2.000 tokens]
[Chunk mais relevante — ~500 tokens]  ← POSIÇÃO 1: máxima atenção
[Pergunta do atendente — ~100 tokens]  ← POSIÇÃO FINAL: máxima atenção
```

Para perguntas do Perfil B (multi-domínio), com 3–5 chunks:

```
[System prompt — ~2.000 tokens]
[Chunk principal (domínio da pergunta) — ~500 tokens]  ← POSIÇÃO 1
[Chunks secundários (contexto complementar) — ~500 tokens cada]
[Chunk de suporte — ~500 tokens]
[Pergunta do atendente — ~100 tokens]  ← POSIÇÃO FINAL
```

O chunk mais crítico vai **sempre no início** — logo após o system prompt — onde recebe a maior atenção do modelo. A pergunta do atendente vai **sempre no final** — onde também recebe alta atenção, ancorando o que o modelo deve responder.

### Regras adicionais para o retrieval

- **Nunca indexar dois chunks contraditórios do mesmo domínio simultaneamente.** Se PROC-042 v1 e v2 estiverem ambas indexadas, o retrieval deve retornar apenas a versão marcada como vigente. A versão obsoleta deve ser arquivada fora do índice principal.
- **Limitar a 5 chunks por query** mesmo que o orçamento de tokens permita mais — o ganho de qualidade acima de 5 chunks é marginal, e o risco de *lost in the middle* cresce exponencialmente.
- **Incluir metadado de fonte e data no início de cada chunk:** `[POL-001 v3.1 | jan/2024]` — isso ajuda o modelo a citar a fonte correta e a priorizar documentos mais recentes quando houver conflito.

- **Usar overlap entre chunks adjacentes (~50–100 tokens).** Quando um documento é dividido em chunks sequenciais, informação crítica pode cair exatamente na fronteira entre dois chunks — e nenhum dos dois a captura completamente. O overlap replica os últimos 50–100 tokens do chunk anterior no início do próximo, garantindo que nenhuma fronteira corte uma regra no meio. Exemplo: se a seção 3.1 termina com "exceto para as categorias listadas na seção 3.2" e o chunk termina aí, o atendente recebe uma resposta incompleta. Com overlap, o chunk seguinte começa com esse trecho de transição, mantendo a continuidade.

---

## ⚠️ Implicação para o cronograma do projeto

A análise acima mostra que **o pipeline de extração e preparação de dados é uma fase crítica do projeto** — não apenas um passo técnico intermediário.

Estimar que "os documentos serão carregados no sistema" sem detalhar o tratamento por tipo de fonte é um risco de prazo. Os quatro tipos de fonte da NovaTech exigem abordagens diferentes, com ferramentas, validações e dependências distintas.

> 📌 **Recomendação:** Reservar explicitamente no cronograma de 3 meses ao menos 3–4 semanas dedicadas ao pipeline de extração e validação de qualidade, com testes de acurácia por tipo de fonte, antes de iniciar o desenvolvimento do assistente em si.

### Risco de deriva documental — gap não coberto pelas estratégias por tipo de fonte

As estratégias descritas nas seções 1–4 cobrem o **problema de ingestão inicial**. Há um risco adicional que a análise original não tratou explicitamente: **o que acontece quando os documentos são atualizados após o go-live?**

A NovaTech atualiza documentação mensalmente, por 3 áreas sem processo unificado. A estratégia de reindexação automática foi mencionada apenas para planilhas. Para PDFs e wiki — que representam 99% do volume da base — o documento estava silencioso.

| Fonte | Risco de deriva | Estratégia de reindexação necessária |
|-------|----------------|--------------------------------------|
| PDFs no SharePoint | Alto: qualquer atualização gera nova versão do arquivo | Webhook no SharePoint que detecta alterações e dispara reprocessamento do arquivo modificado |
| Wiki no Confluence | Médio: páginas são editadas continuamente, sem versionamento formal | Polling diário via API do Confluence (`/rest/api/content?lastModified>hoje-1d`), reindexando páginas alteradas |
| Planilhas | Alto: atualização mensal prevista | Webhook no SharePoint (já mencionado) |

Sem essa automação, a base de conhecimento do assistente fica desatualizada silenciosamente — e o assistente continuará respondendo com base na versão antiga sem nenhum alerta para o atendente.

---

## ✅ Considerações Finais

Os quatro desafios técnicos têm soluções conhecidas e viáveis no ecossistema Microsoft (Azure Document Intelligence, API do Confluence, scripts de conversão de planilhas). O ponto de atenção é que **cada solução adiciona tempo e complexidade ao pipeline de dados**, e esse tempo precisa estar no cronograma.

> ⚠️ **Revisão de afirmação anterior:** A versão inicial deste documento afirmava que "nenhum dos desafios é bloqueante". Essa afirmação é parcialmente incorreta. A contradição entre PROC-042 v1 e v2 — dois documentos com multiplicadores de frete diferentes, ambos ativos no SharePoint sem hierarquia definida — **pode ser bloqueante para o go-live** se a NovaTech não resolver antes da indexação. Não há solução puramente técnica para uma contradição documental que é, na sua raiz, uma decisão de negócio (qual versão vige). O pipeline pode sinalizar a contradição, mas não pode resolvê-la. Esse risco precisa ser comunicado como dependência crítica do cliente.

> ⚠️ **Revisão de estimativa:** A proporção de PDFs escaneados estimada em ~15% pode ser conservadora para uma empresa de logística com mais de 15 anos de operação. Contratos com transportadoras, licenças ANTT, termos aditivos e documentos de segurança frequentemente existem apenas em formato físico digitalizado. O inventário real pode revelar 25–40% de PDFs escaneados — o que afeta diretamente o cronograma do OCR e a estimativa de custo do Azure Document Intelligence.

A NovaTech tem uma vantagem: parte da documentação mais crítica (PROC-042, SLA-2024, POL-001) já existe em formato Markdown com estrutura clara. Começar o pipeline por esses documentos permite validar a arquitetura de RAG rapidamente, antes de enfrentar os desafios dos PDFs escaneados e planilhas. Essa sequência também permite que os testes de qualidade do retrieval comecem antes de toda a base estar indexada — o que é essencial num prazo de 3 meses.
