import { z } from 'zod';

export const structuredOutputSchema = z
  .object({
    answer: z
      .string({ required_error: 'answer is required' })
      .trim()
      .min(1, 'answer must not be empty'),
    source_document: z
      .string({ required_error: 'source_document is required' })
      .trim()
      .min(1, 'source_document must not be empty'),
    confidence_score: z
      .number({
        required_error: 'confidence_score is required',
        invalid_type_error: 'confidence_score must be a number',
      })
      .min(0, 'confidence_score must be greater than or equal to 0')
      .max(1, 'confidence_score must be less than or equal to 1'),
  })
  .strict();

export type StructuredOutput = z.infer<typeof structuredOutputSchema>;
