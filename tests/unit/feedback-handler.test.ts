import type { HttpRequest, InvocationContext } from '@azure/functions';
import { describe, expect, it, vi } from 'vitest';
import { ConfigurationError } from '../../src/shared/config';
import { createFeedbackHandler, type FeedbackLogger } from '../../src/functions/feedback/handler';
import type { FeedbackStore } from '../../src/functions/feedback/storage';

function createLogger(): FeedbackLogger {
  return {
    info: vi.fn(),
    warn: vi.fn(),
    error: vi.fn(),
  };
}

function createRequest(options: { body?: unknown; jsonError?: Error; correlationId?: string }): HttpRequest {
  const headers = new Headers();

  if (options.correlationId) {
    headers.set('x-correlation-id', options.correlationId);
  }

  return {
    headers,
    json: options.jsonError
      ? vi.fn().mockRejectedValue(options.jsonError)
      : vi.fn().mockResolvedValue(options.body),
  } as HttpRequest;
}

function createContext(): InvocationContext {
  return {
    invocationId: 'invocation-123',
  } as InvocationContext;
}

describe('feedbackHandler', () => {
  it('returns 400 when the body is not valid JSON', async () => {
    const logger = createLogger();
    const getStore = vi.fn<() => FeedbackStore>();
    const handler = createFeedbackHandler({
      getStore,
      createRequestLogger: () => logger,
    });

    const response = await handler(
      createRequest({ jsonError: new SyntaxError('Unexpected token') }),
      createContext(),
    );

    expect(response).toEqual({
      status: 400,
      jsonBody: {
        error: 'INVALID_JSON',
        message: 'Request body must be valid JSON',
      },
    });
    expect(getStore).not.toHaveBeenCalled();
    expect(logger.warn).toHaveBeenCalledWith({ reason: 'INVALID_JSON' }, 'Feedback request rejected');
  });

  it('returns 422 when validation fails', async () => {
    const logger = createLogger();
    const getStore = vi.fn<() => FeedbackStore>();
    const handler = createFeedbackHandler({
      getStore,
      createRequestLogger: () => logger,
    });

    const response = await handler(
      createRequest({
        body: {
          queryId: 'query-123',
          rating: 0,
          attendantEmail: 'agente@novatech.com',
        },
      }),
      createContext(),
    );

    expect(response.status).toBe(422);
    expect(getStore).not.toHaveBeenCalled();
    expect(logger.warn).toHaveBeenCalledWith(
      expect.objectContaining({
        reason: 'VALIDATION_ERROR',
      }),
      'Feedback request rejected',
    );
  });

  it('persists validated feedback without logging personal data', async () => {
    const logger = createLogger();
    const upsert = vi.fn().mockResolvedValue(undefined);
    const getStore = vi.fn<() => FeedbackStore>().mockReturnValue({ upsert });
    const handler = createFeedbackHandler({
      getStore,
      now: () => new Date('2026-07-07T15:30:00.000Z'),
      createRequestLogger: () => logger,
    });

    const response = await handler(
      createRequest({
        body: {
          queryId: 'query-123',
          rating: 5,
          comment: '  Atendimento excelente.  ',
          attendantEmail: 'AGENTE@NOVATECH.COM',
        },
        correlationId: 'corr-123',
      }),
      createContext(),
    );

    expect(response).toEqual({
      status: 200,
      jsonBody: {
        status: 'OK',
        feedbackId: expect.any(String),
        timestamp: '2026-07-07T15:30:00.000Z',
      },
    });
    expect(upsert).toHaveBeenCalledWith({
      id: expect.any(String),
      queryId: 'query-123',
      rating: 5,
      comment: 'Atendimento excelente.',
      attendantEmail: 'agente@novatech.com',
      timestamp: '2026-07-07T15:30:00.000Z',
    });
    expect(logger.info).toHaveBeenCalledWith(
      expect.objectContaining({
        feedbackId: expect.any(String),
        queryId: 'query-123',
        rating: 5,
      }),
      'Feedback persisted',
    );

    const [infoPayload] = vi.mocked(logger.info).mock.calls[0] ?? [];
    expect(infoPayload).not.toHaveProperty('attendantEmail');
    expect(infoPayload).not.toHaveProperty('comment');
  });

  it('returns 500 when the storage configuration is invalid', async () => {
    const logger = createLogger();
    const upsert = vi.fn().mockRejectedValue(
      new ConfigurationError('feedback storage', ['COSMOS_CONNECTION_STRING: COSMOS_CONNECTION_STRING is required']),
    );
    const getStore = vi.fn<() => FeedbackStore>().mockReturnValue({ upsert });
    const handler = createFeedbackHandler({
      getStore,
      createRequestLogger: () => logger,
    });

    const response = await handler(
      createRequest({
        body: {
          queryId: 'query-123',
          rating: 5,
          comment: 'Muito bom',
          attendantEmail: 'agente@novatech.com',
        },
      }),
      createContext(),
    );

    expect(response).toEqual({
      status: 500,
      jsonBody: {
        error: 'CONFIGURATION_ERROR',
        message: 'Feedback service is not configured correctly',
      },
    });
    expect(logger.error).toHaveBeenCalledWith(
      expect.objectContaining({
        reason: 'CONFIGURATION_ERROR',
      }),
      'Feedback persistence configuration is invalid',
    );
  });
});
