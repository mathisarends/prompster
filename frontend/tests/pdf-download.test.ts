import assert from "node:assert/strict";
import { test } from "node:test";
import { parseSessionId } from "../src/api/identifiers.ts";
import { downloadPdf } from "../src/features/deck/api/pdf-download.ts";

const deck = parseSessionId("0197a1b2-0000-7000-8000-000000000001")!;
const encoder = new TextEncoder();

test("PDF progress follows the body and keeps the original bytes and type", async (t) => {
  const progress: number[] = [];
  const first = Promise.withResolvers<void>();
  let writer: ReadableStreamDefaultController<Uint8Array>;
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      writer = controller;
      writer.enqueue(encoder.encode("%PDF-"));
    },
  });
  t.mock.method(globalThis, "fetch", async (url: URL) => {
    assert.equal(url.pathname, "/api/v1/sessions/" + deck + "/playlist/pdf");
    assert.equal(url.search, "");
    return new Response(body, {
      headers: { "content-type": "application/pdf", "content-length": "10" },
    });
  });
  const result = downloadPdf(deck, new AbortController().signal, (percent) => {
    progress.push(percent);
    first.resolve();
  });
  await first.promise;
  assert.deepEqual(progress, [50]);
  writer!.enqueue(encoder.encode("%%EOF"));
  writer!.close();
  const pdf = await result;
  assert.equal(await pdf.text(), "%PDF-%%EOF");
  assert.equal(pdf.type, "application/pdf");
  assert.deepEqual(progress, [50, 100]);
});

test("unknown and compressed transfer sizes do not report misleading progress", async (t) => {
  for (const headers of [{}, { "content-length": "4", "content-encoding": "gzip" }]) {
    const fetch = t.mock.method(
      globalThis,
      "fetch",
      async () =>
        new Response("%PDF-", { headers: { "content-type": "application/pdf", ...headers } }),
    );
    const pdf = await downloadPdf(deck, new AbortController().signal, () => assert.fail());
    assert.equal(await pdf.text(), "%PDF-");
    fetch.mock.restore();
  }
});

test("leaving a deck cancels the download before it can create a partial PDF", async (t) => {
  const controller = new AbortController();
  const cancelled = Promise.withResolvers<void>();
  const body = new ReadableStream<Uint8Array>({
    start(stream) {
      stream.enqueue(encoder.encode("%PDF-"));
    },
    cancel() {
      cancelled.resolve();
    },
  });
  t.mock.method(
    globalThis,
    "fetch",
    async () => new Response(body, { headers: { "content-length": "1000" } }),
  );
  await assert.rejects(
    downloadPdf(deck, controller.signal, () => controller.abort()),
    {
      name: "AbortError",
    },
  );
  await cancelled.promise;
});
