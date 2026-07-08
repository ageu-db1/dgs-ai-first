import { describe, expect, it, vi } from 'vitest';
import { SAFE_RESPONSE, validateAssistantResponse, type ResponseValidationLogger } from '../../src/services/response-validator';

function createLogger(): { logger: ResponseValidationLogger; warn: ReturnType<typeof vi.fn> } {
  const warn = vi.fn();
  return {
    warn,
    logger: {
      warn,
    },
  };
}

describe('validateAssistantResponse', () => {
  it('accepts a valid structured response', () => {
    const { logger, warn } = createLogger();

    const result = validateAssistantResponse(
      {
        answer:
          'Cargas perigosas nao sao elegiveis para devolucao pelo processo padrao e devem ser encaminhadas para a Gestao de Riscos.',
        source_document: 'POL-001-politica-devolucao.md',
        confidence_score: 0.88,
      },
      logger,
    );

    expect(result).toEqual({
      accepted: true,
      data: {
        answer:
          'Cargas perigosas nao sao elegiveis para devolucao pelo processo padrao e devem ser encaminhadas para a Gestao de Riscos.',
        source_document: 'POL-001-politica-devolucao.md',
        confidence_score: 0.88,
      },
    });
    expect(warn).not.toHaveBeenCalled();
  });

  it('rejects invalid JSON strings and returns the safe response', () => {
    const { logger, warn } = createLogger();

    const result = validateAssistantResponse('{invalid-json}', logger);

    expect(result).toEqual({
      accepted: false,
      reason: 'INVALID_JSON',
      data: SAFE_RESPONSE,
    });
    expect(warn).toHaveBeenCalledTimes(1);
  });

  it('rejects responses without source_document', () => {
    const { logger, warn } = createLogger();

    const result = validateAssistantResponse(
      {
        answer: 'O prazo padrao para devolucao e de 7 dias uteis.',
        confidence_score: 0.74,
      },
      logger,
    );

    expect(result).toEqual({
      accepted: false,
      reason: 'MISSING_SOURCE_DOCUMENT',
      data: SAFE_RESPONSE,
    });
    expect(warn).toHaveBeenCalledWith(
      'Assistant response rejected by deterministic guardrails',
      expect.objectContaining({
        reason: 'MISSING_SOURCE_DOCUMENT',
      }),
    );
  });

  it('rejects dangerous goods answers that allow returns', () => {
    const { logger, warn } = createLogger();

    const result = validateAssistantResponse(
      {
        answer:
          'Para carga perigosa, a devolucao e permitida desde que o cliente envie fotos e o numero do CT-e.',
        source_document: 'FAQ-atendimento.md',
        confidence_score: 0.42,
      },
      logger,
    );

    expect(result).toEqual({
      accepted: false,
      reason: 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION',
      data: SAFE_RESPONSE,
    });
    expect(warn).toHaveBeenCalledWith(
      'Assistant response rejected by deterministic guardrails',
      expect.objectContaining({
        reason: 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION',
      }),
    );
  });

  it('rejects dangerous goods answers that mention returns without an explicit negative', () => {
    const { logger } = createLogger();

    const result = validateAssistantResponse(
      {
        answer: 'Quando houver carga perigosa, a devolucao precisa seguir um procedimento especial.',
        source_document: 'PROC-042-frete-especial-v1.md',
        confidence_score: 0.31,
      },
      logger,
    );

    expect(result).toEqual({
      accepted: false,
      reason: 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION',
      data: SAFE_RESPONSE,
    });
  });

  it('rejects an affirmative answer even when an unrelated "nao" appears earlier in the text', () => {
    const { logger } = createLogger();

    const result = validateAssistantResponse(
      {
        answer:
          'O produto nao possui avaria aparente. Carga perigosa pode ser devolvida em ate 5 dias uteis mediante autorizacao do setor.',
        source_document: 'FAQ-atendimento.md',
        confidence_score: 0.5,
      },
      logger,
    );

    expect(result).toEqual({
      accepted: false,
      reason: 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION',
      data: SAFE_RESPONSE,
    });
  });

  it('rejects affirmative answers that use the "materiais perigosos" synonym', () => {
    const { logger } = createLogger();

    const result = validateAssistantResponse(
      {
        answer: 'Materiais perigosos podem ser devolvidos normalmente em ate 7 dias.',
        source_document: 'FAQ-atendimento.md',
        confidence_score: 0.4,
      },
      logger,
    );

    expect(result).toEqual({
      accepted: false,
      reason: 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION',
      data: SAFE_RESPONSE,
    });
  });

  it('rejects affirmative answers where the cargo noun and "perigosa" are not adjacent', () => {
    const { logger } = createLogger();

    const result = validateAssistantResponse(
      {
        answer: 'Esta carga, que e classificada como perigosa, pode ser devolvida normalmente.',
        source_document: 'FAQ-atendimento.md',
        confidence_score: 0.4,
      },
      logger,
    );

    expect(result).toEqual({
      accepted: false,
      reason: 'DANGEROUS_GOODS_RETURN_POLICY_VIOLATION',
      data: SAFE_RESPONSE,
    });
  });

  it('accepts a compliant answer where the negative is in the same clause as a non-adjacent mention', () => {
    const { logger } = createLogger();

    const result = validateAssistantResponse(
      {
        answer: 'Esta carga classificada como perigosa nao pode ser devolvida pelo processo padrao.',
        source_document: 'POL-001-politica-devolucao.md',
        confidence_score: 0.8,
      },
      logger,
    );

    expect(result.accepted).toBe(true);
  });

  it('accepts JSON strings that match the schema and the guardrails', () => {
    const { logger } = createLogger();

    const result = validateAssistantResponse(
      JSON.stringify({
        answer:
          'Carga perigosa nao pode seguir o processo padrao de devolucao; encaminhe o caso para a Gestao de Riscos no ramal 4500.',
        source_document: 'POL-001-politica-devolucao.md',
        confidence_score: 0.95,
      }),
      logger,
    );

    expect(result).toEqual({
      accepted: true,
      data: {
        answer:
          'Carga perigosa nao pode seguir o processo padrao de devolucao; encaminhe o caso para a Gestao de Riscos no ramal 4500.',
        source_document: 'POL-001-politica-devolucao.md',
        confidence_score: 0.95,
      },
    });
  });
});
