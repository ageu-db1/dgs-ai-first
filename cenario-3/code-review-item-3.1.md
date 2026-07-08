# Code review — item 3.1

## Problemas identificados e corrigidos

1. **Schema permissivo demais**
   - Risco: aceitar campos extras no structured output e mascarar respostas fora do contrato esperado.
   - Correcao aplicada: `structuredOutputSchema` foi definido com `.strict()` para rejeitar payloads com chaves adicionais.

2. **Deteccao fragil de "carga perigosa + devolucao"**
   - Risco: um regex simples perderia variacoes com plural, acento ou redacoes sem a negativa explicita.
   - Correcao aplicada: o validador normaliza o texto, detecta referencias a carga perigosa e devolucao, bloqueia afirmacoes permissivas e tambem bloqueia respostas que mencionam o tema sem trazer a negativa exigida.

## Resultado

O harness agora separa duas camadas deterministicas:

- **Formato**: o JSON precisa bater com o schema Zod.
- **Conteudo**: respostas sobre carga perigosa e devolucao precisam refletir a restricao da `POL-001`.
