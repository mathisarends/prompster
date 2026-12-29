import { ApiError } from "@api/client";

/** Keep declared problems and session errors. Transport details stay out of the UI. */
export function streamFailure(error: unknown, fallback: string): Error {
  if (error instanceof ApiError && error.code !== "internal_error") {
    return error;
  }
  return new Error(fallback, { cause: error });
}
