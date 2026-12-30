import assert from "node:assert/strict";

const baseUrl = process.env.CANON_URL;
const origin = "http://127.0.0.1:5173";
const cookies = new Map([["refresh_token", process.env.CANON_AUTH]]);
const cookieHeader = () => [...cookies].map(([key, value]) => key + "=" + value).join("; ");
const nativeFetch = globalThis.fetch;
let renewals = 0;
let connections = 0;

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
    this.addEventListener("open", () => connections++);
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
  await api.session.star({ sessionId });
  assert.equal((await api.session.get({ sessionId })).isStarred, true);
  await api.session.unstar({ sessionId });
  assert.equal((await api.session.get({ sessionId })).isStarred, false);
  await assert.rejects(api.session.streamExportPdf({ sessionId }), {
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
  const download = await api.session.streamExportPdf({ sessionId });
  assert.equal(download.headers.get("content-type"), "application/pdf");
  assert.match(download.headers.get("content-disposition"), /attachment/);
  const exposed = download.headers.get("access-control-expose-headers").toLowerCase().split(/,\s*/);
  assert.ok(exposed.includes("content-encoding"));
  assert.ok(exposed.includes("content-disposition"));
  let length = 0;
  await download.body.pipeTo(
    new WritableStream({
      write(chunk) {
        length += chunk.byteLength;
      },
    }),
  );
  assert.ok(length > 5);
  assert.equal(length, Number(download.headers.get("content-length")));
  await api.session.removeTrack({ sessionId, trackId: track.id });

  const pixel =
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAHnOcQAAAAABJRU5ErkJggg==";
  const file = new File([Buffer.from(pixel, "base64")], "sample.png", { type: "image/png" });
  const uploaded = await api.imageAttachments.upload({ file });
  assert.equal(uploaded.sizeBytes, file.size);
  assert.ok(uploaded.storageKey);

  {
    await using socket = await api.session.connect();
    await assert.rejects(socket.exportSpotify({ sessionId }), {
      status: 409,
      code: "session_export_requires_spotify_connection",
    });
    const answer = await socket.sendMessage({ sessionId, content: "First" });
    const result = await Array.fromAsync(answer);
    assert.equal(
      result.find((event) => event.type === "session.title_generated").title,
      "Generated title",
    );
    assert.equal(
      result.filter((event) => event.type.startsWith("message.")).at(-1).type,
      "message.assistant_completed",
    );
  }
  const history = await api.session.get({ sessionId });
  assert.equal(history.entries.at(-1).content, "First answer");
  assert.equal(history.title, "Generated title");
  assert.equal((await api.session.update({ sessionId, title: "Test deck" })).title, "Test deck");
  assert.equal(connections, 1);

  cookies.delete("access_token");
  {
    await using socket = await api.session.connect();
    const stream = await socket.sendMessage({
      sessionId,
      content: "Test",
      imageAttachments: [uploaded],
    });
    // $/open means the turn is committed, even before we read the first event.
    assert.ok((await api.session.getActiveRun({ sessionId })).runId);
    await assert.rejects(socket.sendMessage({ sessionId, content: "Duplicate" }), {
      status: 409,
      code: "session_run_in_progress",
    });
    assert.equal((await stream.next()).value.type, "message.assistant_started");
    assert.equal((await stream.next()).value.type, "message.assistant_chunk");
    assert.equal(renewals, 2);
    stream.close();
  }

  const { runId } = await api.session.getActiveRun({ sessionId });
  assert.ok(runId);
  await using socket = await api.session.connect();
  const replay = await socket.watchRun({ sessionId, runId });
  assert.equal((await replay.next()).value.type, "message.assistant_started");
  assert.equal((await replay.next()).value.type, "message.assistant_chunk");
  const second = await socket.watchRun({ sessionId, runId });
  assert.equal((await second.next()).value.type, "message.assistant_started");
  second.close();
  await socket.pauseRun({ sessionId });
  await socket.resumeRun({ sessionId });
  await socket.stopRun({ sessionId });
  const remainder = await Array.fromAsync(replay);
  assert.equal(remainder.at(-1).type, "message.assistant_cancelled");
  assert.equal(connections, 3);
  assert.equal((await api.session.getActiveRun({ sessionId })).runId, null);
} finally {
  await api.session.delete({ sessionId });
}
await assert.rejects(api.session.get({ sessionId }), { status: 404, code: "session_not_found" });
await api.auth.logout();
