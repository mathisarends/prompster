import { ApiError, createClient, type PrompsterClient } from "@api/client/src";

export type * from "@api/client/src";
export { ApiError, ProblemError, SessionId } from "@api/client/src";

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

/** The server refused to renew the session. A 401 alone does not say that. */
export function isSignedOut(error: unknown): boolean {
  return error instanceof ApiError && error.renewal === "rejected";
}

export const api = createApi();
