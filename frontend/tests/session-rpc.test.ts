import { afterEach, beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { openSessionStream } from "../src/shared/api/session-rpc.ts";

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

const sendMessage = async (): Promise<void> => {
  await using events = await openSessionStream((session) =>
    session.sendMessage({ sessionId: "deck", content: "Hallo" }),
  );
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

  await sendMessage();

  assert.equal(refresh.mock.callCount(), 1);
  assert.equal(SessionSocket.handshakes, 2);
  assert.deepEqual(
    SessionSocket.received.filter((method) => method.endsWith(".open")),
    ["session.send_message.open"],
  );
});

test("a failed renewal fails the stream and the next stream opens a new socket", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response(null, { status: 401 }));

  await assert.rejects(sendMessage());
  assert.deepEqual(SessionSocket.received, []);

  SessionSocket.cookieIsValid = true;
  await sendMessage();

  assert.equal(SessionSocket.handshakes, 2);
});
