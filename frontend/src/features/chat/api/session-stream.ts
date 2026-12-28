import { msg } from "@lit/localize";
import { api } from "@api/api";
import type { SendMessageParams, SessionId, SessionStreamEvent } from "@api/client/src/session";
import { streamFailure } from "@shared/api/stream-failure";

export type SendMessageBody = Omit<SendMessageParams, "sessionId" | "modelId">;

type StreamSessionOptions = {
  signal?: AbortSignal;
  onEvent?: (event: SessionStreamEvent) => void;
  modelId?: string;
};

/** Feeds every event to `onEvent`; the stream ends when the turn is done. */
const consume = async (
  opening: ReturnType<typeof api.session.sendMessage>,
  onEvent: StreamSessionOptions["onEvent"],
): Promise<void> => {
  try {
    await using events = await opening;
    for await (const event of events) {
      onEvent?.(event);
    }
  } catch (error) {
    throw streamFailure(error, msg("Die Antwort konnte nicht geladen werden."));
  }
};

export const streamSendMessage = (
  sessionId: SessionId,
  body: SendMessageBody,
  { signal, onEvent, modelId }: StreamSessionOptions,
): Promise<void> =>
  consume(api.session.sendMessage({ ...body, sessionId, modelId }, { signal }), onEvent);

/** Replays a turn that a worker is still running, from its first event. */
export const streamWatchRun = (
  sessionId: SessionId,
  runId: string,
  { signal, onEvent }: Omit<StreamSessionOptions, "modelId">,
): Promise<void> => consume(api.session.watchRun({ sessionId, runId }, { signal }), onEvent);

export const streamCompleteOnboarding = (
  sessionId: SessionId,
  { signal, onEvent, modelId }: StreamSessionOptions,
): Promise<void> =>
  consume(api.session.completeOnboarding({ sessionId, modelId }, { signal }), onEvent);
