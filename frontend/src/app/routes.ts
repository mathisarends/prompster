import { parseSessionId, type SessionId } from "@api/identifiers";

export const routes = {
  landing: "/",
  new: "/new",
  library: "/decks",
  settings: "/settings",
} as const;
export const chatPath = (id: string) => `/chat/${id}`;
export function sessionIdFromPath(path: string): SessionId | null {
  const id = /^\/chat\/([^/]+)\/?$/.exec(path)?.[1];
  return parseSessionId(id);
}
