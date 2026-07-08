import type { ZodIssue } from 'zod';
import { structuredOutputSchema, type StructuredOutput } from '../../cenario-3/structured-output-schema';

export type ResponseValidationLogger = {
  warn: (message: string, metadata?: Record<string, unknown>) => void;
};

export type ResponseValidationRejectionReason =
  | 'INVALID_JSON'
  | 'INVALID_SCHEMA'
  | 'MISSING_SOURCE_DOCUMENT'
  | 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION';

export type ResponseValidationResult =
  | {
      accepted: true;
      data: StructuredOutput;
    }
  | {
      accepted: false;
      reason: ResponseValidationRejectionReason;
      data: StructuredOutput;
    };

export const SAFE_RESPONSE: StructuredOutput = {
  answer:
    'Nao foi possivel validar a resposta com seguranca. Consulte a documentacao oficial da NovaTech ou encaminhe o caso para revisao humana.',
  source_document: 'SYSTEM_SAFE_FALLBACK',
  confidence_score: 0,
};

const defaultLogger: ResponseValidationLogger = {
  warn: (message, metadata) => {
    console.warn(message, metadata);
  },
};

export function validateAssistantResponse(
  rawResponse: unknown,
  logger: ResponseValidationLogger = defaultLogger,
): ResponseValidationResult {
  const parsedResponse = parseStructuredOutputCandidate(rawResponse);

  if (!parsedResponse.success) {
    logRejection(logger, parsedResponse.reason, { rawType: typeof rawResponse });
    return reject(parsedResponse.reason);
  }

  const schemaResult = structuredOutputSchema.safeParse(parsedResponse.data);

  if (!schemaResult.success) {
    const reason = getSchemaFailureReason(schemaResult.error.issues);
    logRejection(logger, reason, { issues: schemaResult.error.issues });
    return reject(reason);
  }

  const normalizedAnswer = normalizeText(schemaResult.data.answer);
  const violatingClause = splitIntoClauses(normalizedAnswer).find(mentionsDangerousGoodsReturn);

  if (violatingClause) {
    const containsAffirmativeReturn = hasAffirmativeReturnStatement(violatingClause);
    const containsRequiredNegative = hasRequiredNegativeStatement(violatingClause, normalizedAnswer);

    if (containsAffirmativeReturn || !containsRequiredNegative) {
      logRejection(logger, 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION', {
        answer_preview: previewText(schemaResult.data.answer),
        source_document: schemaResult.data.source_document,
      });
      return reject('DANGEROUS_GOODS_RETURN_POLICY_VIOLATION');
    }
  }

  return {
    accepted: true,
    data: schemaResult.data,
  };
}

function reject(reason: ResponseValidationRejectionReason): ResponseValidationResult {
  return {
    accepted: false,
    reason,
    data: SAFE_RESPONSE,
  };
}

function parseStructuredOutputCandidate(
  rawResponse: unknown,
):
  | {
      success: true;
      data: unknown;
    }
  | {
      success: false;
      reason: 'INVALID_JSON';
    } {
  if (typeof rawResponse !== 'string') {
    return { success: true, data: rawResponse };
  }

  try {
    return {
      success: true,
      data: JSON.parse(rawResponse) as unknown,
    };
  } catch {
    return {
      success: false,
      reason: 'INVALID_JSON',
    };
  }
}

function getSchemaFailureReason(issues: ZodIssue[]): 'INVALID_SCHEMA' | 'MISSING_SOURCE_DOCUMENT' {
  const hasSourceDocumentIssue = issues.some((issue) => issue.path[0] === 'source_document');
  return hasSourceDocumentIssue ? 'MISSING_SOURCE_DOCUMENT' : 'INVALID_SCHEMA';
}

function logRejection(
  logger: ResponseValidationLogger,
  reason: ResponseValidationRejectionReason,
  metadata?: Record<string, unknown>,
): void {
  logger.warn('Assistant response rejected by deterministic guardrails', {
    reason,
    ...metadata,
  });
}

const DANGEROUS_GOODS_NOUN = '(?:cargas?|materiais?|produtos?|mercadorias?)';
const DANGEROUS_GOODS_ADJECTIVE = 'perigos[ao]s?';
const RETURN_REFERENCE = '(?:devolu(?:cao|coes)|devolver|devolvid[ao]s?)';

const DANGEROUS_GOODS_MENTION = new RegExp(
  `\\b${DANGEROUS_GOODS_NOUN}\\b.{0,30}\\b${DANGEROUS_GOODS_ADJECTIVE}\\b|\\b${DANGEROUS_GOODS_ADJECTIVE}\\b.{0,30}\\b${DANGEROUS_GOODS_NOUN}\\b`,
);
const RETURN_MENTION = new RegExp(`\\b${RETURN_REFERENCE}\\b`);
const AFFIRMATIVE_VERB_BEFORE_RETURN = new RegExp(`(?<!nao\\s)\\bpode(?:m)?\\b.{0,40}\\b${RETURN_REFERENCE}\\b`);
const RETURN_BEFORE_AFFIRMATIVE_ADJECTIVE = new RegExp(
  `\\b${RETURN_REFERENCE}\\b.{0,40}\\b(?:possivel|permitid[ao]s?|aceit[ao]s?|autorizad[ao]s?)\\b`,
);
const RETURN_BEFORE_AFFIRMATIVE_VERB = new RegExp(`\\b${RETURN_REFERENCE}\\b.{0,40}(?<!nao\\s)\\bpode(?:m)?\\b`);
const NEGATIVE_STATEMENT = new RegExp(
  `\\bnao\\b.{0,40}\\b(?:elegive(?:l|is)|permitid[ao]s?|possivel|podem|pode|${RETURN_REFERENCE})\\b`,
);

function normalizeText(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

function splitIntoClauses(normalizedAnswer: string): string[] {
  return normalizedAnswer
    .split(/[.!?;]+/)
    .map((clause) => clause.trim())
    .filter((clause) => clause.length > 0);
}

function mentionsDangerousGoodsReturn(clause: string): boolean {
  return DANGEROUS_GOODS_MENTION.test(clause) && hasReturnReference(clause);
}

function hasReturnReference(clause: string): boolean {
  return RETURN_MENTION.test(clause);
}

function hasAffirmativeReturnStatement(clause: string): boolean {
  return (
    AFFIRMATIVE_VERB_BEFORE_RETURN.test(clause) ||
    RETURN_BEFORE_AFFIRMATIVE_ADJECTIVE.test(clause) ||
    RETURN_BEFORE_AFFIRMATIVE_VERB.test(clause)
  );
}

function hasRequiredNegativeStatement(clause: string, fullNormalizedAnswer: string): boolean {
  return (
    NEGATIVE_STATEMENT.test(clause) ||
    /\bgestao de riscos\b/.test(fullNormalizedAnswer) ||
    /\bramal 4500\b/.test(fullNormalizedAnswer)
  );
}

function previewText(text: string): string {
  if (text.length <= 160) {
    return text;
  }

  return `${text.slice(0, 157)}...`;
}
