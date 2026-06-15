# 📧 Elaboração de E-mail — Resposta ao Diretor (NovaTech)

**Exercício:** 1-2
**Cenário:** Assistente de IA para atendimento — NovaTech
**Contexto:** O diretor demonstrou entusiasmo com a proposta e perguntou: *"Se o assistente vai ler todos os nossos documentos, por que ele pode errar? E como saberemos se o projeto está funcionando?"*

---

## Rascunho do E-mail

---

**Para:** [Diretor — NovaTech]
**De:** Ageu Machado — DB1
**Assunto:** Re: Assistente de IA — Respostas às suas perguntas sobre funcionamento e critérios de sucesso

---

Olá, [Nome do Diretor],

Fico muito feliz com o entusiasmo da sua equipe em relação ao projeto — e as suas perguntas são exatamente as que um bom patrocinador deve fazer antes do início. Vou responder com a honestidade e clareza que o projeto merece.

---

### Por que o assistente pode errar, mesmo lendo todos os documentos?

Pense no assistente de IA como um **especialista muito bem-lido, mas que raciocina por probabilidade** — não como uma calculadora que consulta uma tabela e devolve o valor exato.

Quando o assistente recebe uma pergunta, ele não "faz uma busca" como o Google. Ele lê os trechos de documentos mais relevantes e, com base neles, **calcula qual é a resposta mais provável**. Na maioria das vezes, essa resposta é correta. Mas existem dois cenários em que ele pode errar:

1. **Quando o documento não existe ou está incompleto:** Se ninguém na NovaTech documentou a regra de frete para cargas abaixo de 500kg, o assistente não tem base para responder. Nesse caso, ele pode simplesmente dizer "não encontrei essa informação" — mas apenas se for bem configurado para isso. Sem essa configuração, ele pode "inferir" uma resposta com base no que parece razoável, e essa resposta pode estar errada.

2. **Quando dois documentos se contradizem:** Se a versão de março e a versão de novembro do mesmo procedimento coexistem na base, o assistente pode combinar informações das duas e gerar uma resposta internamente incoerente — ou ora usar uma, ora usar a outra dependendo de como a pergunta é formulada.

A analogia que costumo usar: **o assistente é tão bom quanto a biblioteca que o alimenta**. Um assistente excelente com documentação ruim entrega resultados ruins. Um assistente razoável com documentação bem organizada e atualizada pode entregar resultados excelentes.

---

### O que é RAG — e por que a documentação é o coração do projeto

A tecnologia que usaremos se chama **RAG** — em português, *Geração com Recuperação*. O nome técnico esconde um conceito simples:

> Antes de responder, o assistente **busca os trechos mais relevantes** dos documentos da NovaTech e os usa como referência para construir a resposta. É como se, a cada pergunta, um pesquisador invisível consultasse os manuais e entregasse os parágrafos certos para o especialista — que então formula a resposta em linguagem natural.

Isso significa que **o assistente não adivinha nem inventa** — ele fundamenta a resposta no que está escrito. E é exatamente por isso que a qualidade da documentação é o ponto mais crítico do projeto:

- Um documento desatualizado → resposta desatualizada.
- Um procedimento que existe apenas "na cabeça de quem sabe" → tema sem cobertura.
- Duas versões do mesmo documento sem indicação de qual é a vigente → resposta inconsistente.

**O que faremos juntos antes do go-live:** mapear os temas mais consultados pelo atendimento, identificar os gaps e contradições na base documental, e definir um processo simples de governança — para que a documentação da NovaTech se torne um ativo gerenciado, não apenas um arquivo estático.

---

### 3 critérios de sucesso mensuráveis que propomos

Para responder à sua pergunta *"como saberemos se está funcionando?"*, sugerimos os três critérios a seguir. Eles cobrem eficiência, qualidade e adoção — as três dimensões que realmente importam para um projeto como este:

---

**Critério 1 — Tempo médio de consulta por chamado**

> Meta: reduzir de 12 minutos (baseline atual) para **menos de 2 minutos** ao final do primeiro mês em produção.

Como medir: cronometrar uma amostra de 30 chamados por semana, comparando o tempo gasto na consulta antes e depois da adoção do assistente. A medição pode ser feita pelo próprio supervisor de atendimento, sem ferramenta especial.

Por que importa: é a meta declarada da diretoria e o indicador mais direto de eficiência operacional.

---

**Critério 2 — Taxa de respostas embasadas em documento formal**

> Meta: **80% ou mais** das respostas do assistente devem citar um documento oficial (POL, PROC ou tabela de SLA) como fonte ao final do terceiro mês.

Como medir: o sistema registra automaticamente se cada resposta foi gerada a partir de um documento formal ou de uma fonte informal (como o FAQ). Um painel simples consolida essa taxa semanalmente.

Por que importa: respostas sem fonte são o principal sinal de que o assistente está "inferindo" em vez de consultar — o que aumenta o risco de erro. Monitorar essa taxa protege a confiança do time de atendimento no sistema.

---

**Critério 3 — Taxa de adoção pelo time de atendimento**

> Meta: **70% ou mais** dos atendentes usando o assistente em pelo menos 50% dos chamados ao final do segundo mês.

Como medir: o sistema registra o volume de consultas por usuário. Relatório mensal por supervisor.

Por que importa: um assistente tecnicamente perfeito que ninguém usa não gera valor. Se a adoção for baixa, é sinal de que há barreiras de usabilidade, falta de confiança nas respostas ou resistência cultural — e cada uma dessas causas tem uma solução diferente. Monitorar a adoção desde o início permite agir antes que o problema se consolide.

---

### Próximos passos sugeridos

Proponho que realizemos uma reunião de **alinhamento de expectativas** com a sua liderança antes do início do desenvolvimento — com duração de 1h —, onde apresentaremos o diagnóstico da documentação atual, os riscos mapeados e os critérios de sucesso detalhados acima. Isso garante que todos os envolvidos partam do mesmo entendimento e que o projeto tenha patrocinadores bem informados desde o primeiro dia.

Fico à disposição para qualquer dúvida adicional.

Atenciosamente,
**Ageu Machado**
DB1 — Projeto NovaTech

---

## Notas de elaboração

### Por que esse tom e estrutura?

- **Validação do entusiasmo:** o e-mail abre reconhecendo a qualidade das perguntas — não como cortesia vazia, mas como enquadramento: quem faz boas perguntas antes de começar é exatamente o tipo de patrocinador que leva projetos de IA ao sucesso.
- **Linguagem não técnica:** os conceitos de respostas probabilísticas e RAG são explicados por analogia (especialista bem-lido, pesquisador invisível, biblioteca). Termos técnicos aparecem apenas nomeados e imediatamente traduzidos.
- **Ancoragem no contexto real:** os exemplos (PROC-042, frete abaixo de 500kg, tier Platinum) são extraídos dos documentos reais da NovaTech — não são genéricos. Isso demonstra que a equipe já fez a lição de casa.
- **Critérios mensuráveis:** cada critério inclui meta numérica, método de medição e justificativa de negócio — evitando critérios vagos como "o assistente deve ser preciso".
- **Chamada para ação:** a proposta de reunião move o projeto para frente sem criar compromisso unilateral.
