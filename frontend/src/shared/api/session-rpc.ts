import {
  ProblemError,
  SessionRpcClient,
  WebSocketConnectError,
  type Session,
  type WebSocketStream,
} from "@api/session-rpc";
import { refreshAuthentication, resolveApiBaseUrl } from "@api/request";

/** Every item a session stream can deliver. */
export type StreamItem<S> = S extends WebSocketStream<infer Item> ? Item : never;

/** An update of a running turn, from sending a message or completing onboarding. */
export type SessionStreamEvent = StreamItem<Awaited<ReturnType<Session["sendMessage"]>>>;

let connection: Promise<SessionRpcClient> | null = null;

const socketBaseUrl = (): string => {
  const url = new URL(resolveApiBaseUrl());
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.href.replace(/\/+$/, "");
};

/**
 * One socket per tab multiplexes every session stream. It opens with the first
 * stream and is replaced once it closed. Streams are commands, so the client
 * never reconnects them on its own: reopening would send a message twice.
 */
const connect = (): Promise<SessionRpcClient> => {
  const opening = SessionRpcClient.connect({ baseUrl: socketBaseUrl(), lazy: true });
  connection = opening;
  void opening
    .then((client) => client.closed)
    .finally(() => {
      if (connection === opening) {
        connection = null;
      }
    });
  return opening;
};

const reconnect = (): Promise<SessionRpcClient> => {
  void connection?.then((client) => client.close());
  return connect();
};

/**
 * Opens a session stream. A refused handshake usually means the access cookie
 * expired, so the cookie is renewed once and the stream opened on a new socket,
 * like REST calls retry after a 401.
 */
export async function openSessionStream<S extends WebSocketStream<unknown>>(
  open: (session: Session) => Promise<S>,
): Promise<S> {
  try {
    return await open((await (connection ?? connect())).session);
  } catch (error) {
    if (!(error instanceof WebSocketConnectError)) {
      throw error;
    }
    await refreshAuthentication();
    return open((await reconnect()).session);
  }
}

/**
 * Calls the socket that streams this tab's turns. A turn lives as long as its
 * stream and only that socket reaches it, so without one there is nothing to call.
 */
export async function callStreamingSocket(
  call: (session: Session) => Promise<void>,
): Promise<void> {
  const open = connection;
  if (open) {
    await call((await open).session);
  }
}

/** Declared problems keep their message; transport and internal failures get `fallback`. */
export function streamFailure(error: unknown, fallback: string): Error {
  return error instanceof ProblemError ? error : new Error(fallback, { cause: error });
}
