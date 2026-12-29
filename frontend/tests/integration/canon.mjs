import assert from "node:assert/strict";

const baseUrl = process.env.CANON_URL;
const origin = "http://127.0.0.1:5173";
const cookies = new Map([["refresh_token", process.env.CANON_AUTH]]);
const cookieHeader = () => [...cookies].map(([key, value]) => key + "=" + value).join("; ");
const nativeFetch = globalThis.fetch;
let renewals = 0;

// Node has no browser cookie jar. Leave HTTP bodies, WS frames and retries to the real client.
globalThis.window = { location: { origin: baseUrl } };
globalThis.fetch = async (input, init = {}) => {
  const url = new URL(input);
  assert.equal(url.origin, baseUrl);
  const headers = new Headers(init.headers);
  headers.set("Cookie", cookieHeader());
  headers.set("Origin", origin);
  const response = await nativeFetch(input, { ...init, headers });
  if (url.pathname === "/api/v1/auth/refresh") {
    renewals++;
  }
  for (const raw of response.headers.getSetCookie()) {
    const pair = raw.split(";")[0];
    const index = pair.indexOf("=");
    cookies.set(pair.slice(0, index), pair.slice(index + 1));
  }
  return response;
};
globalThis.WebSocket = class extends WebSocket {
  constructor(url) {
    assert.equal(new URL(url).host, new URL(baseUrl).host);
    super(url, { headers: { Cookie: cookieHeader(), Origin: origin } });
  }
};

const { api } = await import("../../src/api/api.ts");
assert.equal((await api.system.healthCheck()).status, "ok");
await api.system.readinessCheck();
const [me] = await Promise.all([api.users.getMe(), api.session.list()]);
assert.equal(me.name, "Synthetic Runner");
assert.equal(renewals, 1);

const { id: sessionId } = await api.session.create();
try {
  assert.equal((await api.session.update({ sessionId, title: "Test deck" })).title, "Test deck");
  await api.session.star({ sessionId });
  assert.equal((await api.session.get({ sessionId })).isStarred, true);
  await api.session.unstar({ sessionId });
  assert.equal((await api.session.get({ sessionId })).isStarred, false);
  await assert.rejects(api.session.exportPdf({ sessionId }), {
    status: 400,
    code: "session_playlist_empty",
  });
  const track = await api.session.addTrack({
    sessionId,
    title: "Test track",
    artist: "Example",
    year: 2002,
  });
  const pdf = await api.session.exportPdf({ sessionId, pages: 1 });
  assert.equal(await pdf.slice(0, 5).text(), "%PDF-");
  await api.session.removeTrack({ sessionId, trackId: track.id });

  const pixel =
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAHnOcQAAAAABJRU5ErkJggg==";
  const file = new File([Buffer.from(pixel, "base64")], "sample.png", { type: "image/png" });
  const uploaded = await api.imageAttachments.upload({ file });
  assert.equal(uploaded.sizeBytes, file.size);
  assert.ok(uploaded.storageKey);

  const answer = api.session.sendMessage({ sessionId, content: "First" });
  const result = await Array.fromAsync(answer);
  assert.equal(result.at(-1).type, "message.assistant_completed");
  const history = await api.session.get({ sessionId });
  assert.equal(history.entries.at(-1).content, "First answer");

  cookies.delete("access_token");
  const stream = api.session.sendMessage({
    sessionId,
    content: "Test",
    imageAttachments: [uploaded],
  });
  assert.equal((await stream.next()).value.type, "message.assistant_started");
  assert.equal((await stream.next()).value.type, "message.assistant_chunk");
  assert.equal(renewals, 2);
  await stream.return();

  const { runId } = await api.session.getActiveRun({ sessionId });
  assert.ok(runId);
  const replay = api.session.watchRun({ sessionId, runId });
  assert.equal((await replay.next()).value.type, "message.assistant_started");
  assert.equal((await replay.next()).value.type, "message.assistant_chunk");
  await api.session.pauseRun({ sessionId });
  await api.session.resumeRun({ sessionId });
  await api.session.stopRun({ sessionId });
  const remainder = await Array.fromAsync(replay);
  assert.equal(remainder.at(-1).type, "message.assistant_cancelled");
  assert.equal((await api.session.getActiveRun({ sessionId })).runId, null);
} finally {
  await api.session.delete({ sessionId });
}
await assert.rejects(api.session.get({ sessionId }), { status: 404, code: "session_not_found" });
await api.auth.logout();
