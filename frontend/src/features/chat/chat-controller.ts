import { msg } from "@lit/localize";
import type { ReactiveController, ReactiveControllerHost } from "lit";
import { queryClient } from "@api/query-client";
import { api } from "@api/api";
import { parseSessionId, type SessionId } from "@api/identifiers";
import type {
  SessionMessageAttachmentResponse,
  SessionResponse,
  SessionStreamEvent,
  SubmitOnboardingAnswerRequest,
} from "@api/client";
import { sessionQuery } from "@api/queries";
import { emit, errorMessage } from "@shared/events";
import { Feed } from "@shared/feed";
import { chatReducer, createInitialChatState, type ChatAction } from "./state/chat-reducer";
import { streamCompleteOnboarding, streamSendMessage, streamWatchRun } from "./api/session-stream";
import type { ChatAttachment } from "./components/attachments/attachment-types";

type Host = ReactiveControllerHost & HTMLElement;

/** Session orchestration is independent of templates. A revision owns every async result. */
export class ChatController implements ReactiveController {
  state = createInitialChatState();
  session?: SessionResponse;
  id: SessionId | "" = "";
  loading = false;
  busy = false;
  stopping = false;
  error = "";
  modelId?: string;
  /** Every event of the running turn, published before the state reflects it. */
  readonly stream = new Feed<SessionStreamEvent>();
  private revision = 0;
  private abort?: AbortController;
  private stopTimer?: number;
  constructor(private host: Host) {
    host.addController(this);
  }
  hostDisconnected(): void {
    this.cancel();
  }
  private dispatch(action: ChatAction): void {
    this.state = chatReducer(this.state, action);
    this.host.requestUpdate();
  }
  private cancel(): void {
    this.revision++;
    this.abort?.abort();
    window.clearTimeout(this.stopTimer);
    this.busy = false;
    this.stopping = false;
  }
  async open(id: SessionId | ""): Promise<void> {
    if (id === this.id && (this.session || !id)) {
      return;
    }
    this.cancel();
    this.id = id;
    this.session = undefined;
    this.error = "";
    this.dispatch({ type: "session/reset" });
    if (!id) {
      this.loading = false;
      return;
    }
    const revision = this.revision;
    this.loading = true;
    this.host.requestUpdate();
    try {
      const session = await queryClient.fetchQuery({ ...sessionQuery(id), staleTime: 0 });
      if (revision === this.revision) {
        this.accept(session);
      }
    } catch (error) {
      if (revision === this.revision) {
        this.error = errorMessage(error);
      }
    } finally {
      if (revision === this.revision) {
        this.loading = false;
        this.host.requestUpdate();
      }
    }
    if (revision === this.revision && this.session) {
      void this.follow(id);
    }
  }
  /**
   * Rejoins a turn that outlived its socket, for example after a reload. The turn replays
   * onto the loaded session, which holds the state from before the turn began.
   */
  private async follow(sessionId: SessionId): Promise<void> {
    const revision = this.revision;
    const { runId } = await api.session.getActiveRun({ sessionId }).catch(() => ({ runId: null }));
    if (!runId || revision !== this.revision || this.busy) {
      return;
    }
    await this.run(async (signal) => {
      this.dispatch({ type: "stream/started" });
      await this.turn(signal, () =>
        streamWatchRun(sessionId, runId, {
          signal,
          onEvent: (event) => this.receive(event, signal),
        }),
      );
    });
  }
  private accept(session: SessionResponse): void {
    this.session = session;
    this.dispatch({ type: "session/loaded", session });
    emit(this.host, "session-changed");
  }
  async refresh(): Promise<void> {
    const revision = this.revision;
    const id = this.id;
    if (!id) {
      return;
    }
    const session = await queryClient.fetchQuery({ ...sessionQuery(id), staleTime: 0 });
    if (revision === this.revision) {
      this.accept(session);
    }
  }
  async send(text: string, attachments: ChatAttachment[]): Promise<boolean> {
    if (this.busy || this.loading || (!text.trim() && !attachments.length)) {
      return false;
    }
    return this.run(async (signal) => {
      let sessionId = this.id;
      if (!sessionId) {
        const session = await api.session.create({ signal });
        signal.throwIfAborted();
        const created = parseSessionId(session.id);
        if (!created) {
          throw new TypeError("Invalid session ID");
        }
        sessionId = this.id = created;
        this.accept(session);
        emit(this.host, "session-created", created);
      }
      const images = await Promise.all(
        attachments
          .filter((item) => item.kind === "image")
          .map(async (item) => {
            if (item.storageKey) {
              return {
                id: item.id,
                storageKey: item.storageKey,
                contentType: item.contentType!,
                fileName: item.title,
                sizeBytes: item.sizeBytes!,
              };
            }
            if (!item.file) {
              throw new Error(
                msg("Die Bilddatei ist nicht mehr verfügbar. Bitte erneut hinzufügen."),
              );
            }
            const image = await api.imageAttachments.upload({ file: item.file }, { signal });
            return {
              id: image.id,
              storageKey: image.storageKey,
              contentType: image.contentType,
              fileName: image.fileName,
              sizeBytes: image.sizeBytes,
            };
          }),
      );
      signal.throwIfAborted();
      const references = attachments.flatMap<SessionMessageAttachmentResponse>((item) => {
        if (item.kind !== "spotify-playlist" && item.kind !== "spotify-artist") {
          return [];
        }
        return [
          {
            kind: item.kind,
            externalId: item.spotifyId ?? item.id,
            spotifyId: item.spotifyId ?? item.id,
            title: item.title,
            subtitle: item.subtitle ?? null,
            imageUrl: item.imageUrl ?? null,
          },
        ];
      });
      const content = text.trim() || msg("Analysiere die angehängten Bilder.");
      this.dispatch({
        type: "stream/started",
        userMessage: {
          content,
          attachments: references,
          imageAttachments: attachments.flatMap((item) =>
            item.kind === "image" && item.imageUrl ? [item.imageUrl] : [],
          ),
          userCurationEvents: this.session?.unconsumedUserCurationEvents ?? [],
        },
      });
      await this.turn(signal, () =>
        streamSendMessage(
          sessionId,
          { content, attachments: references, imageAttachments: images },
          {
            signal,
            modelId: this.modelId,
            onEvent: (event) => this.receive(event, signal),
          },
        ),
      );
    });
  }
  async answer(answers: SubmitOnboardingAnswerRequest[], complete: boolean): Promise<void> {
    const sessionId = this.id;
    if (this.busy || !sessionId) {
      return;
    }
    await this.run(async (signal) => {
      for (const answer of answers) {
        await api.session.submitOnboardingAnswer({ sessionId, ...answer }, { signal });
      }
      if (complete) {
        this.dispatch({ type: "stream/started" });
        await this.turn(signal, () =>
          streamCompleteOnboarding(sessionId, {
            signal,
            modelId: this.modelId,
            onEvent: (event) => this.receive(event, signal),
          }),
        );
      }
    });
  }
  /** Shows a failed turn in the transcript before `run` reports its error. */
  private async turn(signal: AbortSignal, stream: () => Promise<void>): Promise<void> {
    try {
      await stream();
    } catch (error) {
      if (!signal.aborted) {
        this.dispatch({ type: "stream/failed", message: errorMessage(error) });
      }
      throw error;
    }
  }
  private receive(event: SessionStreamEvent, signal: AbortSignal): void {
    if (signal.aborted) {
      return;
    }
    this.stream.publish(event);
    this.dispatch({ type: "stream/event", event });
  }
  private async run(operation: (signal: AbortSignal) => Promise<void>): Promise<boolean> {
    const revision = this.revision;
    const abort = new AbortController();
    this.abort = abort;
    this.busy = true;
    this.error = "";
    this.host.requestUpdate();
    let succeeded = false;
    try {
      await operation(abort.signal);
      abort.signal.throwIfAborted();
      succeeded = true;
      await this.refresh();
    } catch (error) {
      if (!abort.signal.aborted && revision === this.revision) {
        this.error = errorMessage(error);
      }
    } finally {
      if (revision === this.revision) {
        this.busy = false;
        this.stopping = false;
        window.clearTimeout(this.stopTimer);
        this.dispatch({ type: "stream/finished" });
        emit(this.host, "session-changed");
      }
    }
    return succeeded;
  }
  /**
   * Pauses the running turn after its current step, or resumes a paused one.
   * The stream reports the new run status once the agent applied it.
   */
  async togglePause(): Promise<void> {
    if (!this.busy || this.stopping || !this.id || !this.state.isStreaming) {
      return;
    }
    try {
      const run = { sessionId: this.id };
      await (this.state.runStatus === "paused"
        ? api.session.resumeRun(run)
        : api.session.pauseRun(run));
    } catch (error) {
      this.error = errorMessage(error);
      this.host.requestUpdate();
    }
  }
  async stop(): Promise<void> {
    if (!this.busy || this.stopping) {
      return;
    }
    this.stopping = true;
    this.host.requestUpdate();
    const abort = this.abort;
    try {
      if (this.id && this.state.isStreaming) {
        await api.session.stopRun({ sessionId: this.id });
      }
      this.stopTimer = window.setTimeout(() => abort?.abort(), 1500);
    } catch (error) {
      this.error = errorMessage(error);
      abort?.abort();
    }
    this.host.requestUpdate();
  }
}
