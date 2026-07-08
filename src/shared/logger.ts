import pino, { type Logger } from 'pino';
import { loadLoggingConfig } from './config';

let baseLogger: Logger | undefined;

export function createLogger(moduleName: string, bindings: Record<string, unknown> = {}): Logger {
  return getBaseLogger().child({
    module: moduleName,
    ...bindings,
  });
}

function getBaseLogger(): Logger {
  if (baseLogger) {
    return baseLogger;
  }

  const { LOG_LEVEL } = loadLoggingConfig();

  baseLogger = pino({
    level: LOG_LEVEL,
    timestamp: pino.stdTimeFunctions.isoTime,
  });

  return baseLogger;
}
