import type { Page, WebSocketRoute } from "@playwright/test";

/** A payload the stream sends `at` milliseconds after it opened. */
export type TimedPayload = { at: number; payload: unknown };

/**
 * How the mock answers an opened stream: timed payloads and when the stream
 * completes (20 ms after the last payload unless `endAt` says otherwise), or never.
 */
export type StreamReply = TimedPayload[] | { payloads: TimedPayload[]; endAt: number } | "endless";

/**
 * The stream name (such as `session.send_message`) and its params, as the page
 * opened it. Returns the stream's payloads.
 */
export type StreamHandler = (stream: string, params: Record<string, unknown>) => StreamReply;

/** A plain method the page called on the socket, such as `session.stop_run`. */
export type MethodCall = { method: string; params: Record<string, unknown> };

type Request = { id?: number | string; method?: string; params?: Record<string, unknown> };

const OPEN = ".open";
const CANCEL = ".cancel";

/**
 * Serves the session socket the way fastapi-canon does: `<stream>.open` answers
 * with a stream id, payloads follow as `<stream>` notifications and a final
 * `complete` notification ends the stream. `<stream>.cancel` stops it. Other
 * `session.*` methods answer `null` and land in `calls`.
 */
export async function mockSessionRpc(
  page: Page,
  handle: StreamHandler,
  calls: MethodCall[] = [],
): Promise<void> {
  await page.routeWebSocket(/\/api\/v1\/sessions\/rpc$/, (socket) => serve(socket, handle, calls));
}

/** Lets every handshake of the session socket fail. A browser reports no status for it. */
export async function refuseSessionSocket(page: Page): Promise<void> {
  await page.addInitScript(() => {
    window.WebSocket = new Proxy(window.WebSocket, {
      construct: (Socket, [url, protocols]: [string | URL, string | string[] | undefined]) =>
        new Socket(String(url).endsWith("/sessions/rpc") ? "ws://127.0.0.1:9" : url, protocols),
    });
  });
}

function serve(socket: WebSocketRoute, handle: StreamHandler, calls: MethodCall[]): void {
  const timers = new Map<string, ReturnType<typeof setTimeout>[]>();
  let opened = 0;
  const send = (message: object) => socket.send(JSON.stringify({ jsonrpc: "2.0", ...message }));
  const stop = (streamId: string) => {
    timers.get(streamId)?.forEach(clearTimeout);
    timers.delete(streamId);
  };

  socket.onMessage((raw) => {
    const request = JSON.parse(String(raw)) as Request;
    const { id, method = "", params = {} } = request;
    if (id === undefined) {
      return;
    }
    if (method === "$/ping") {
      send({ id, result: null });
    } else if (method.endsWith(CANCEL)) {
      stop(String(params.streamId));
      send({ id, result: null });
    } else if (method.endsWith(OPEN)) {
      const stream = method.slice(0, -OPEN.length);
      const streamId = `stream-${++opened}`;
      send({ id, result: { streamId } });
      const reply = handle(stream, params);
      if (reply === "endless") {
        return;
      }
      const payloads = Array.isArray(reply) ? reply : reply.payloads;
      const end = Array.isArray(reply)
        ? Math.max(0, ...payloads.map(({ at }) => at)) + 20
        : reply.endAt;
      timers.set(streamId, [
        ...payloads.map(({ at, payload }) =>
          setTimeout(() => send({ method: stream, params: { streamId, payload } }), at),
        ),
        setTimeout(() => {
          timers.delete(streamId);
          send({ method: stream, params: { streamId, complete: true } });
        }, end),
      ]);
    } else if (method.startsWith("session.")) {
      calls.push({ method, params });
      send({ id, result: null });
    } else {
      send({ id, error: { code: -32601, message: "Method not found" } });
    }
  });
  socket.onClose(() => [...timers.keys()].forEach(stop));
}
