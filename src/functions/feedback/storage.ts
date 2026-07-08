import { createHash } from 'node:crypto';
import { CosmosClient, type Container } from '@azure/cosmos';
import { loadFeedbackStorageConfig } from '../../shared/config';
import type { FeedbackInput } from './validator';

export type FeedbackDocument = FeedbackInput & {
  id: string;
  timestamp: string;
};

export type FeedbackStore = {
  upsert: (document: FeedbackDocument) => Promise<void>;
};

let cachedContainer: Container | undefined;

export function buildFeedbackDocument(input: FeedbackInput, now: Date): FeedbackDocument {
  return {
    ...input,
    id: createDeterministicFeedbackId(input),
    timestamp: now.toISOString(),
  };
}

export function getFeedbackStore(): FeedbackStore {
  return {
    upsert: async (document) => {
      const container = getFeedbackContainer();
      await container.items.upsert(document);
    },
  };
}

function getFeedbackContainer(): Container {
  if (cachedContainer) {
    return cachedContainer;
  }

  const config = loadFeedbackStorageConfig();
  const client = new CosmosClient(config.COSMOS_CONNECTION_STRING);

  cachedContainer = client
    .database(config.COSMOS_DATABASE_NAME)
    .container(config.COSMOS_FEEDBACK_CONTAINER_NAME);

  return cachedContainer;
}

function createDeterministicFeedbackId(input: FeedbackInput): string {
  const normalizedPayload = JSON.stringify({
    queryId: input.queryId,
    rating: input.rating,
    comment: input.comment,
    attendantEmail: input.attendantEmail,
  });

  return createHash('sha256').update(normalizedPayload).digest('hex');
}
