import { api } from "@api/api";
import type { SessionId } from "@api/identifiers";

/** Measure the transfer without accumulating a second copy of the PDF in JavaScript. */
export async function downloadPdf(
  sessionId: SessionId,
  signal: AbortSignal,
  onProgress: (percent: number) => void,
): Promise<Blob> {
  const response = await api.session.streamExportPdf({ sessionId }, { signal });
  const total = Number(response.headers.get("content-length"));
  const encoding = response.headers.get("content-encoding");
  if (
    !response.body ||
    !Number.isSafeInteger(total) ||
    total <= 0 ||
    (encoding && encoding !== "identity")
  ) {
    return response.blob();
  }

  let received = 0;
  let previous = -1;
  const meter = new TransformStream<Uint8Array, Uint8Array>({
    transform(chunk, controller) {
      received += chunk.byteLength;
      const percent = Math.min(100, Math.floor((100 * received) / total));
      if (percent !== previous) {
        previous = percent;
        onProgress(percent);
      }
      controller.enqueue(chunk);
    },
  });
  const body = response.body.pipeThrough(meter, { signal });
  return new Response(body, { headers: response.headers }).blob();
}
