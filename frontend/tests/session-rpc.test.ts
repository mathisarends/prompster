import { afterEach, beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { ChatController } from "../src/features/chat/chat-controller.ts";
import { parseSessionId } from "../src/api/identifiers.ts";
import { createApi, isSignedOut } from "../src/api/api.ts";
import { InterruptedStreamError } from "../src/api/client/index.ts";
import { RenewalError, SessionCookies } from "../src/api/session-cookies.ts";

type Request = { id: number; method: string };

/** Refuses handshakes while the cookie is expired, then completes every stream at once. */
class SessionSocket extends EventTarget {
  static readonly OPEN = 1;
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
    if (method === "session.send_message") {
      this.reply({ method: "$/open", params: { id } });
    }
    this.reply({ id, result: null });
  }

  close(): void {
    this.readyState = 3;
    SessionSocket.open.delete(this);
    this.dispatchEvent(new Event("close"));
  }

  reply(message: object): void {
    const data = JSON.stringify({ jsonrpc: "2.0", ...message });
    queueMicrotask(() => this.dispatchEvent(new MessageEvent("message", { data })));
  }
}

const sendMessage = async (api: ReturnType<typeof createApi>): Promise<void> => {
  await using socket = await api.session.connect();
  const events = await socket.sendMessage({ sessionId: "deck", content: "Hallo" });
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
  assert.deepEqual(SessionSocket.received, ["session.send_message"]);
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
  assert.deepEqual(SessionSocket.received, ["session.send_message"]);
});

for (const [status, renewal] of [
  [401, "rejected"],
  [503, "failed"],
] as const) {
  test(`a renewal that answers ${status} fails the stream as ${renewal} and the next stream opens a new socket`, async (t) => {
    t.mock.method(globalThis, "fetch", async () => new Response(null, { status }));

    const api = createApi();
    await assert.rejects(sendMessage(api), (error: unknown) => {
      assert.ok(error instanceof RenewalError);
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

test("a refused second handshake ends the attempt without another renewal", async (t) => {
  const refresh = t.mock.method(
    globalThis,
    "fetch",
    async () => new Response(null, { status: 204 }),
  );
  await assert.rejects(sendMessage(createApi()), InterruptedStreamError);
  assert.equal(refresh.mock.callCount(), 1);
  assert.equal(SessionSocket.handshakes, 2);
  assert.deepEqual(SessionSocket.received, []);
});

for (const kind of ["stream", "command"] as const) {
  test(`a lost connection after sending a ${kind} never replays it`, async (t) => {
    SessionSocket.cookieIsValid = true;
    const refresh = t.mock.method(
      globalThis,
      "fetch",
      async () => new Response(null, { status: 204 }),
    );
    const sends = t.mock.method(SessionSocket.prototype, "send", function (this: SessionSocket) {
      this.close();
    });
    const api = createApi();
    const sent =
      kind === "stream"
        ? sendMessage(api)
        : api.session.connect().then(async (socket) => {
            await using connection = socket;
            await connection.pauseRun({ sessionId: "deck" });
          });
    await assert.rejects(sent, InterruptedStreamError);
    assert.equal(sends.mock.callCount(), 1);
    assert.equal(SessionSocket.handshakes, 1);
    assert.equal(refresh.mock.callCount(), 0);
  });
}

test("aborting a stream while the cookie is renewed prevents a second handshake", async (t) => {
  const started = Promise.withResolvers<void>();
  const release = Promise.withResolvers<void>();
  t.mock.method(globalThis, "fetch", async () => {
    started.resolve();
    await release.promise;
    return new Response(null, { status: 204 });
  });
  const controller = new AbortController();
  const first = createApi().session.connect({ signal: controller.signal });
  await started.promise;
  controller.abort();
  await assert.rejects(first, { name: "AbortError" });
  release.resolve();
  assert.equal(SessionSocket.handshakes, 1);
  assert.deepEqual(SessionSocket.received, []);
});

test("only connecting may renew credentials, regardless of the transport's error text", async () => {
  let renewals = 0;
  let attempts = 0;
  const cookies = new SessionCookies(async () => {
    renewals++;
  });
  const connect = cookies.connect(async () => {
    if (attempts++ === 0) {
      throw new InterruptedStreamError("Verbindungsaufbau fehlgeschlagen");
    }
    return "connected";
  });
  assert.equal(await connect(), "connected");
  assert.equal(renewals, 1);
  assert.equal(attempts, 2);
});

test("two socket handshakes share a renewal and cancelling one leaves the other live", async (t) => {
  const started = Promise.withResolvers<void>();
  const release = Promise.withResolvers<void>();
  const refresh = t.mock.method(globalThis, "fetch", async () => {
    started.resolve();
    await release.promise;
    SessionSocket.cookieIsValid = true;
    return new Response(null, { status: 204 });
  });
  const api = createApi();
  const controller = new AbortController();
  const first = api.session.connect({ signal: controller.signal });
  await started.promise;
  const second = sendMessage(api);
  controller.abort();
  await assert.rejects(first, { name: "AbortError" });
  release.resolve();
  await second;
  assert.equal(refresh.mock.callCount(), 1);
  assert.equal(SessionSocket.handshakes, 2);
  assert.deepEqual(SessionSocket.received, ["session.send_message"]);
  assert.equal(SessionSocket.open.size, 0);
});

for (const [action, method] of [
  ["togglePause", "session.pause_run"],
  ["stop", "session.stop_run"],
] as const) {
  test(`${method} requested during admission waits for the stream to open`, async (t) => {
    const opening = Promise.withResolvers<() => void>();
    SessionSocket.cookieIsValid = true;
    t.mock.method(SessionSocket.prototype, "send", function (this: SessionSocket, frame: string) {
      const { id, method } = JSON.parse(frame) as Request;
      SessionSocket.received.push(method);
      if (method === "session.send_message") {
        opening.resolve(() => this.reply({ method: "$/open", params: { id } }));
      } else if (method !== "$/cancel") {
        this.reply({ id, result: null });
      }
    });

    const previous = globalThis.window;
    Object.assign(globalThis, { window: globalThis });
    t.after(() => {
      if (previous === undefined) {
        Reflect.deleteProperty(globalThis, "window");
      } else {
        Object.assign(globalThis, { window: previous });
      }
    });
    const host = Object.assign(new EventTarget(), { addController() {}, requestUpdate() {} });
    const chat = new ChatController(host as ConstructorParameters<typeof ChatController>[0]);
    chat.id = parseSessionId("0197a1b2-0000-7000-8000-000000000001")!;
    const turn = chat.send("Hello", []);
    const admit = await opening.promise;
    const pending = chat[action]();
    await new Promise<void>((resolve) => setImmediate(resolve));
    assert.deepEqual(SessionSocket.received, ["session.send_message"]);
    admit();
    await pending;
    chat.hostDisconnected();
    await turn;
    assert.deepEqual(SessionSocket.received, ["session.send_message", method, "$/cancel"]);
    assert.equal(SessionSocket.open.size, 0);
  });
}
