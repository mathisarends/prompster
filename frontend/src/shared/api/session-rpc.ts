import {
  ProblemError,
  SessionRpcClient,
  type Session,
  type WebSocketStream,
} from "@api/session-rpc";
import { refreshAuthentication, resolveApiBaseUrl } from "@api/request";

export type { SessionStreamEvent } from "@api/session-rpc";

let connection: Promise<SessionRpcClient> | null = null;

const socketBaseUrl = (): string => {
  const url = new URL(resolveApiBaseUrl());
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.href.replace(/\/+$/, "");
};

/**
 * One socket per tab multiplexes every session stream. It opens with the first
 * stream and is replaced once it closed. Streams are commands, so `reconnect`
 * stays off: reopening would send a message twice.
 *
 * A refused handshake usually means the access cookie expired. The client then
 * renews it once and repeats the handshake, like REST calls retry after a 401.
 * It has not opened a stream by then.
 */
const connect = (): Promise<SessionRpcClient> => {
  const opening = SessionRpcClient.connect({
    baseUrl: socketBaseUrl(),
    lazy: true,
    onCredentialsExpired: refreshAuthentication,
  });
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

/** Opens a session stream on this tab's socket. */
export async function openSessionStream<S extends WebSocketStream<unknown>>(
  open: (session: Session) => Promise<S>,
): Promise<S> {
  return open((await (connection ?? connect())).session);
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
