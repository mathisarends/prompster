import { test, type TestContext } from "node:test";
import assert from "node:assert/strict";
import { ApiError, createApi, isSignedOut } from "../src/api/api.ts";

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

  await api.session.update({ sessionId: "deck", body: { title: "Musik" } });

  assert.deepEqual(bodies, ['{"title":"Musik"}', '{"title":"Musik"}']);
});

test("a refused renewal signs the user out and does not recurse", async (t) => {
  let requests = 0;
  const api = apiAnswering(t, () => {
    requests++;
    return unauthorized();
  });

  await assert.rejects(api.users.getMe(), (error: unknown) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.status, 401);
    assert.ok(isSignedOut(error));
    return true;
  });

  assert.equal(requests, 2);
});

for (const [failure, answer] of Object.entries({
  "answers 503": () => new Response(null, { status: 503 }),
  "does not answer": () => Promise.reject(new TypeError("fetch failed")),
})) {
  test(`a renewal that ${failure} does not count as signed out`, async (t) => {
    const api = apiAnswering(t, (path) =>
      path.endsWith("/auth/refresh") ? answer() : unauthorized(),
    );

    await assert.rejects(api.users.getMe(), (error: unknown) => {
      assert.ok(error instanceof ApiError);
      assert.equal(error.status, 401);
      assert.ok(error.cause instanceof ApiError);
      assert.ok(!isSignedOut(error));
      return true;
    });
  });
}
