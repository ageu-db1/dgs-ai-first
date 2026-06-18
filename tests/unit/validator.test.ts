import { describe, it, expect } from 'vitest';
import { validateInput } from '../../src/functions/query/validator';
import type { QueryInput } from '../../src/functions/query/validator';

describe('validateInput — QE-002 acceptance criteria', () => {
  it('rejects request without "question" field', () => {
    const result = validateInput({});
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.failure.error).toBe('VALIDATION_ERROR');
      expect(result.failure.details.length).toBeGreaterThan(0);
    }
  });

  it('rejects request with empty question string', () => {
    const result = validateInput({ question: '' });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.failure.error).toBe('VALIDATION_ERROR');
    }
  });

  it('rejects question exceeding 1000 characters', () => {
    const result = validateInput({ question: 'a'.repeat(1001) });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.failure.error).toBe('VALIDATION_ERROR');
    }
  });

  it('accepts a valid question and returns typed QueryInput', () => {
    const result = validateInput({ question: 'Qual é a política de devolução?' });
    expect(result.success).toBe(true);
    if (result.success) {
      // TypeScript type guard ensures data is QueryInput without "as any"
      const data: QueryInput = result.data;
      expect(data.question).toBe('Qual é a política de devolução?');
    }
  });

  it('accepts a question at the maximum allowed length (1000 chars)', () => {
    const result = validateInput({ question: 'a'.repeat(1000) });
    expect(result.success).toBe(true);
  });

  it('rejects non-string question values', () => {
    const result = validateInput({ question: 42 });
    expect(result.success).toBe(false);
  });
});
