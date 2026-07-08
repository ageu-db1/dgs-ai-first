import { z } from 'zod';

export class ConfigurationError extends Error {
  readonly issues: string[];

  constructor(scope: string, issues: string[]) {
    super(`Invalid ${scope} configuration: ${issues.join('; ')}`);
    this.name = 'ConfigurationError';
    this.issues = issues;
  }
}

const loggingConfigSchema = z.object({
  LOG_LEVEL: z.enum(['fatal', 'error', 'warn', 'info', 'debug', 'trace', 'silent']).default('info'),
});

const feedbackStorageConfigSchema = z.object({
  COSMOS_CONNECTION_STRING: z.string().min(1, 'COSMOS_CONNECTION_STRING is required'),
  COSMOS_DATABASE_NAME: z.string().min(1).default('novatech'),
  COSMOS_FEEDBACK_CONTAINER_NAME: z.string().min(1).default('feedbacks'),
});

export type LoggingConfig = z.output<typeof loggingConfigSchema>;
export type FeedbackStorageConfig = z.output<typeof feedbackStorageConfigSchema>;

export function loadLoggingConfig(): LoggingConfig {
  return parseEnvironment('logging', loggingConfigSchema);
}

export function loadFeedbackStorageConfig(): FeedbackStorageConfig {
  return parseEnvironment('feedback storage', feedbackStorageConfigSchema);
}

function parseEnvironment<TSchema extends z.ZodTypeAny>(scope: string, schema: TSchema): z.output<TSchema> {
  const result = schema.safeParse(process.env);

  if (result.success) {
    return result.data;
  }

  const issues = result.error.issues.map((issue) => {
    const path = issue.path.length > 0 ? issue.path.join('.') : 'root';
    return `${path}: ${issue.message}`;
  });

  throw new ConfigurationError(scope, issues);
}
