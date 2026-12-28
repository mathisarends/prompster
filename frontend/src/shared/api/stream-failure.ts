import { ApiError, ProblemError } from "@api/client/src";

/**
 * Declared problems keep their message, and `errorMessage` explains a session that could
 * not be renewed. Other transport and internal failures get `fallback`.
 */
export function streamFailure(error: unknown, fallback: string): Error {
  const explained =
    error instanceof ProblemError || (error instanceof ApiError && error.renewal !== undefined);
  return explained ? error : new Error(fallback, { cause: error });
}
