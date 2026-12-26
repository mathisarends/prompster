import { createClient, type PrompsterClient } from "@api/client/src";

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
  const options = { baseUrl: resolveApiBaseUrl(), credentials: "include" } as const;
  const authentication = createClient(options);
  let renewal: Promise<unknown> = Promise.resolve();
  return createClient({
    ...options,
    // The client does not repeat a request that started during a renewal, so it waits here.
    fetch: async (input, init) => {
      await renewal;
      return fetch(input, init);
    },
    auth: {
      onCredentialsExpired: () => {
        const renewed = authentication.auth.refresh();
        renewal = renewed.catch(() => undefined);
        return renewed;
      },
      allowWriteRetry: () => true,
    },
  });
}

export const api = createApi();
