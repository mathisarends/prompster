import { afterEach, beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { createApi, isSignedOut } from "../src/api/api.ts";
import { ApiError } from "../src/api/client/src/index.ts";

type Request = { id: number; method: string };

/** Refuses handshakes while the cookie is expired, then completes every stream at once. */
class SessionSocket extends EventTarget {
  static handshakes = 0;
  static received: string[] = [];
  static cookieIsValid = false;
  static open = new Set<SessionSocket>();

  readyState = 0;

  constructor() {
    super();
    SessionSocket.handshakes++;
    const accepted = SessionSocket.cookieIsValid;
    queueMicrotask(() => {
      this.readyState = accepted ? 1 : 3;
      if (accepted) {
        SessionSocket.open.add(this);
      }
      this.dispatchEvent(new Event(accepted ? "open" : "error"));
    });
  }

  send(frame: string): void {
    const { id, method } = JSON.parse(frame) as Request;
    SessionSocket.received.push(method);
    this.reply({ id, result: { streamId: "stream-1" } });
    this.reply({
      method: "session.send_message",
      params: { streamId: "stream-1", complete: true },
    });
  }

  close(): void {
    this.readyState = 3;
    SessionSocket.open.delete(this);
    this.dispatchEvent(new Event("close"));
  }

  private reply(message: object): void {
    const data = JSON.stringify({ jsonrpc: "2.0", ...message });
    queueMicrotask(() => this.dispatchEvent(new MessageEvent("message", { data })));
  }
}

const sendMessage = async (api: ReturnType<typeof createApi>): Promise<void> => {
  await using events = await api.session.sendMessage({ sessionId: "deck", content: "Hallo" });
  for await (const event of events) {
    assert.fail(`unexpected event ${event.type}`);
  }
};

const originalWebSocket = globalThis.WebSocket;

beforeEach(() => {
  Object.assign(SessionSocket, { handshakes: 0, received: [], cookieIsValid: false });
  globalThis.WebSocket = SessionSocket as unknown as typeof WebSocket;
});

afterEach(async () => {
  SessionSocket.open.forEach((socket) => socket.close());
  await new Promise((resolve) => setTimeout(resolve));
  globalThis.WebSocket = originalWebSocket;
});

test("a refused handshake renews the cookie once and sends the message once", async (t) => {
  const refresh = t.mock.method(globalThis, "fetch", async () => {
    SessionSocket.cookieIsValid = true;
    return new Response(null, { status: 204 });
  });

  await sendMessage(createApi());

  assert.equal(refresh.mock.callCount(), 1);
  assert.equal(SessionSocket.handshakes, 2);
  assert.deepEqual(
    SessionSocket.received.filter((method) => method.endsWith(".open")),
    ["session.send_message.open"],
  );
});

test("a stream and a request share one renewal", async (t) => {
  const requests: string[] = [];
  t.mock.method(globalThis, "fetch", async ({ pathname }: URL) => {
    requests.push(pathname);
    if (pathname.endsWith("/auth/refresh")) {
      await new Promise((resolve) => setTimeout(resolve, 15));
      SessionSocket.cookieIsValid = true;
      return new Response(null, { status: 204 });
    }
    return SessionSocket.cookieIsValid
      ? Response.json({ items: [] })
      : new Response(null, { status: 401 });
  });
  const api = createApi();

  await Promise.all([sendMessage(api), api.session.list()]);

  assert.equal(requests.filter((path) => path.endsWith("/auth/refresh")).length, 1);
  assert.deepEqual(
    SessionSocket.received.filter((method) => method.endsWith(".open")),
    ["session.send_message.open"],
  );
});

for (const [status, renewal] of [
  [401, "rejected"],
  [503, "failed"],
] as const) {
  test(`a renewal that answers ${status} fails the stream as ${renewal} and the next stream opens a new socket`, async (t) => {
    t.mock.method(globalThis, "fetch", async () => new Response(null, { status }));

    const api = createApi();
    await assert.rejects(sendMessage(api), (error: unknown) => {
      assert.ok(error instanceof ApiError);
      assert.equal(error.renewal, renewal);
      assert.equal(isSignedOut(error), renewal === "rejected");
      return true;
    });
    assert.deepEqual(SessionSocket.received, []);

    SessionSocket.cookieIsValid = true;
    await sendMessage(api);

    assert.equal(SessionSocket.handshakes, 2);
  });
}
