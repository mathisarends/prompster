import { SessionId } from "@api/client/src/session";

export const routes = {
  landing: "/",
  new: "/new",
  library: "/decks",
  settings: "/settings",
} as const;
export const chatPath = (id: string) => `/chat/${id}`;
export function sessionIdFromPath(path: string): SessionId | null {
  const id = /^\/chat\/([^/]+)\/?$/.exec(path)?.[1];
  try {
    return SessionId.parse(id);
  } catch {
    return null;
  }
}
