import { describe, expect, it } from 'vitest';
import { validateInput } from '../../src/functions/feedback/validator';

describe('feedback input validation', () => {
  it('accepts a valid payload and normalizes optional fields', () => {
    const result = validateInput({
      queryId: 'query-123',
      rating: 5,
      comment: '  Atendimento excelente.  ',
      attendantEmail: 'AGENTE@NOVATECH.COM',
    });

    expect(result.success).toBe(true);

    if (result.success) {
      expect(result.data).toEqual({
        queryId: 'query-123',
        rating: 5,
        comment: 'Atendimento excelente.',
        attendantEmail: 'agente@novatech.com',
      });
    }
  });

  it('defaults comment to an empty string when omitted', () => {
    const result = validateInput({
      queryId: 'query-123',
      rating: 4,
      attendantEmail: 'agente@novatech.com',
    });

    expect(result.success).toBe(true);

    if (result.success) {
      expect(result.data.comment).toBe('');
    }
  });

  it('rejects ratings outside the allowed range', () => {
    const result = validateInput({
      queryId: 'query-123',
      rating: 6,
      comment: 'Muito bom',
      attendantEmail: 'agente@novatech.com',
    });

    expect(result.success).toBe(false);
  });

  it('rejects unexpected fields', () => {
    const result = validateInput({
      queryId: 'query-123',
      rating: 4,
      comment: 'Muito bom',
      attendantEmail: 'agente@novatech.com',
      extra: 'unexpected',
    });

    expect(result.success).toBe(false);
  });
});
