import { app, HttpRequest, HttpResponseInit, InvocationContext } from '@azure/functions';
import { validateInput } from './validator';

async function queryHandler(req: HttpRequest, context: InvocationContext): Promise<HttpResponseInit> {
  let body: unknown;

  try {
    body = await req.json();
  } catch {
    return {
      status: 400,
      jsonBody: { error: 'INVALID_JSON', message: 'Request body must be valid JSON' },
    };
  }

  const validation = validateInput(body);

  if (!validation.success) {
    return {
      status: 422,
      jsonBody: validation.failure,
    };
  }

  const { question } = validation.data;

  // Pipeline stub — to be implemented in subsequent tasks (QE-003 through QE-008)
  context.log(`Query received, length=${question.length}`);

  return {
    status: 200,
    jsonBody: {},
  };
}

app.http('query', {
  methods: ['POST'],
  authLevel: 'anonymous',
  route: 'query',
  handler: queryHandler,
});
