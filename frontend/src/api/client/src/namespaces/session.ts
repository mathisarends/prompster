import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";
import { path } from "../runtime/url.js";
import type {
  WebSocketRequestOptions,
  WebSocketStream,
} from "../runtime/websocket/core.js";

export class SessionApi extends Resource {
  /**
   * Add Spotify Track
   *
   * HTTP POST /api/v1/sessions/{session_id}/tracks/spotify
   */
  readonly addSpotifyTrack = Object.assign((
    input: { sessionId: M.SessionId; body: M.AddSpotifyPlaylistTrackRequest },
    options?: HttpOptions,
  ): Promise<M.PlaylistTrackResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/tracks/spotify`,
      {
        ...options,
        operation: "session.add_spotify_track",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  }, { problemFrom: operations.SessionAddSpotifyTrackProblem });

  /**
   * Add Track
   *
   * HTTP POST /api/v1/sessions/{session_id}/tracks
   */
  readonly addTrack = Object.assign((
    input: { sessionId: M.SessionId; body: M.AddPlaylistTrackRequest },
    options?: HttpOptions,
  ): Promise<M.PlaylistTrackResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/tracks`,
      {
        ...options,
        operation: "session.add_track",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  }, { problemFrom: operations.SessionAddTrackProblem });

  /**
   * Complete onboarding and stream the resulting session updates.
   *
   * WebSocket session.complete_onboarding
   */
  readonly completeOnboarding = Object.assign((
    params: M.CompleteOnboardingParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<M.SessionStreamEvent>> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.completeOnboarding(params, options),
    );
  }, { problemFrom: operations.SessionCompleteOnboardingProblem });

  /**
   * Create
   *
   * HTTP POST /api/v1/sessions
   */
  readonly create = Object.assign((
    options?: HttpOptions,
  ): Promise<M.SessionResponse> => {
    return Resource.context(this).http.post("/api/v1/sessions", {
      ...options,
      operation: "session.create",
      responses: { "201": ["application/json"] },
    });
  }, { problemFrom: operations.SessionCreateProblem });

  /**
   * Delete
   *
   * HTTP DELETE /api/v1/sessions/{session_id}
   */
  readonly delete = Object.assign((
    input: { sessionId: M.SessionId },
    options?: HttpOptions,
  ): Promise<void> => {
    return Resource.context(this).http.delete(
      path`/api/v1/sessions/${input.sessionId}`,
      { ...options, operation: "session.delete", responses: { "204": [] } },
    );
  }, { problemFrom: operations.SessionDeleteProblem });

  /**
   * Export Pdf
   *
   * HTTP GET /api/v1/sessions/{session_id}/playlist/pdf
   */
  readonly exportPdf = Object.assign((
    input: { sessionId: M.SessionId; pages?: number | null },
    options?: HttpOptions,
  ): Promise<Blob> => {
    return Resource.context(this).http.get(
      path`/api/v1/sessions/${input.sessionId}/playlist/pdf`,
      {
        ...options,
        operation: "session.export_pdf",
        responses: { "200": ["application/pdf"] },
        query: { pages: input.pages },
        accept: "application/pdf",
      },
    );
  }, { problemFrom: operations.SessionExportPdfProblem });

  /**
   * Export the session playlist with retry updates and the final playlist.
   *
   * WebSocket session.export_spotify
   */
  readonly exportSpotify = Object.assign((
    params: M.ExportSpotifyParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<M.SpotifyExportEvent>> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.exportSpotify(params, options),
    );
  }, { problemFrom: operations.SessionExportSpotifyProblem });

  /**
   * Get
   *
   * HTTP GET /api/v1/sessions/{session_id}
   */
  readonly get = Object.assign((
    input: { sessionId: M.SessionId },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> => {
    return Resource.context(this).http.get(
      path`/api/v1/sessions/${input.sessionId}`,
      {
        ...options,
        operation: "session.get",
        responses: { "200": ["application/json"] },
      },
    );
  }, { problemFrom: operations.SessionGetProblem });

  /**
   * Get Entry Kind Schema
   *
   * HTTP GET /api/v1/sessions/entries/kind/schema
   */
  readonly getEntryKindSchema = Object.assign((
    options?: HttpOptions,
  ): Promise<M.EntryKindSchema> => {
    return Resource.context(this).http.get(
      "/api/v1/sessions/entries/kind/schema",
      {
        ...options,
        operation: "session.get_entry_kind_schema",
        responses: { "200": ["application/json"] },
      },
    );
  }, { problemFrom: operations.SessionGetEntryKindSchemaProblem });

  /**
   * List
   *
   * HTTP GET /api/v1/sessions
   */
  readonly list = Object.assign((
    input: { q?: string | null; limit?: number; offset?: number } = {},
    options?: HttpOptions,
  ): Promise<M.SessionSummaryListResponse> => {
    return Resource.context(this).http.get("/api/v1/sessions", {
      ...options,
      operation: "session.list",
      responses: { "200": ["application/json"] },
      query: { q: input.q, limit: input.limit, offset: input.offset },
    });
  }, { problemFrom: operations.SessionListProblem });

  /**
   * Pause the running turn once its current step ends.
   *
   * WebSocket session.pause_run
   */
  readonly pauseRun = Object.assign((
    params: M.SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.pauseRun(params, options),
    );
  }, { problemFrom: operations.SessionPauseRunProblem });

  /**
   * Remove Track
   *
   * HTTP DELETE /api/v1/sessions/{session_id}/tracks/{track_id}
   */
  readonly removeTrack = Object.assign((
    input: { sessionId: M.SessionId; trackId: M.PlaylistTrackId },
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
  }, { problemFrom: operations.SessionRemoveTrackProblem });

  /**
   * Restore Curation Event
   *
   * HTTP POST /api/v1/sessions/{session_id}/curation-events/{event_id}/restore
   */
  readonly restoreCurationEvent = Object.assign((
    input: { sessionId: M.SessionId; eventId: M.UserCurationEventId },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/curation-events/${input.eventId}/restore`,
      {
        ...options,
        operation: "session.restore_curation_event",
        responses: { "200": ["application/json"] },
      },
    );
  }, { problemFrom: operations.SessionRestoreCurationEventProblem });

  /**
   * Resume a paused turn.
   *
   * WebSocket session.resume_run
   */
  readonly resumeRun = Object.assign((
    params: M.SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.resumeRun(params, options),
    );
  }, { problemFrom: operations.SessionResumeRunProblem });

  /**
   * Send a message and stream the resulting session updates.
   *
   * WebSocket session.send_message
   */
  readonly sendMessage = Object.assign((
    params: M.SendMessageParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<M.SessionStreamEvent>> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.sendMessage(params, options),
    );
  }, { problemFrom: operations.SessionSendMessageProblem });

  /**
   * Star
   *
   * HTTP POST /api/v1/sessions/{session_id}/star
   */
  readonly star = Object.assign((
    input: { sessionId: M.SessionId },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/star`,
      {
        ...options,
        operation: "session.star",
        responses: { "200": ["application/json"] },
      },
    );
  }, { problemFrom: operations.SessionStarProblem });

  /**
   * Stop the running turn now, cancelling its current step.
   *
   * WebSocket session.stop_run
   */
  readonly stopRun = Object.assign((
    params: M.SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> => {
    return Resource.context(this).websocket().then(
      (c) => c.session.stopRun(params, options),
    );
  }, { problemFrom: operations.SessionStopRunProblem });

  /**
   * Submit Onboarding Answer
   *
   * HTTP POST /api/v1/sessions/{session_id}/onboarding-answer
   */
  readonly submitOnboardingAnswer = Object.assign((
    input: { sessionId: M.SessionId; body: M.SubmitOnboardingAnswerRequest },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/onboarding-answer`,
      {
        ...options,
        operation: "session.submit_onboarding_answer",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  }, { problemFrom: operations.SessionSubmitOnboardingAnswerProblem });

  /**
   * Unstar
   *
   * HTTP POST /api/v1/sessions/{session_id}/unstar
   */
  readonly unstar = Object.assign((
    input: { sessionId: M.SessionId },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> => {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/unstar`,
      {
        ...options,
        operation: "session.unstar",
        responses: { "200": ["application/json"] },
      },
    );
  }, { problemFrom: operations.SessionUnstarProblem });

  /**
   * Update
   *
   * HTTP PATCH /api/v1/sessions/{session_id}
   */
  readonly update = Object.assign((
    input: { sessionId: M.SessionId; body: M.SessionUpdateRequest },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> => {
    return Resource.context(this).http.patch(
      path`/api/v1/sessions/${input.sessionId}`,
      {
        ...options,
        operation: "session.update",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  }, { problemFrom: operations.SessionUpdateProblem });
}
