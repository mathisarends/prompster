import { Resource } from "../context.js";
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
  addSpotifyTrack(
    input: { sessionId: string; body: M.AddSpotifyPlaylistTrackRequest },
    options?: HttpOptions,
  ): Promise<M.PlaylistTrackResponse> {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/tracks/spotify`,
      {
        ...options,
        operation: "session.add_spotify_track",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  }

  /**
   * Add Track
   *
   * HTTP POST /api/v1/sessions/{session_id}/tracks
   */
  addTrack(
    input: { sessionId: string; body: M.AddPlaylistTrackRequest },
    options?: HttpOptions,
  ): Promise<M.PlaylistTrackResponse> {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/tracks`,
      {
        ...options,
        operation: "session.add_track",
        responses: { "201": ["application/json"] },
        body: input.body,
      },
    );
  }

  /**
   * Complete onboarding and stream the resulting session updates.
   *
   * WebSocket session.complete_onboarding
   */
  completeOnboarding(
    params: M.CompleteOnboardingParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<M.SessionStreamEvent>> {
    return Resource.context(this).websocket().then(
      (c) => c.session.completeOnboarding(params, options),
    );
  }

  /**
   * Create
   *
   * HTTP POST /api/v1/sessions
   */
  create(options?: HttpOptions): Promise<M.SessionResponse> {
    return Resource.context(this).http.post("/api/v1/sessions", {
      ...options,
      operation: "session.create",
      responses: { "201": ["application/json"] },
    });
  }

  /**
   * Delete
   *
   * HTTP DELETE /api/v1/sessions/{session_id}
   */
  delete(input: { sessionId: string }, options?: HttpOptions): Promise<void> {
    return Resource.context(this).http.delete(
      path`/api/v1/sessions/${input.sessionId}`,
      { ...options, operation: "session.delete", responses: { "204": [] } },
    );
  }

  /**
   * Export Pdf
   *
   * HTTP GET /api/v1/sessions/{session_id}/playlist/pdf
   */
  exportPdf(
    input: { sessionId: string; pages?: number | null },
    options?: HttpOptions,
  ): Promise<Blob> {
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
  }

  /**
   * Export the session playlist with retry updates and the final playlist.
   *
   * WebSocket session.export_spotify
   */
  exportSpotify(
    params: M.ExportSpotifyParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<M.SpotifyExportEvent>> {
    return Resource.context(this).websocket().then(
      (c) => c.session.exportSpotify(params, options),
    );
  }

  /**
   * Get
   *
   * HTTP GET /api/v1/sessions/{session_id}
   */
  get(
    input: { sessionId: string },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> {
    return Resource.context(this).http.get(
      path`/api/v1/sessions/${input.sessionId}`,
      {
        ...options,
        operation: "session.get",
        responses: { "200": ["application/json"] },
      },
    );
  }

  /**
   * Get Entry Kind Schema
   *
   * HTTP GET /api/v1/sessions/entries/kind/schema
   */
  getEntryKindSchema(options?: HttpOptions): Promise<M.EntryKindSchema> {
    return Resource.context(this).http.get(
      "/api/v1/sessions/entries/kind/schema",
      {
        ...options,
        operation: "session.get_entry_kind_schema",
        responses: { "200": ["application/json"] },
      },
    );
  }

  /**
   * List Sessions
   *
   * HTTP GET /api/v1/sessions
   */
  list(
    input: { q?: string | null; limit?: number; offset?: number } = {},
    options?: HttpOptions,
  ): Promise<M.SessionSummaryListResponse> {
    return Resource.context(this).http.get("/api/v1/sessions", {
      ...options,
      operation: "session.list",
      responses: { "200": ["application/json"] },
      query: { q: input.q, limit: input.limit, offset: input.offset },
    });
  }

  /**
   * Pause the running turn once its current step ends.
   *
   * WebSocket session.pause_run
   */
  pauseRun(
    params: M.SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> {
    return Resource.context(this).websocket().then(
      (c) => c.session.pauseRun(params, options),
    );
  }

  /**
   * Remove Track
   *
   * HTTP DELETE /api/v1/sessions/{session_id}/tracks/{track_id}
   */
  removeTrack(
    input: { sessionId: string; trackId: string },
    options?: HttpOptions,
  ): Promise<void> {
    return Resource.context(this).http.delete(
      path`/api/v1/sessions/${input.sessionId}/tracks/${input.trackId}`,
      {
        ...options,
        operation: "session.remove_track",
        responses: { "204": [] },
      },
    );
  }

  /**
   * Restore Curation Event
   *
   * HTTP POST /api/v1/sessions/{session_id}/curation-events/{event_id}/restore
   */
  restoreCurationEvent(
    input: { sessionId: string; eventId: string },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/curation-events/${input.eventId}/restore`,
      {
        ...options,
        operation: "session.restore_curation_event",
        responses: { "200": ["application/json"] },
      },
    );
  }

  /**
   * Resume a paused turn.
   *
   * WebSocket session.resume_run
   */
  resumeRun(
    params: M.SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> {
    return Resource.context(this).websocket().then(
      (c) => c.session.resumeRun(params, options),
    );
  }

  /**
   * Send a message and stream the resulting session updates.
   *
   * WebSocket session.send_message
   */
  sendMessage(
    params: M.SendMessageParams,
    options?: {
      readonly signal?: AbortSignal;
      readonly onReopen?: () => void | Promise<void>;
    },
  ): Promise<WebSocketStream<M.SessionStreamEvent>> {
    return Resource.context(this).websocket().then(
      (c) => c.session.sendMessage(params, options),
    );
  }

  /**
   * Star
   *
   * HTTP POST /api/v1/sessions/{session_id}/star
   */
  star(
    input: { sessionId: string },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/star`,
      {
        ...options,
        operation: "session.star",
        responses: { "200": ["application/json"] },
      },
    );
  }

  /**
   * Stop the running turn now, cancelling its current step.
   *
   * WebSocket session.stop_run
   */
  stopRun(
    params: M.SessionRunParams,
    options?: WebSocketRequestOptions,
  ): Promise<void> {
    return Resource.context(this).websocket().then(
      (c) => c.session.stopRun(params, options),
    );
  }

  /**
   * Submit Onboarding Answer
   *
   * HTTP POST /api/v1/sessions/{session_id}/onboarding-answer
   */
  submitOnboardingAnswer(
    input: { sessionId: string; body: M.SubmitOnboardingAnswerRequest },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/onboarding-answer`,
      {
        ...options,
        operation: "session.submit_onboarding_answer",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  }

  /**
   * Unstar
   *
   * HTTP POST /api/v1/sessions/{session_id}/unstar
   */
  unstar(
    input: { sessionId: string },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> {
    return Resource.context(this).http.post(
      path`/api/v1/sessions/${input.sessionId}/unstar`,
      {
        ...options,
        operation: "session.unstar",
        responses: { "200": ["application/json"] },
      },
    );
  }

  /**
   * Update
   *
   * HTTP PATCH /api/v1/sessions/{session_id}
   */
  update(
    input: { sessionId: string; body: M.SessionUpdateRequest },
    options?: HttpOptions,
  ): Promise<M.SessionResponse> {
    return Resource.context(this).http.patch(
      path`/api/v1/sessions/${input.sessionId}`,
      {
        ...options,
        operation: "session.update",
        responses: { "200": ["application/json"] },
        body: input.body,
      },
    );
  }
}
