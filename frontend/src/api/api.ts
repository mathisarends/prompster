import { createClient, type PrompsterClient } from "@api/client";
import { SessionCookies, RenewalError } from "./session-cookies";

export function resolveApiBaseUrl(): string {
  return (
    import.meta.env?.VITE_API_BASE_URL?.replace(/\/+$/, "") ||
    (typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:8000")
  );
}

export function createApi(): PrompsterClient {
  const config = { baseUrl: resolveApiBaseUrl(), credentials: "include" } as const;
  const { refresh } = createClient(config).auth;
  const cookies = new SessionCookies(refresh);
  const client = createClient({ ...config, fetch: cookies.fetch });
  const session = client.session;
  return {
    ...client,
    auth: { ...client.auth, refresh },
    session: {
      ...session,
      sendMessage: cookies.stream(session.sendMessage),
      completeOnboarding: cookies.stream(session.completeOnboarding),
      watchRun: cookies.stream(session.watchRun),
      exportSpotify: cookies.stream(session.exportSpotify),
      stopRun: cookies.method(session.stopRun),
      pauseRun: cookies.method(session.pauseRun),
      resumeRun: cookies.method(session.resumeRun),
    },
  };
}

export function isSignedOut(error: unknown): boolean {
  return error instanceof RenewalError && error.renewal === "rejected";
}

export const api = createApi();
