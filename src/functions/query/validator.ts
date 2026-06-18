import { z } from 'zod';

export const queryInputSchema = z.object({
  question: z
    .string({ required_error: 'question is required' })
    .min(1, 'question must not be empty')
    .max(1000, 'question must not exceed 1000 characters'),
});

export type QueryInput = z.infer<typeof queryInputSchema>;

export type ValidationFailure = {
  error: 'VALIDATION_ERROR';
  details: z.ZodIssue[];
};

export function validateInput(body: unknown): { success: true; data: QueryInput } | { success: false; failure: ValidationFailure } {
  const result = queryInputSchema.safeParse(body);
  if (result.success) {
    return { success: true, data: result.data };
  }
  return {
    success: false,
    failure: {
      error: 'VALIDATION_ERROR',
      details: result.error.issues,
    },
  };
}
