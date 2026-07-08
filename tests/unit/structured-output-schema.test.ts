import { describe, expect, it } from 'vitest';
import { structuredOutputSchema } from '../../cenario-3/structured-output-schema';

describe('structuredOutputSchema', () => {
  it('accepts a valid payload', () => {
    const result = structuredOutputSchema.safeParse({
      answer: 'O prazo padrao para devolucao e de 7 dias uteis.',
      source_document: 'POL-001-politica-devolucao.md',
      confidence_score: 0.92,
    });

    expect(result.success).toBe(true);
  });

  it('rejects extra fields', () => {
    const result = structuredOutputSchema.safeParse({
      answer: 'Resposta valida',
      source_document: 'POL-001-politica-devolucao.md',
      confidence_score: 0.7,
      extra: 'unexpected',
    });

    expect(result.success).toBe(false);
  });

  it('rejects confidence scores outside the 0 to 1 range', () => {
    const result = structuredOutputSchema.safeParse({
      answer: 'Resposta valida',
      source_document: 'POL-001-politica-devolucao.md',
      confidence_score: 1.2,
    });

    expect(result.success).toBe(false);
  });
});
