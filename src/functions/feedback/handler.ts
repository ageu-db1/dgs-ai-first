import { app, HttpRequest, HttpResponseInit, InvocationContext } from '@azure/functions';
import { ConfigurationError } from '../../shared/config';
import { createLogger } from '../../shared/logger';
import { buildFeedbackDocument, getFeedbackStore, type FeedbackStore } from './storage';
import { validateInput } from './validator';

type LogMethod = (...args: unknown[]) => void;

export type FeedbackLogger = {
  info: LogMethod;
  warn: LogMethod;
  error: LogMethod;
};

export type FeedbackHandlerDependencies = {
  getStore?: () => FeedbackStore;
  now?: () => Date;
  createRequestLogger?: (correlationId: string) => FeedbackLogger;
};

export function createFeedbackHandler(
  dependencies: FeedbackHandlerDependencies = {},
): (request: HttpRequest, context: InvocationContext) => Promise<HttpResponseInit> {
  const getStore = dependencies.getStore ?? getFeedbackStore;
  const now = dependencies.now ?? (() => new Date());
  const createRequestLogger =
    dependencies.createRequestLogger ??
    ((correlationId: string) => createLogger('feedback-handler', { correlationId, route: 'feedback' }));

  return async function feedbackHandler(
    request: HttpRequest,
    context: InvocationContext,
  ): Promise<HttpResponseInit> {
    const correlationId =
      request.headers.get('x-correlation-id') ?? request.headers.get('x-request-id') ?? context.invocationId;
    const logger = createRequestLogger(correlationId);
    let body: unknown;

    try {
      body = await request.json();
    } catch {
      logger.warn({ reason: 'INVALID_JSON' }, 'Feedback request rejected');
      return {
        status: 400,
        jsonBody: {
          error: 'INVALID_JSON',
          message: 'Request body must be valid JSON',
        },
      };
    }

    const validation = validateInput(body);

    if (!validation.success) {
      logger.warn(
        {
          reason: validation.failure.error,
          issues: validation.failure.details.map((issue) => ({
            path: issue.path.join('.'),
            code: issue.code,
            message: issue.message,
          })),
        },
        'Feedback request rejected',
      );

      return {
        status: 422,
        jsonBody: validation.failure,
      };
    }

    const feedbackDocument = buildFeedbackDocument(validation.data, now());

    try {
      await getStore().upsert(feedbackDocument);
    } catch (error) {
      if (error instanceof ConfigurationError) {
        logger.error(
          {
            reason: 'CONFIGURATION_ERROR',
            issues: error.issues,
          },
          'Feedback persistence configuration is invalid',
        );

        return {
          status: 500,
          jsonBody: {
            error: 'CONFIGURATION_ERROR',
            message: 'Feedback service is not configured correctly',
          },
        };
      }

      logger.error(
        {
          reason: 'PERSISTENCE_ERROR',
          feedbackId: feedbackDocument.id,
          queryId: feedbackDocument.queryId,
          error: serializeError(error),
        },
        'Feedback persistence failed',
      );

      return {
        status: 500,
        jsonBody: {
          error: 'INTERNAL_ERROR',
          message: 'Unable to persist feedback at this time',
        },
      };
    }

    logger.info(
      {
        feedbackId: feedbackDocument.id,
        queryId: feedbackDocument.queryId,
        rating: feedbackDocument.rating,
      },
      'Feedback persisted',
    );

    return {
      status: 200,
      jsonBody: {
        status: 'OK',
        feedbackId: feedbackDocument.id,
        timestamp: feedbackDocument.timestamp,
      },
    };
  };
}

export const feedbackHandler = createFeedbackHandler();

app.http('feedback', {
  methods: ['POST'],
  authLevel: 'function',
  route: 'feedback',
  handler: feedbackHandler,
});

function serializeError(error: unknown): { name: string; message: string } {
  if (error instanceof Error) {
    return {
      name: error.name,
      message: error.message,
    };
  }

  return {
    name: 'UnknownError',
    message: 'An unknown error occurred',
  };
}
