import { msg } from "@lit/localize";
import type { SendMessageParams, Session, WebSocketStream } from "@/api/session-rpc";
import {
  callStreamingSocket,
  openSessionStream,
  streamFailure,
  type SessionStreamEvent,
} from "@/shared/api/session-rpc";

export type { SessionStreamEvent };
export type SendMessageBody = Omit<SendMessageParams, "sessionId" | "modelId">;

type StreamSessionOptions = {
  signal?: AbortSignal;
  onEvent?: (event: SessionStreamEvent) => void;
  modelId?: string;
};

/** Feeds every event to `onEvent`; the stream ends when the turn is done. */
const consume = async (
  open: (session: Session) => Promise<WebSocketStream<SessionStreamEvent>>,
  onEvent: StreamSessionOptions["onEvent"],
): Promise<void> => {
  try {
    await using events = await openSessionStream(open);
    for await (const event of events) {
      onEvent?.(event);
    }
  } catch (error) {
    throw streamFailure(error, msg("Die Antwort konnte nicht geladen werden."));
  }
};

export const streamSendMessage = (
  sessionId: string,
  body: SendMessageBody,
  { signal, onEvent, modelId }: StreamSessionOptions,
): Promise<void> =>
  consume((session) => session.sendMessage({ ...body, sessionId, modelId }, { signal }), onEvent);

export const streamCompleteOnboarding = (
  sessionId: string,
  { signal, onEvent, modelId }: StreamSessionOptions,
): Promise<void> =>
  consume((session) => session.completeOnboarding({ sessionId, modelId }, { signal }), onEvent);

/** Stops the running turn now; its stream ends with the cancellation. */
export const stopRun = (sessionId: string): Promise<void> =>
  callStreamingSocket((session) => session.stopRun({ sessionId }));

/** Pauses the running turn after its current step; the stream reports the pause. */
export const pauseRun = (sessionId: string): Promise<void> =>
  callStreamingSocket((session) => session.pauseRun({ sessionId }));

export const resumeRun = (sessionId: string): Promise<void> =>
  callStreamingSocket((session) => session.resumeRun({ sessionId }));
