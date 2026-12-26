import type * as M from "./models.js";
import {
  ProblemError,
  problemFrom as carriedProblem,
  type Problem,
} from "./runtime/problem.js";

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

type Carried =
  | ProblemByCode[keyof ProblemByCode]
  | (Problem & { code: UndeclaredCode });

/** Return the Problem an error carries, or `null` for unrelated failures.
 * Pass a declared `code` to receive only that problem with its extensions.
 */
export function problemFrom(error: unknown): Carried | null;
export function problemFrom<Code extends keyof ProblemByCode>(
  error: unknown,
  code: Code,
): ProblemByCode[Code] | null;
export function problemFrom(error: unknown, code?: string): Problem | null {
  const problem = carriedProblem(error);
  if (!problem || (code !== undefined && problem.code !== code)) return null;
  switch (problem.code) {
    case "authentication_required":
      return isAuthenticationRequiredProblem(problem) ? problem : null;
    case "internal_error":
      return isInternalServerProblem(problem) ? problem : null;
    case "invalid_image_attachment":
      return isInvalidImageAttachmentProblem(problem) || isInvalidImageAttachmentProblemEmbedded(problem) ? problem : null;
    case "invalid_session_phase_transition":
      return isInvalidSessionPhaseTransitionProblem(problem) ? problem : null;
    case "invalid_spotify_track_uri":
      return isInvalidSpotifyTrackUriProblem(problem) ? problem : null;
    case "no_current_assistant_message":
      return isNoCurrentAssistantMessageProblem(problem) ? problem : null;
    case "no_pending_tool_call_sequence":
      return isNoPendingToolCallSequenceProblem(problem) ? problem : null;
    case "pending_tool_calls":
      return isPendingToolCallsProblem(problem) ? problem : null;
    case "playlist_track_limit_exceeded":
      return isPlaylistTrackLimitExceededProblem(problem) || isPlaylistTrackLimitExceededProblemEmbedded(problem) ? problem : null;
    case "playlist_track_not_found":
      return isPlaylistTrackNotFoundProblem(problem) || isPlaylistTrackNotFoundProblemEmbedded(problem) ? problem : null;
    case "service_not_ready":
      return isServiceNotReadyProblem(problem) ? problem : null;
    case "session_access_denied":
      return isSessionAccessDeniedProblem(problem) || isSessionAccessDeniedProblemEmbedded(problem) ? problem : null;
    case "session_export_requires_spotify_connection":
      return isSessionExportRequiresSpotifyConnectionProblem(problem) ? problem : null;
    case "session_invalid":
      return isSessionInvalidProblem(problem) ? problem : null;
    case "session_not_found":
      return isSessionNotFoundProblem(problem) || isSessionNotFoundProblemEmbedded(problem) ? problem : null;
    case "session_playlist_empty":
      return isSessionPlaylistEmptyProblem(problem) || isSessionPlaylistEmptyProblemEmbedded(problem) ? problem : null;
    case "session_playlist_missing_spotify_tracks":
      return isSessionPlaylistMissingSpotifyTracksProblem(problem) ? problem : null;
    case "session_run_in_progress":
      return isSessionRunInProgressProblem(problem) ? problem : null;
    case "spotify_connection_not_found":
      return isSpotifyConnectionNotFoundProblem(problem) ? problem : null;
    case "spotify_token_revoked":
      return isSpotifyTokenRevokedProblem(problem) ? problem : null;
    case "spotify_track_not_found":
      return isSpotifyTrackNotFoundProblem(problem) ? problem : null;
    case "spotify_track_year_missing":
      return isSpotifyTrackYearMissingProblem(problem) ? problem : null;
    case "tool_call_already_resolved":
      return isToolCallAlreadyResolvedProblem(problem) ? problem : null;
    case "tool_call_not_found":
      return isToolCallNotFoundProblem(problem) ? problem : null;
    case "user_curation_event_already_consumed":
      return isUserCurationEventAlreadyConsumedProblem(problem) ? problem : null;
    case "user_curation_event_missing_track_year":
      return isUserCurationEventMissingTrackYearProblem(problem) ? problem : null;
    case "user_curation_event_not_found":
      return isUserCurationEventNotFoundProblem(problem) ? problem : null;
    case "validation_error":
      return isRequestValidationProblem(problem) ? problem : null;
  }
  return problem;
}

function isAuthenticationRequiredProblem(p: Problem): p is M.AuthenticationRequiredProblem {
  return p.code === "authentication_required" &&
    p.type === "https://api.prompster.dev/problems/authentication_required" &&
    p.status === 401;
}

function isInternalServerProblem(p: Problem): p is M.InternalServerProblem {
  return p.code === "internal_error" &&
    p.type === "https://api.prompster.dev/problems/internal_error" &&
    p.status === 500;
}

function isInvalidImageAttachmentProblem(p: Problem): p is M.InvalidImageAttachmentProblem {
  return p.code === "invalid_image_attachment" &&
    p.type === "https://api.prompster.dev/problems/invalid_image_attachment" &&
    p.status === 400;
}

function isInvalidImageAttachmentProblemEmbedded(p: Problem): p is M.InvalidImageAttachmentProblemEmbedded {
  return p.code === "invalid_image_attachment" &&
    p.type === "https://api.prompster.dev/problems/invalid_image_attachment" &&
    p.status === undefined;
}

function isInvalidSessionPhaseTransitionProblem(p: Problem): p is M.InvalidSessionPhaseTransitionProblem {
  return p.code === "invalid_session_phase_transition" &&
    p.type === "https://api.prompster.dev/problems/invalid_session_phase_transition" &&
    p.status === undefined;
}

function isInvalidSpotifyTrackUriProblem(p: Problem): p is M.InvalidSpotifyTrackUriProblem {
  return p.code === "invalid_spotify_track_uri" &&
    p.type === "https://api.prompster.dev/problems/invalid_spotify_track_uri" &&
    p.status === 400;
}

function isNoCurrentAssistantMessageProblem(p: Problem): p is M.NoCurrentAssistantMessageProblem {
  return p.code === "no_current_assistant_message" &&
    p.type === "https://api.prompster.dev/problems/no_current_assistant_message" &&
    p.status === undefined;
}

function isNoPendingToolCallSequenceProblem(p: Problem): p is M.NoPendingToolCallSequenceProblem {
  return p.code === "no_pending_tool_call_sequence" &&
    p.type === "https://api.prompster.dev/problems/no_pending_tool_call_sequence" &&
    p.status === undefined;
}

function isPendingToolCallsProblem(p: Problem): p is M.PendingToolCallsProblem {
  return p.code === "pending_tool_calls" &&
    p.type === "https://api.prompster.dev/problems/pending_tool_calls" &&
    p.status === undefined;
}

function isPlaylistTrackLimitExceededProblem(p: Problem): p is M.PlaylistTrackLimitExceededProblem {
  return p.code === "playlist_track_limit_exceeded" &&
    p.type === "https://api.prompster.dev/problems/playlist_track_limit_exceeded" &&
    p.status === 409;
}

function isPlaylistTrackLimitExceededProblemEmbedded(p: Problem): p is M.PlaylistTrackLimitExceededProblemEmbedded {
  return p.code === "playlist_track_limit_exceeded" &&
    p.type === "https://api.prompster.dev/problems/playlist_track_limit_exceeded" &&
    p.status === undefined;
}

function isPlaylistTrackNotFoundProblem(p: Problem): p is M.PlaylistTrackNotFoundProblem {
  return p.code === "playlist_track_not_found" &&
    p.type === "https://api.prompster.dev/problems/playlist_track_not_found" &&
    p.status === 404;
}

function isPlaylistTrackNotFoundProblemEmbedded(p: Problem): p is M.PlaylistTrackNotFoundProblemEmbedded {
  return p.code === "playlist_track_not_found" &&
    p.type === "https://api.prompster.dev/problems/playlist_track_not_found" &&
    p.status === undefined;
}

function isRequestValidationProblem(p: Problem): p is M.RequestValidationProblem {
  return p.code === "validation_error" &&
    p.type === "https://api.prompster.dev/problems/validation_error" &&
    Object.hasOwn(p, "issues") &&
    p.status === 422;
}

function isServiceNotReadyProblem(p: Problem): p is M.ServiceNotReadyProblem {
  return p.code === "service_not_ready" &&
    p.type === "https://api.prompster.dev/problems/service_not_ready" &&
    p.status === 503;
}

function isSessionAccessDeniedProblem(p: Problem): p is M.SessionAccessDeniedProblem {
  return p.code === "session_access_denied" &&
    p.type === "https://api.prompster.dev/problems/session_access_denied" &&
    p.status === 403;
}

function isSessionAccessDeniedProblemEmbedded(p: Problem): p is M.SessionAccessDeniedProblemEmbedded {
  return p.code === "session_access_denied" &&
    p.type === "https://api.prompster.dev/problems/session_access_denied" &&
    p.status === undefined;
}

function isSessionExportRequiresSpotifyConnectionProblem(p: Problem): p is M.SessionExportRequiresSpotifyConnectionProblem {
  return p.code === "session_export_requires_spotify_connection" &&
    p.type === "https://api.prompster.dev/problems/session_export_requires_spotify_connection" &&
    p.status === undefined;
}

function isSessionInvalidProblem(p: Problem): p is M.SessionInvalidProblem {
  return p.code === "session_invalid" &&
    p.type === "https://api.prompster.dev/problems/session_invalid" &&
    p.status === 401;
}

function isSessionNotFoundProblem(p: Problem): p is M.SessionNotFoundProblem {
  return p.code === "session_not_found" &&
    p.type === "https://api.prompster.dev/problems/session_not_found" &&
    p.status === 404;
}

function isSessionNotFoundProblemEmbedded(p: Problem): p is M.SessionNotFoundProblemEmbedded {
  return p.code === "session_not_found" &&
    p.type === "https://api.prompster.dev/problems/session_not_found" &&
    p.status === undefined;
}

function isSessionPlaylistEmptyProblem(p: Problem): p is M.SessionPlaylistEmptyProblem {
  return p.code === "session_playlist_empty" &&
    p.type === "https://api.prompster.dev/problems/session_playlist_empty" &&
    p.status === 400;
}

function isSessionPlaylistEmptyProblemEmbedded(p: Problem): p is M.SessionPlaylistEmptyProblemEmbedded {
  return p.code === "session_playlist_empty" &&
    p.type === "https://api.prompster.dev/problems/session_playlist_empty" &&
    p.status === undefined;
}

function isSessionPlaylistMissingSpotifyTracksProblem(p: Problem): p is M.SessionPlaylistMissingSpotifyTracksProblem {
  return p.code === "session_playlist_missing_spotify_tracks" &&
    p.type === "https://api.prompster.dev/problems/session_playlist_missing_spotify_tracks" &&
    p.status === undefined;
}

function isSessionRunInProgressProblem(p: Problem): p is M.SessionRunInProgressProblem {
  return p.code === "session_run_in_progress" &&
    p.type === "https://api.prompster.dev/problems/session_run_in_progress" &&
    p.status === undefined;
}

function isSpotifyConnectionNotFoundProblem(p: Problem): p is M.SpotifyConnectionNotFoundProblem {
  return p.code === "spotify_connection_not_found" &&
    p.type === "https://api.prompster.dev/problems/spotify_connection_not_found" &&
    p.status === 409;
}

function isSpotifyTokenRevokedProblem(p: Problem): p is M.SpotifyTokenRevokedProblem {
  return p.code === "spotify_token_revoked" &&
    p.type === "https://api.prompster.dev/problems/spotify_token_revoked" &&
    p.status === 410;
}

function isSpotifyTrackNotFoundProblem(p: Problem): p is M.SpotifyTrackNotFoundProblem {
  return p.code === "spotify_track_not_found" &&
    p.type === "https://api.prompster.dev/problems/spotify_track_not_found" &&
    p.status === 404;
}

function isSpotifyTrackYearMissingProblem(p: Problem): p is M.SpotifyTrackYearMissingProblem {
  return p.code === "spotify_track_year_missing" &&
    p.type === "https://api.prompster.dev/problems/spotify_track_year_missing" &&
    p.status === 409;
}

function isToolCallAlreadyResolvedProblem(p: Problem): p is M.ToolCallAlreadyResolvedProblem {
  return p.code === "tool_call_already_resolved" &&
    p.type === "https://api.prompster.dev/problems/tool_call_already_resolved" &&
    p.status === undefined;
}

function isToolCallNotFoundProblem(p: Problem): p is M.ToolCallNotFoundProblem {
  return p.code === "tool_call_not_found" &&
    p.type === "https://api.prompster.dev/problems/tool_call_not_found" &&
    p.status === undefined;
}

function isUserCurationEventAlreadyConsumedProblem(p: Problem): p is M.UserCurationEventAlreadyConsumedProblem {
  return p.code === "user_curation_event_already_consumed" &&
    p.type === "https://api.prompster.dev/problems/user_curation_event_already_consumed" &&
    p.status === 409;
}

function isUserCurationEventMissingTrackYearProblem(p: Problem): p is M.UserCurationEventMissingTrackYearProblem {
  return p.code === "user_curation_event_missing_track_year" &&
    p.type === "https://api.prompster.dev/problems/user_curation_event_missing_track_year" &&
    p.status === 409;
}

function isUserCurationEventNotFoundProblem(p: Problem): p is M.UserCurationEventNotFoundProblem {
  return p.code === "user_curation_event_not_found" &&
    p.type === "https://api.prompster.dev/problems/user_curation_event_not_found" &&
    p.status === 404;
}

function forOperation<P extends Problem>(
  ...matches: ((problem: Problem) => problem is P)[]
) {
  return (error: unknown): P | null => {
    if (!(error instanceof ProblemError)) return null;
    const problem = carriedProblem(error);
    if (!problem) return null;
    for (const match of matches) {
      if (match(problem)) return problem;
    }
    return null;
  };
}

export type AuthGoogleLoginProblem = never;
export type AuthLogoutProblem = never;
export type AuthRefreshProblem = M.AuthenticationRequiredProblem | M.SessionInvalidProblem;
export type AuthSpotifyLoginProblem = never;
export type ImageAttachmentsUploadProblem = M.AuthenticationRequiredProblem | M.InvalidImageAttachmentProblem;
export type LlmListOptionsProblem = never;
export type SessionAddSpotifyTrackProblem = M.AuthenticationRequiredProblem | M.InvalidSpotifyTrackUriProblem | M.PlaylistTrackLimitExceededProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem | M.SpotifyTrackNotFoundProblem | M.SpotifyTrackYearMissingProblem;
export type SessionAddTrackProblem = M.AuthenticationRequiredProblem | M.PlaylistTrackLimitExceededProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SessionCompleteOnboardingProblem = M.InvalidSessionPhaseTransitionProblem | M.NoCurrentAssistantMessageProblem | M.NoPendingToolCallSequenceProblem | M.PlaylistTrackLimitExceededProblemEmbedded | M.PlaylistTrackNotFoundProblemEmbedded | M.SessionAccessDeniedProblemEmbedded | M.SessionNotFoundProblemEmbedded | M.SessionRunInProgressProblem | M.ToolCallAlreadyResolvedProblem | M.ToolCallNotFoundProblem;
export type SessionCreateProblem = M.AuthenticationRequiredProblem;
export type SessionDeleteProblem = M.AuthenticationRequiredProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SessionExportPdfProblem = M.AuthenticationRequiredProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem | M.SessionPlaylistEmptyProblem;
export type SessionExportSpotifyProblem = M.SessionAccessDeniedProblemEmbedded | M.SessionExportRequiresSpotifyConnectionProblem | M.SessionNotFoundProblemEmbedded | M.SessionPlaylistEmptyProblemEmbedded | M.SessionPlaylistMissingSpotifyTracksProblem;
export type SessionGetProblem = M.AuthenticationRequiredProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SessionGetEntryKindSchemaProblem = M.AuthenticationRequiredProblem;
export type SessionListProblem = M.AuthenticationRequiredProblem;
export type SessionPauseRunProblem = M.SessionAccessDeniedProblemEmbedded | M.SessionNotFoundProblemEmbedded;
export type SessionRemoveTrackProblem = M.AuthenticationRequiredProblem | M.PlaylistTrackNotFoundProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SessionRestoreCurationEventProblem = M.AuthenticationRequiredProblem | M.PlaylistTrackLimitExceededProblem | M.PlaylistTrackNotFoundProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem | M.UserCurationEventAlreadyConsumedProblem | M.UserCurationEventMissingTrackYearProblem | M.UserCurationEventNotFoundProblem;
export type SessionResumeRunProblem = M.SessionAccessDeniedProblemEmbedded | M.SessionNotFoundProblemEmbedded;
export type SessionSendMessageProblem = M.InvalidImageAttachmentProblemEmbedded | M.NoCurrentAssistantMessageProblem | M.NoPendingToolCallSequenceProblem | M.PendingToolCallsProblem | M.PlaylistTrackLimitExceededProblemEmbedded | M.PlaylistTrackNotFoundProblemEmbedded | M.SessionAccessDeniedProblemEmbedded | M.SessionNotFoundProblemEmbedded | M.SessionRunInProgressProblem | M.ToolCallAlreadyResolvedProblem | M.ToolCallNotFoundProblem;
export type SessionStarProblem = M.AuthenticationRequiredProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SessionStopRunProblem = M.SessionAccessDeniedProblemEmbedded | M.SessionNotFoundProblemEmbedded;
export type SessionSubmitOnboardingAnswerProblem = M.AuthenticationRequiredProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SessionUnstarProblem = M.AuthenticationRequiredProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SessionUpdateProblem = M.AuthenticationRequiredProblem | M.SessionAccessDeniedProblem | M.SessionNotFoundProblem;
export type SpotifyConnectProblem = M.AuthenticationRequiredProblem;
export type SpotifyDisconnectProblem = M.AuthenticationRequiredProblem;
export type SpotifyGetAccessTokenProblem = M.AuthenticationRequiredProblem | M.SpotifyConnectionNotFoundProblem | M.SpotifyTokenRevokedProblem;
export type SpotifySearchProblem = M.AuthenticationRequiredProblem;
export type SystemHealthCheckProblem = never;
export type SystemReadinessCheckProblem = M.ServiceNotReadyProblem;
export type UsersDeleteMeProblem = M.AuthenticationRequiredProblem | M.SessionInvalidProblem;
export type UsersGetDeleteInformationProblem = M.AuthenticationRequiredProblem | M.SessionInvalidProblem;
export type UsersGetMeProblem = M.AuthenticationRequiredProblem | M.SessionInvalidProblem;

export const operations = {
  AuthGoogleLoginProblem: forOperation<AuthGoogleLoginProblem>(),
  AuthLogoutProblem: forOperation<AuthLogoutProblem>(),
  AuthRefreshProblem: forOperation<AuthRefreshProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem),
  AuthSpotifyLoginProblem: forOperation<AuthSpotifyLoginProblem>(),
  ImageAttachmentsUploadProblem: forOperation<ImageAttachmentsUploadProblem>(isAuthenticationRequiredProblem, isInvalidImageAttachmentProblem),
  LlmListOptionsProblem: forOperation<LlmListOptionsProblem>(),
  SessionAddSpotifyTrackProblem: forOperation<SessionAddSpotifyTrackProblem>(isAuthenticationRequiredProblem, isInvalidSpotifyTrackUriProblem, isPlaylistTrackLimitExceededProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem, isSpotifyTrackNotFoundProblem, isSpotifyTrackYearMissingProblem),
  SessionAddTrackProblem: forOperation<SessionAddTrackProblem>(isAuthenticationRequiredProblem, isPlaylistTrackLimitExceededProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SessionCompleteOnboardingProblem: forOperation<SessionCompleteOnboardingProblem>(isInvalidSessionPhaseTransitionProblem, isNoCurrentAssistantMessageProblem, isNoPendingToolCallSequenceProblem, isPlaylistTrackLimitExceededProblemEmbedded, isPlaylistTrackNotFoundProblemEmbedded, isSessionAccessDeniedProblemEmbedded, isSessionNotFoundProblemEmbedded, isSessionRunInProgressProblem, isToolCallAlreadyResolvedProblem, isToolCallNotFoundProblem),
  SessionCreateProblem: forOperation<SessionCreateProblem>(isAuthenticationRequiredProblem),
  SessionDeleteProblem: forOperation<SessionDeleteProblem>(isAuthenticationRequiredProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SessionExportPdfProblem: forOperation<SessionExportPdfProblem>(isAuthenticationRequiredProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem, isSessionPlaylistEmptyProblem),
  SessionExportSpotifyProblem: forOperation<SessionExportSpotifyProblem>(isSessionAccessDeniedProblemEmbedded, isSessionExportRequiresSpotifyConnectionProblem, isSessionNotFoundProblemEmbedded, isSessionPlaylistEmptyProblemEmbedded, isSessionPlaylistMissingSpotifyTracksProblem),
  SessionGetProblem: forOperation<SessionGetProblem>(isAuthenticationRequiredProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SessionGetEntryKindSchemaProblem: forOperation<SessionGetEntryKindSchemaProblem>(isAuthenticationRequiredProblem),
  SessionListProblem: forOperation<SessionListProblem>(isAuthenticationRequiredProblem),
  SessionPauseRunProblem: forOperation<SessionPauseRunProblem>(isSessionAccessDeniedProblemEmbedded, isSessionNotFoundProblemEmbedded),
  SessionRemoveTrackProblem: forOperation<SessionRemoveTrackProblem>(isAuthenticationRequiredProblem, isPlaylistTrackNotFoundProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SessionRestoreCurationEventProblem: forOperation<SessionRestoreCurationEventProblem>(isAuthenticationRequiredProblem, isPlaylistTrackLimitExceededProblem, isPlaylistTrackNotFoundProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem, isUserCurationEventAlreadyConsumedProblem, isUserCurationEventMissingTrackYearProblem, isUserCurationEventNotFoundProblem),
  SessionResumeRunProblem: forOperation<SessionResumeRunProblem>(isSessionAccessDeniedProblemEmbedded, isSessionNotFoundProblemEmbedded),
  SessionSendMessageProblem: forOperation<SessionSendMessageProblem>(isInvalidImageAttachmentProblemEmbedded, isNoCurrentAssistantMessageProblem, isNoPendingToolCallSequenceProblem, isPendingToolCallsProblem, isPlaylistTrackLimitExceededProblemEmbedded, isPlaylistTrackNotFoundProblemEmbedded, isSessionAccessDeniedProblemEmbedded, isSessionNotFoundProblemEmbedded, isSessionRunInProgressProblem, isToolCallAlreadyResolvedProblem, isToolCallNotFoundProblem),
  SessionStarProblem: forOperation<SessionStarProblem>(isAuthenticationRequiredProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SessionStopRunProblem: forOperation<SessionStopRunProblem>(isSessionAccessDeniedProblemEmbedded, isSessionNotFoundProblemEmbedded),
  SessionSubmitOnboardingAnswerProblem: forOperation<SessionSubmitOnboardingAnswerProblem>(isAuthenticationRequiredProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SessionUnstarProblem: forOperation<SessionUnstarProblem>(isAuthenticationRequiredProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SessionUpdateProblem: forOperation<SessionUpdateProblem>(isAuthenticationRequiredProblem, isSessionAccessDeniedProblem, isSessionNotFoundProblem),
  SpotifyConnectProblem: forOperation<SpotifyConnectProblem>(isAuthenticationRequiredProblem),
  SpotifyDisconnectProblem: forOperation<SpotifyDisconnectProblem>(isAuthenticationRequiredProblem),
  SpotifyGetAccessTokenProblem: forOperation<SpotifyGetAccessTokenProblem>(isAuthenticationRequiredProblem, isSpotifyConnectionNotFoundProblem, isSpotifyTokenRevokedProblem),
  SpotifySearchProblem: forOperation<SpotifySearchProblem>(isAuthenticationRequiredProblem),
  SystemHealthCheckProblem: forOperation<SystemHealthCheckProblem>(),
  SystemReadinessCheckProblem: forOperation<SystemReadinessCheckProblem>(isServiceNotReadyProblem),
  UsersDeleteMeProblem: forOperation<UsersDeleteMeProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem),
  UsersGetDeleteInformationProblem: forOperation<UsersGetDeleteInformationProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem),
  UsersGetMeProblem: forOperation<UsersGetMeProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem),
};
