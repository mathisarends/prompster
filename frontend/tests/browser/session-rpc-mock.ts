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

const streams = new Set([
  "session.send_message",
  "session.complete_onboarding",
  "session.watch_run",
  "session.export_spotify",
]);

export async function mockSessionRpc(page: Page, handle: StreamHandler, calls: MethodCall[] = []) {
  const sockets = { opened: 0, closed: 0, cancelled: [] as string[] };
  await page.routeWebSocket(/\/api\/v1\/sessions\/rpc$/, (socket) => {
    sockets.opened++;
    serve(socket, handle, calls, sockets);
  });
  return sockets;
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

function serve(
  socket: WebSocketRoute,
  handle: StreamHandler,
  calls: MethodCall[],
  sockets: { closed: number; cancelled: string[] },
): void {
  const timers = new Map<string, ReturnType<typeof setTimeout>[]>();
  const send = (message: object) => socket.send(JSON.stringify({ jsonrpc: "2.0", ...message }));
  const stop = (streamId: string) => {
    timers.get(streamId)?.forEach(clearTimeout);
    timers.delete(streamId);
  };

  socket.onMessage((raw) => {
    const request = JSON.parse(String(raw)) as Request;
    const { id, method = "", params = {} } = request;
    if (method === "$/cancel") {
      sockets.cancelled.push(String(params.id));
      stop(String(params.id));
      return;
    }
    if (id === undefined) {
      return;
    }
    if (streams.has(method)) {
      const streamId = String(id);
      send({ method: "$/open", params: { id } });
      const reply = handle(method, params);
      if (reply === "endless") {
        return;
      }
      const payloads = Array.isArray(reply) ? reply : reply.payloads;
      const end = Array.isArray(reply)
        ? Math.max(0, ...payloads.map(({ at }) => at)) + 20
        : reply.endAt;
      timers.set(streamId, [
        ...payloads.map(({ at, payload }) =>
          setTimeout(
            () => send({ method: "$/event", params: { id, event: "message", data: payload } }),
            at,
          ),
        ),
        setTimeout(() => {
          timers.delete(streamId);
          send({ id, result: null });
        }, end),
      ]);
    } else if (method.startsWith("session.")) {
      calls.push({ method, params });
      send({ id, result: null });
    } else {
      send({ id, error: { code: -32601, message: "Method not found" } });
    }
  });
  socket.onClose(() => {
    [...timers.keys()].forEach(stop);
    sockets.closed++;
  });
}
