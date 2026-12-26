import type * as M from "./models.js";
import { problemFrom as carriedProblem, type Problem } from "./runtime/problem.js";

/** The declared problem types of each code. */
export interface ProblemByCode {
  authentication_required: M.AuthenticationRequiredProblem;
  internal_error: M.InternalServerProblem;
  invalid_image_attachment: M.InvalidImageAttachmentProblem | M.InvalidImageAttachmentProblemEmbedded;
  invalid_session_phase_transition: M.InvalidSessionPhaseTransitionProblem;
  invalid_spotify_track_uri: M.InvalidSpotifyTrackUriProblem;
  no_current_assistant_message: M.NoCurrentAssistantMessageProblem;
  no_pending_tool_call_sequence: M.NoPendingToolCallSequenceProblem;
  pending_tool_calls: M.PendingToolCallsProblem;
  playlist_track_limit_exceeded: M.PlaylistTrackLimitExceededProblem | M.PlaylistTrackLimitExceededProblemEmbedded;
  playlist_track_not_found: M.PlaylistTrackNotFoundProblem | M.PlaylistTrackNotFoundProblemEmbedded;
  service_not_ready: M.ServiceNotReadyProblem;
  session_access_denied: M.SessionAccessDeniedProblem | M.SessionAccessDeniedProblemEmbedded;
  session_export_requires_spotify_connection: M.SessionExportRequiresSpotifyConnectionProblem;
  session_invalid: M.SessionInvalidProblem;
  session_not_found: M.SessionNotFoundProblem | M.SessionNotFoundProblemEmbedded;
  session_playlist_empty: M.SessionPlaylistEmptyProblem | M.SessionPlaylistEmptyProblemEmbedded;
  session_playlist_missing_spotify_tracks: M.SessionPlaylistMissingSpotifyTracksProblem;
  session_run_in_progress: M.SessionRunInProgressProblem;
  spotify_connection_not_found: M.SpotifyConnectionNotFoundProblem;
  spotify_token_revoked: M.SpotifyTokenRevokedProblem;
  spotify_track_not_found: M.SpotifyTrackNotFoundProblem;
  spotify_track_year_missing: M.SpotifyTrackYearMissingProblem;
  tool_call_already_resolved: M.ToolCallAlreadyResolvedProblem;
  tool_call_not_found: M.ToolCallNotFoundProblem;
  user_curation_event_already_consumed: M.UserCurationEventAlreadyConsumedProblem;
  user_curation_event_missing_track_year: M.UserCurationEventMissingTrackYearProblem;
  user_curation_event_not_found: M.UserCurationEventNotFoundProblem;
  validation_error: M.RequestValidationProblem;
}

/** Keeps undeclared codes distinct, so that comparing with a declared one narrows. */
declare enum UndeclaredCode {
  Code = "",
}

type AnyProblem =
  | ProblemByCode[keyof ProblemByCode]
  | (Problem & { code: UndeclaredCode });

/** Return the Problem an error carries, or `null` for unrelated failures.
 * Pass a declared `code` to receive only that problem with its extensions.
 */
export function problemFrom(error: unknown): AnyProblem | null;
export function problemFrom<Code extends keyof ProblemByCode>(
  error: unknown,
  code: Code,
): ProblemByCode[Code] | null;
export function problemFrom(error: unknown, code?: string): Problem | null {
  const problem = carriedProblem(error);
  return code === undefined || problem?.code === code ? problem : null;
}
