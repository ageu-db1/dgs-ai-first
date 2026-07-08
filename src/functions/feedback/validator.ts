import { z } from 'zod';

export const feedbackInputSchema = z
  .object({
    queryId: z
      .string({ required_error: 'queryId is required' })
      .trim()
      .min(1, 'queryId must not be empty')
      .max(128, 'queryId must not exceed 128 characters'),
    rating: z
      .number({
        required_error: 'rating is required',
        invalid_type_error: 'rating must be a number',
      })
      .int('rating must be an integer')
      .min(1, 'rating must be between 1 and 5')
      .max(5, 'rating must be between 1 and 5'),
    comment: z
      .string({
        invalid_type_error: 'comment must be a string',
      })
      .trim()
      .max(2000, 'comment must not exceed 2000 characters')
      .optional()
      .default(''),
    attendantEmail: z
      .string({ required_error: 'attendantEmail is required' })
      .trim()
      .email('attendantEmail must be a valid email address')
      .max(320, 'attendantEmail must not exceed 320 characters')
      .transform((value) => value.toLowerCase()),
  })
  .strict();

export type FeedbackInput = z.infer<typeof feedbackInputSchema>;

export type ValidationFailure = {
  error: 'VALIDATION_ERROR';
  details: z.ZodIssue[];
};

export function validateInput(
  body: unknown,
): { success: true; data: FeedbackInput } | { success: false; failure: ValidationFailure } {
  const result = feedbackInputSchema.safeParse(body);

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
