import { ProblemError } from "@api/api";

/** Declared problems keep their message; transport and internal failures get `fallback`. */
export function streamFailure(error: unknown, fallback: string): Error {
  return error instanceof ProblemError ? error : new Error(fallback, { cause: error });
}
