import { ApiError, createClient, type PrompsterClient } from "@api/client/src";

export type * from "@api/client/src";
export { ApiError, ProblemError } from "@api/client/src";

export function resolveApiBaseUrl(): string {
  return (
    import.meta.env?.VITE_API_BASE_URL?.replace(/\/+$/, "") ||
    (typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:8000")
  );
}

/**
 * REST and the session socket share one client and one renewal of the access cookie.
 * The backend checks the cookie before it runs anything, so a write that got a 401
 * can be sent again. `reconnect` stays off for the socket: streams are commands and
 * reopening one would send a message twice.
 */
export function createApi(): PrompsterClient {
  return createClient({
    baseUrl: resolveApiBaseUrl(),
    credentials: "include",
    auth: {
      onCredentialsExpired: ({ client, signal }) => client.auth.refresh({ signal }),
      allowWriteRetry: () => true,
    },
  });
}

/**
 * A call also fails with its 401 when the renewal could not reach the server, with
 * that failure as `cause`. The user is signed out only if the renewal was refused too.
 */
export function isSignedOut(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    error.status === 401 &&
    (error.cause === undefined || isSignedOut(error.cause))
  );
}

export const api = createApi();
