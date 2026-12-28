import { queryOptions } from "@tanstack/lit-query";
import { api } from "@api/api";
import type { SessionId } from "@api/client/src/session";

/**
 * A server that stops answering becomes an error the page can show. Only these reads are
 * limited: uploads and PDF exports may take long, and a write that was cut off may have
 * been saved.
 */
const reading = (signal: AbortSignal) => ({ signal, timeoutMs: 15_000 });

export const sessionListKey = ["sessions", "list"] as const;

export const meQuery = () =>
  queryOptions({
    queryKey: ["users", "me"] as const,
    queryFn: ({ signal }) => api.users.getMe(reading(signal)),
  });

export const llmOptionsQuery = () =>
  queryOptions({
    queryKey: ["llm", "options"] as const,
    queryFn: ({ signal }) => api.llm.listOptions(reading(signal)),
  });

export const sessionListQuery = () =>
  queryOptions({
    queryKey: sessionListKey,
    queryFn: ({ signal }) => api.session.list({}, reading(signal)),
  });

export const sessionQuery = (sessionId: SessionId) =>
  queryOptions({
    queryKey: ["sessions", "detail", sessionId] as const,
    queryFn: ({ signal }) => api.session.get({ sessionId }, reading(signal)),
  });
