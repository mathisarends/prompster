import {
  createClient,
  type MessageStream,
  type PrompsterClient,
  type SessionSession as SessionConnection,
} from "@api/client";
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
  return {
    ...client,
    auth: { ...client.auth, refresh },
    session: { ...client.session, connect: cookies.connect(client.session.connect) },
  };
}

export function isSignedOut(error: unknown): boolean {
  return error instanceof RenewalError && error.renewal === "rejected";
}

export const api = createApi();

export type Subscription<Event> = {
  socket: SessionConnection;
  events: MessageStream<Event>;
};

export type StartStream<Event> = (socket: SessionConnection) => Promise<MessageStream<Event>>;

/** Expose the socket to controls only after Canon confirms the stream with $/open. */
export async function subscribe<Event>(
  signal: AbortSignal | undefined,
  start: StartStream<Event>,
): Promise<Subscription<Event>> {
  const socket = await openSession(signal);
  try {
    signal?.throwIfAborted();
    return { socket, events: await start(socket) };
  } catch (error) {
    await socket.close();
    throw error;
  }
}

/** The caller cancels individual streams and owns close(). Only link the handshake here. */
async function openSession(signal?: AbortSignal): Promise<SessionConnection> {
  signal?.throwIfAborted();
  const opening = new AbortController();
  const abort = () => opening.abort(signal?.reason);
  signal?.addEventListener("abort", abort, { once: true });
  try {
    return await api.session.connect({ signal: opening.signal });
  } finally {
    signal?.removeEventListener("abort", abort);
  }
}
