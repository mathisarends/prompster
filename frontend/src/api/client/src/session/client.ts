import { Resource } from "../context.ts";
import { download, type HttpOptions } from "../transport/http.ts";
import { path } from "../transport/url.ts";
import type {
  PlaylistTrackResponse,
  SessionStreamEvent,
  SpotifyExportEvent,
} from "./events.ts";
import type {
  ActiveRunResponse,
  AddPlaylistTrackRequest,
  AddSpotifyPlaylistTrackRequest,
  CompleteOnboardingParams,
  EntryKindSchema,
  ExportSpotifyParams,
  PlaylistTrackId,
  SendMessageParams,
  SessionId,
  SessionResponse,
  SessionRunParams,
  SessionSummaryListResponse,
  SessionUpdateRequest,
  SubmitOnboardingAnswerRequest,
  UserCurationEventId,
  WatchRunParams,
} from "./models.ts";
import {
  withAddSpotifyTrackErrors,
  withAddTrackErrors,
  withCompleteOnboardingErrors,
  withCreateErrors,
  withDeleteErrors,
  withExportPdfErrors,
  withExportSpotifyErrors,
  withGetActiveRunErrors,
  withGetEntryKindSchemaErrors,
  withGetErrors,
  withListErrors,
  withPauseRunErrors,
  withRemoveTrackErrors,
  withRestoreCurationEventErrors,
  withResumeRunErrors,
  withSendMessageErrors,
  withStarErrors,
  withStopRunErrors,
  withSubmitOnboardingAnswerErrors,
  withUnstarErrors,
  withUpdateErrors,
  withWatchRunErrors,
} from "./errors.ts";
import type {
  WebSocketRequestOptions,
  WebSocketStream,
} from "../transport/websocket/core.ts";

export class SessionClient extends Resource {
  /**
   * Add Spotify Track
   *
   * HTTP POST /api/v1/sessions/{session_id}/tracks/spotify
   */
  readonly addSpotifyTrack = withAddSpotifyTrackErrors((
    input: { sessionId: SessionId; body: AddSpotifyPlaylistTrackRequest },
    options?: HttpOptions,
  ): Promise<PlaylistTrackResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/tracks/spotify`,
      {
        ...options,
        operation: "session.add_spotify_track",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  });

  /**
   * Add Track
   *
   * HTTP POST /api/v1/sessions/{session_id}/tracks
   */
  readonly addTrack = withAddTrackErrors((
    input: { sessionId: SessionId; body: AddPlaylistTrackRequest },
    options?: HttpOptions,
  ): Promise<PlaylistTrackResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/tracks`,
      {
        ...options,
        operation: "session.add_track",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  });

  /**
   * Complete onboarding and stream the resulting session updates.
   *
   * WebSocket session.complete_onboarding
   */
  readonly completeOnboarding = withCompleteOnboardingErrors((
    params: CompleteOnboardingParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<SessionStreamEvent>> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.completeOnboarding(params, options),
    );
  });

  /**
   * Create
   *
   * HTTP POST /api/v1/sessions
   */
  readonly create = withCreateErrors((
    options?: HttpOptions,
  ): Promise<SessionResponse> => {
    return Resource.context(this).http.post("/api/v1/sessions", {
      ...options,
      operation: "session.create",
      responses: { "201": ["application/json"] },
    });
  });

  /**
   * Delete
   *
   * HTTP DELETE /api/v1/sessions/{session_id}
   */
  readonly delete = withDeleteErrors((
    input: { sessionId: SessionId },
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.delete(
      path`/api/v1/sessions/${input.sessionId}`,
      { ...options, operation: "session.delete", responses: { "204": [] } },
    );
  });

  /**
   * Export Pdf
   *
   * HTTP GET /api/v1/sessions/{session_id}/playlist/pdf
   */
  readonly exportPdf = withExportPdfErrors(download((
    stream: boolean,
    input: { sessionId: SessionId; pages?: number | null },
    options?: HttpOptions,
  ) => {
    return Resource.context(this).http.get(
      path`/api/v1/sessions/${input.sessionId}/playlist/pdf`,
      {
        ...options,
        operation: "session.export_pdf",
        responses: { "200": ["application/pdf"] },
        query: { pages: input.pages },
        accept: "application/pdf",
        stream,
      },
    );
  }));

  /**
   * Export the session playlist with retry updates and the final playlist.
   *
   * WebSocket session.export_spotify
   */
  readonly exportSpotify = withExportSpotifyErrors((
    params: ExportSpotifyParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<SpotifyExportEvent>> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.exportSpotify(params, options),
    );
  });

  /**
   * Get
   *
   * HTTP GET /api/v1/sessions/{session_id}
   */
  readonly get = withGetErrors((
    input: { sessionId: SessionId },
    options?: HttpOptions,
  ): Promise<SessionResponse> => {
    return Resource.context(this).http.get(
      path`/api/v1/sessions/${input.sessionId}`,
      {
        ...options,
        operation: "session.get",
        responses: { "200": ["application/json"] },
      },
    );
  });

  /**
   * Get Active Run
   *
   * HTTP GET /api/v1/sessions/{session_id}/run
   */
  readonly getActiveRun = withGetActiveRunErrors((
    input: { sessionId: SessionId },
    options?: HttpOptions,
  ): Promise<ActiveRunResponse> => {
    return Resource.context(this).http.get(
      path`/api/v1/sessions/${input.sessionId}/run`,
      {
        ...options,
        operation: "session.get_active_run",
        responses: { "200": ["application/json"] },
      },
    );
  });

  /**
   * Get Entry Kind Schema
   *
   * HTTP GET /api/v1/sessions/entries/kind/schema
   */
  readonly getEntryKindSchema = withGetEntryKindSchemaErrors((
    options?: HttpOptions,
  ): Promise<EntryKindSchema> => {
    return Resource.context(this).http.get(
      "/api/v1/sessions/entries/kind/schema",
      {
        ...options,
        operation: "session.get_entry_kind_schema",
        responses: { "200": ["application/json"] },
      },
    );
  });

  /**
   * List
   *
   * HTTP GET /api/v1/sessions
   */
  readonly list = withListErrors((
    input: { q?: string | null; limit?: number; offset?: number } = {},
    options?: HttpOptions,
  ): Promise<SessionSummaryListResponse> => {
    return Resource.context(this).http.get("/api/v1/sessions", {
      ...options,
      operation: "session.list",
      responses: { "200": ["application/json"] },
      query: { q: input.q, limit: input.limit, offset: input.offset },
    });
  });

  /**
   * Pause the running turn once its current step ends.
   *
   * WebSocket session.pause_run
   */
  readonly pauseRun = withPauseRunErrors((
    params: SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.pauseRun(params, options),
    );
  });

  /**
   * Remove Track
   *
   * HTTP DELETE /api/v1/sessions/{session_id}/tracks/{track_id}
   */
  readonly removeTrack = withRemoveTrackErrors((
    input: { sessionId: SessionId; trackId: PlaylistTrackId },
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.delete(
      path`/api/v1/sessions/${input.sessionId}/tracks/${input.trackId}`,
      {
        ...options,
        operation: "session.remove_track",
        responses: { "204": [] },
      },
    );
  });

  /**
   * Restore Curation Event
   *
   * HTTP POST /api/v1/sessions/{session_id}/curation-events/{event_id}/restore
   */
  readonly restoreCurationEvent = withRestoreCurationEventErrors((
    input: { sessionId: SessionId; eventId: UserCurationEventId },
    options?: HttpOptions,
  ): Promise<SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/curation-events/${input.eventId}/restore`,
      {
        ...options,
        operation: "session.restore_curation_event",
        responses: { "200": ["application/json"] },
      },
    );
  });

  /**
   * Resume a paused turn.
   *
   * WebSocket session.resume_run
   */
  readonly resumeRun = withResumeRunErrors((
    params: SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.resumeRun(params, options),
    );
  });

  /**
   * Send a message and stream the resulting session updates.
   *
   * WebSocket session.send_message
   */
  readonly sendMessage = withSendMessageErrors((
    params: SendMessageParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<SessionStreamEvent>> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.sendMessage(params, options),
    );
  });

  /**
   * Star
   *
   * HTTP POST /api/v1/sessions/{session_id}/star
   */
  readonly star = withStarErrors((
    input: { sessionId: SessionId },
    options?: HttpOptions,
  ): Promise<SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/star`,
      {
        ...options,
        operation: "session.star",
        responses: { "200": ["application/json"] },
      },
    );
  });

  /**
   * Stop the running turn now, cancelling its current step.
   *
   * WebSocket session.stop_run
   */
  readonly stopRun = withStopRunErrors((
    params: SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.stopRun(params, options),
    );
  });

  /**
   * Submit Onboarding Answer
   *
   * HTTP POST /api/v1/sessions/{session_id}/onboarding-answer
   */
  readonly submitOnboardingAnswer = withSubmitOnboardingAnswerErrors((
    input: { sessionId: SessionId; body: SubmitOnboardingAnswerRequest },
    options?: HttpOptions,
  ): Promise<SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/onboarding-answer`,
      {
        ...options,
        operation: "session.submit_onboarding_answer",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  });

  /**
   * Unstar
   *
   * HTTP POST /api/v1/sessions/{session_id}/unstar
   */
  readonly unstar = withUnstarErrors((
    input: { sessionId: SessionId },
    options?: HttpOptions,
  ): Promise<SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/unstar`,
      {
        ...options,
        operation: "session.unstar",
        responses: { "200": ["application/json"] },
      },
    );
  });

  /**
   * Update
   *
   * HTTP PATCH /api/v1/sessions/{session_id}
   */
  readonly update = withUpdateErrors((
    input: { sessionId: SessionId; body: SessionUpdateRequest },
    options?: HttpOptions,
  ): Promise<SessionResponse> => {
    return Resource.context(this).http.patch(
      path`/api/v1/sessions/${input.sessionId}`,
      {
        ...options,
        operation: "session.update",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  });

  /**
   * Stream a queued or running turn from its first update.
   *
   * WebSocket session.watch_run
   */
  readonly watchRun = withWatchRunErrors((
    params: WatchRunParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<SessionStreamEvent>> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.watchRun(params, options),
    );
  });
}
