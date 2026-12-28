export { createClient, type PrompsterClient } from "./client.ts";
export type {
  ClientOptions,
  WebSocketOptions,
  WebSocketAdapter,
  WebSocketConnectOptions,
} from "./context.ts";
export type {
  ClientAuth,
  AuthContext,
  AuthCredentials,
} from "./transport/auth.ts";
export { problemFrom } from "./problems.ts";
export type { ProblemByCode } from "./problems.ts";
export {
  ApiError,
  ProblemError,
  ProtocolError,
  TransportError,
  type Problem,
  type ValidationIssue,
} from "./transport/problem.ts";
export type { HttpOptions } from "./transport/http.ts";
export {
  HttpError,
  HttpTimeoutError,
  isHttpError,
} from "./transport/http-errors.ts";
export type {
  ClientTransport,
  WebSocketClientCall,
  WebSocketClientCallOutcome,
  WebSocketClientMiddleware,
  WebSocketConnectionState,
  WebSocketStreamInfo,
  WebSocketStreamOverflowHandler,
  ConnectionName,
  Endpoint,
  WebSocketRequestOptions,
} from "./transport/websocket/index.ts";
export {
  WebSocketError,
  WebSocketConnectError,
  WebSocketConnectionLostError,
  WebSocketRemoteError,
  WebSocketRequestTimeoutError,
  WebSocketResponseValidationError,
  WebSocketTransportError,
} from "./transport/websocket/index.ts";
export const problemCodes = {
  authenticationRequired: "authentication_required",
  internalError: "internal_error",
  invalidImageAttachment: "invalid_image_attachment",
  invalidSessionPhaseTransition: "invalid_session_phase_transition",
  invalidSpotifyTrackUri: "invalid_spotify_track_uri",
  noCurrentAssistantMessage: "no_current_assistant_message",
  noPendingToolCallSequence: "no_pending_tool_call_sequence",
  pendingToolCalls: "pending_tool_calls",
  playlistTrackLimitExceeded: "playlist_track_limit_exceeded",
  playlistTrackNotFound: "playlist_track_not_found",
  serviceNotReady: "service_not_ready",
  sessionAccessDenied: "session_access_denied",
  sessionExportRequiresSpotifyConnection: "session_export_requires_spotify_connection",
  sessionInvalid: "session_invalid",
  sessionNotFound: "session_not_found",
  sessionPlaylistEmpty: "session_playlist_empty",
  sessionPlaylistMissingSpotifyTracks: "session_playlist_missing_spotify_tracks",
  sessionRunFailed: "session_run_failed",
  sessionRunInProgress: "session_run_in_progress",
  sessionRunInterrupted: "session_run_interrupted",
  spotifyConnectionNotFound: "spotify_connection_not_found",
  spotifyTokenRevoked: "spotify_token_revoked",
  spotifyTrackNotFound: "spotify_track_not_found",
  spotifyTrackYearMissing: "spotify_track_year_missing",
  toolCallAlreadyResolved: "tool_call_already_resolved",
  toolCallNotFound: "tool_call_not_found",
  userCurationEventAlreadyConsumed: "user_curation_event_already_consumed",
  userCurationEventMissingTrackYear: "user_curation_event_missing_track_year",
  userCurationEventNotFound: "user_curation_event_not_found",
  validationError: "validation_error",
} as const;
export type {
  AuthenticationRequiredProblem,
  InternalServerProblem,
  InvalidImageAttachmentProblem,
  InvalidImageAttachmentProblemEmbedded,
  RequestValidationProblem,
  SessionInvalidProblem,
} from "./models.ts";
export { InvalidImageAttachmentError as WebSocketInvalidImageAttachmentError } from "./transport/websocket/index.ts";
export * as auth from "./auth/index.ts";
export * as imageAttachments from "./imageAttachments/index.ts";
export * as llm from "./llm/index.ts";
export * as session from "./session/index.ts";
export * as spotify from "./spotify/index.ts";
export * as system from "./system/index.ts";
export * as users from "./users/index.ts";
