import { test, type TestContext } from "node:test";
import assert from "node:assert/strict";
import { createApi, isSignedOut } from "../src/api/api.ts";
import { ApiError } from "../src/api/client/index.ts";

type Answer = (path: string, options: RequestInit) => Response | Promise<Response>;

const unauthorized = (): Response =>
  Response.json(
    { type: "about:blank", title: "Session invalid", status: 401, code: "session_invalid" },
    { status: 401, headers: { "content-type": "application/problem+json" } },
  );

const pause = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

function apiAnswering(t: TestContext, answer: Answer): ReturnType<typeof createApi> {
  t.mock.method(globalThis, "fetch", async (input: URL, options: RequestInit) =>
    answer(input.pathname, options),
  );
  return createApi();
}

async function failure(call: Promise<unknown>): Promise<ApiError> {
  const error = await call.then(
    () => assert.fail("the call should have failed"),
    (reason: unknown) => reason,
  );
  assert.ok(error instanceof ApiError);
  return error;
}

test("concurrent 401s share a single renewal and retry once", async (t) => {
  let renewals = 0;
  let renewed = false;
  const api = apiAnswering(t, async (path) => {
    if (path.endsWith("/auth/refresh")) {
      renewals++;
      await pause(15);
      renewed = true;
      return new Response(null, { status: 204 });
    }
    return renewed ? Response.json({ items: [] }) : unauthorized();
  });

  await Promise.all([api.session.list(), api.llm.listOptions()]);

  assert.equal(renewals, 1);
});

test("a request that starts during the renewal waits for the new cookie", async (t) => {
  const requests: string[] = [];
  let renewed = false;
  const api = apiAnswering(t, async (path) => {
    requests.push(path.replace("/api/v1", ""));
    if (path.endsWith("/auth/refresh")) {
      await pause(30);
      renewed = true;
      return new Response(null, { status: 204 });
    }
    return renewed ? Response.json({ items: [] }) : unauthorized();
  });

  const first = api.session.list();
  await pause(10);
  assert.deepEqual(requests, ["/sessions", "/auth/refresh"]);

  await Promise.all([first, api.llm.listOptions(), api.users.getMe()]);

  assert.deepEqual(requests.slice(0, 2), ["/sessions", "/auth/refresh"]);
  assert.deepEqual(requests.slice(2).sort(), ["/llm-options", "/sessions", "/users/me"]);
});

test("a write is sent again once the cookie is renewed", async (t) => {
  const bodies: unknown[] = [];
  let renewed = false;
  const api = apiAnswering(t, (path, options) => {
    if (path.endsWith("/auth/refresh")) {
      renewed = true;
      return new Response(null, { status: 204 });
    }
    bodies.push(options.body);
    return renewed ? Response.json({ id: "deck" }) : unauthorized();
  });

  await api.session.update({ sessionId: "deck", title: "Musik" });

  assert.deepEqual(bodies, ['{"title":"Musik"}', '{"title":"Musik"}']);
});

test("a refused renewal signs the user out and does not recurse", async (t) => {
  let requests = 0;
  const api = apiAnswering(t, () => {
    requests++;
    return unauthorized();
  });

  const error = await failure(api.users.getMe());

  assert.equal(error.status, 401);
  assert.ok(isSignedOut(error));
  assert.equal(requests, 2);
});

for (const [name, answer] of Object.entries({
  "answers 503": () => new Response(null, { status: 503 }),
  "does not reach the server": () => Promise.reject(new TypeError("fetch failed")),
})) {
  test(`a renewal that ${name} does not count as signed out`, async (t) => {
    const api = apiAnswering(t, (path) =>
      path.endsWith("/auth/refresh") ? answer() : unauthorized(),
    );

    const error = await failure(api.users.getMe());

    assert.equal(error.code, "credentials_renewal_failed");
    assert.ok(!isSignedOut(error));
  });
}

for (const [name, options, code] of [
  ["the renewal limit", {}, "credentials_renewal_timeout"],
  ["the limit of the read", { timeoutMs: 15_000 }, "request_timeout"],
] as const) {
  test(`a renewal that hangs ends at ${name} and does not count as signed out`, async (t) => {
    t.mock.timers.enable({ apis: ["setTimeout"] });
    t.mock.method(AbortSignal, "timeout", (milliseconds: number) => {
      const controller = new AbortController();
      setTimeout(() => controller.abort(new DOMException("Timeout", "TimeoutError")), milliseconds);
      return controller.signal;
    });
    const renewing = Promise.withResolvers<void>();
    const api = apiAnswering(t, (path) => {
      if (!path.endsWith("/auth/refresh")) {
        return unauthorized();
      }
      renewing.resolve();
      return new Promise<Response>(() => {});
    });

    const failed = failure(api.users.getMe(options));
    await renewing.promise;
    t.mock.timers.tick(30_000);
    const error = await failed;

    assert.equal(error.code, code);
    assert.ok(!isSignedOut(error));
  });
}

test("a write that keeps its 401 after a successful renewal does not count as signed out", async (t) => {
  t.mock.method(globalThis, "fetch", async ({ pathname }: URL) =>
    pathname.endsWith("/auth/refresh") ? new Response(null, { status: 204 }) : unauthorized(),
  );
  const api = createApi();

  const error = await failure(api.session.create());

  assert.equal(error.status, 401);
  assert.equal(error.code, "session_invalid");
  assert.ok(!isSignedOut(error));
});

test("aborting one waiter does not abort another request's renewal", async (t) => {
  const started = Promise.withResolvers<void>();
  const release = Promise.withResolvers<void>();
  let renewals = 0;
  let renewed = false;
  const api = apiAnswering(t, async (path, { signal }) => {
    if (path.endsWith("/auth/refresh")) {
      renewals++;
      started.resolve();
      await release.promise;
      assert.equal(signal?.aborted, false);
      renewed = true;
      return new Response(null, { status: 204 });
    }
    return renewed ? Response.json({ items: [] }) : unauthorized();
  });
  const controller = new AbortController();
  const first = api.session.list({}, { signal: controller.signal });
  await started.promise;
  const second = api.session.list();
  controller.abort();
  await assert.rejects(first, { name: "AbortError" });
  release.resolve();
  await second;
  assert.equal(renewals, 1);
});

test("a late 401 from the previous cookie only retries the request", async (t) => {
  const pending = Promise.withResolvers<Response>();
  const sent = Promise.withResolvers<void>();
  let renewals = 0;
  const api = apiAnswering(t, (path) => {
    if (path.endsWith("/auth/refresh")) {
      renewals++;
      return new Response(null, { status: 204 });
    }
    if (!renewals && path.endsWith("/sessions")) {
      sent.resolve();
      return pending.promise;
    }
    return renewals ? Response.json({ items: [] }) : unauthorized();
  });
  const late = api.session.list();
  await sent.promise;
  await api.users.getMe();
  pending.resolve(unauthorized());
  await late;
  assert.equal(renewals, 1);
});
