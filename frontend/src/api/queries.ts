import { queryOptions } from "@tanstack/lit-query";
import { api } from "@api/api";

export const sessionListKey = ["sessions", "list"] as const;

export const meQuery = () =>
  queryOptions({
    queryKey: ["users", "me"] as const,
    queryFn: ({ signal }) => api.users.getMe({ signal }),
  });

export const llmOptionsQuery = () =>
  queryOptions({
    queryKey: ["llm", "options"] as const,
    queryFn: ({ signal }) => api.llm.listOptions({ signal }),
  });

export const sessionListQuery = () =>
  queryOptions({
    queryKey: sessionListKey,
    queryFn: ({ signal }) => api.session.list({}, { signal }),
  });

export const sessionQuery = (sessionId: string) =>
  queryOptions({
    queryKey: ["sessions", "detail", sessionId] as const,
    queryFn: ({ signal }) => api.session.get({ sessionId }, { signal }),
  });
