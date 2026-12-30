import { ApiError, type Problem } from "./transport/values.js";

export class ServiceNotReady extends ApiError<undefined> {}
export class InvalidOAuthState extends ApiError<undefined> {}
export class SessionInvalid extends ApiError<undefined> {}
export class AuthenticationRequired extends ApiError<undefined> {}
export class SpotifyConnectionNotFound extends ApiError<undefined> {}
export class SpotifyTokenRevoked extends ApiError<undefined> {}
export class SessionNotFound extends ApiError<undefined> {}
export class SessionAccessDenied extends ApiError<undefined> {}
export class PlaylistTrackLimitExceeded extends ApiError<undefined> {}
export class PlaylistTrackNotFound extends ApiError<undefined> {}
export class UserCurationEventNotFound extends ApiError<undefined> {}
export class UserCurationEventAlreadyConsumed extends ApiError<undefined> {}
export class UserCurationEventMissingTrackYear extends ApiError<undefined> {}
export class InvalidImageAttachment extends ApiError<undefined> {}
export class InvalidSpotifyTrackUri extends ApiError<undefined> {}
export class SpotifyTrackNotFound extends ApiError<undefined> {}
export class SpotifyTrackYearMissing extends ApiError<undefined> {}
export class SessionPlaylistEmpty extends ApiError<undefined> {}
export class PendingToolCalls extends ApiError<undefined> {}
export class SessionRunInProgress extends ApiError<undefined> {}
export class SessionRunFailed extends ApiError<undefined> {}
export class SessionRunInterrupted extends ApiError<undefined> {}
export class NoCurrentAssistantMessage extends ApiError<undefined> {}
export class NoPendingToolCallSequence extends ApiError<undefined> {}
export class ToolCallAlreadyResolved extends ApiError<undefined> {}
export class ToolCallNotFound extends ApiError<undefined> {}
export class ForbiddenOrigin extends ApiError<undefined> {}
export class InvalidSessionPhaseTransition extends ApiError<undefined> {}
export class SessionPlaylistMissingSpotifyTracks extends ApiError<undefined> {}
export class SessionExportRequiresSpotifyConnection extends ApiError<undefined> {}

export function decodeError(error: Problem): ApiError {
  switch (error.code) {
    case "service_not_ready": return new ServiceNotReady(error, undefined);
    case "invalid_o_auth_state": return new InvalidOAuthState(error, undefined);
    case "session_invalid": return new SessionInvalid(error, undefined);
    case "authentication_required": return new AuthenticationRequired(error, undefined);
    case "spotify_connection_not_found": return new SpotifyConnectionNotFound(error, undefined);
    case "spotify_token_revoked": return new SpotifyTokenRevoked(error, undefined);
    case "session_not_found": return new SessionNotFound(error, undefined);
    case "session_access_denied": return new SessionAccessDenied(error, undefined);
    case "playlist_track_limit_exceeded": return new PlaylistTrackLimitExceeded(error, undefined);
    case "playlist_track_not_found": return new PlaylistTrackNotFound(error, undefined);
    case "user_curation_event_not_found": return new UserCurationEventNotFound(error, undefined);
    case "user_curation_event_already_consumed": return new UserCurationEventAlreadyConsumed(error, undefined);
    case "user_curation_event_missing_track_year": return new UserCurationEventMissingTrackYear(error, undefined);
    case "invalid_image_attachment": return new InvalidImageAttachment(error, undefined);
    case "invalid_spotify_track_uri": return new InvalidSpotifyTrackUri(error, undefined);
    case "spotify_track_not_found": return new SpotifyTrackNotFound(error, undefined);
    case "spotify_track_year_missing": return new SpotifyTrackYearMissing(error, undefined);
    case "session_playlist_empty": return new SessionPlaylistEmpty(error, undefined);
    case "pending_tool_calls": return new PendingToolCalls(error, undefined);
    case "session_run_in_progress": return new SessionRunInProgress(error, undefined);
    case "session_run_failed": return new SessionRunFailed(error, undefined);
    case "session_run_interrupted": return new SessionRunInterrupted(error, undefined);
    case "no_current_assistant_message": return new NoCurrentAssistantMessage(error, undefined);
    case "no_pending_tool_call_sequence": return new NoPendingToolCallSequence(error, undefined);
    case "tool_call_already_resolved": return new ToolCallAlreadyResolved(error, undefined);
    case "tool_call_not_found": return new ToolCallNotFound(error, undefined);
    case "forbidden_origin": return new ForbiddenOrigin(error, undefined);
    case "invalid_session_phase_transition": return new InvalidSessionPhaseTransition(error, undefined);
    case "session_playlist_missing_spotify_tracks": return new SessionPlaylistMissingSpotifyTracks(error, undefined);
    case "session_export_requires_spotify_connection": return new SessionExportRequiresSpotifyConnection(error, undefined);
    default: return new ApiError(error, error.data);
  }
}
