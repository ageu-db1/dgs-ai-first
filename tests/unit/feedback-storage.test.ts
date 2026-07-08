import { describe, expect, it } from 'vitest';
import { buildFeedbackDocument } from '../../src/functions/feedback/storage';

describe('feedback storage document builder', () => {
  it('creates a deterministic id for the same feedback payload', () => {
    const input = {
      queryId: 'query-123',
      rating: 4,
      comment: 'Resposta clara e objetiva.',
      attendantEmail: 'agente@novatech.com',
    };

    const firstDocument = buildFeedbackDocument(input, new Date('2026-07-07T12:00:00.000Z'));
    const secondDocument = buildFeedbackDocument(input, new Date('2026-07-07T12:05:00.000Z'));

    expect(firstDocument.id).toBe(secondDocument.id);
    expect(firstDocument.timestamp).not.toBe(secondDocument.timestamp);
  });

  it('changes the id when the feedback payload changes', () => {
    const firstDocument = buildFeedbackDocument(
      {
        queryId: 'query-123',
        rating: 4,
        comment: 'Resposta clara e objetiva.',
        attendantEmail: 'agente@novatech.com',
      },
      new Date('2026-07-07T12:00:00.000Z'),
    );

    const secondDocument = buildFeedbackDocument(
      {
        queryId: 'query-123',
        rating: 5,
        comment: 'Resposta clara e objetiva.',
        attendantEmail: 'agente@novatech.com',
      },
      new Date('2026-07-07T12:00:00.000Z'),
    );

    expect(firstDocument.id).not.toBe(secondDocument.id);
  });
});
