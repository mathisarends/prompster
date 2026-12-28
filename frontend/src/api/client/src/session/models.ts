import type {
  AssistantMessageEntryResponse,
  OnboardingQuestionSelectionMode,
  PlaylistTrackResponse,
  SessionMessageAttachmentKind,
  ToolCallSequenceEntryResponse,
  UserCurationEventResponse,
  UserMessageEntryResponse,
} from "./events.ts";

export type ActiveRunResponse = {
  runId?: string | null;
};

export type AddPlaylistTrackRequest = {
  artist: string;
  coverUrl?: string | null;
  spotifyUri?: string | null;
  title: string;
  year: number;
};

export type AddSpotifyPlaylistTrackRequest = {
  spotifyUri: string;
};

export type ArtistReferenceResponse = {
  followers?: number | null;
  genres?: string[];
  id: string;
  imageUrl?: string | null;
  name: string;
  popularity?: number | null;
  spotifyArtistId: string;
};

export type CompleteOnboardingParams = {
  modelId?: string | null;
  sessionId: SessionId;
};

export type EntryKind = "user_message" | "assistant_message" | "tool_call_sequence";

export type EntryKindSchema = EntryKind;

export type ExportSpotifyParams = {
  sessionId: SessionId;
};

export type ImageAttachmentReferenceRequest = {
  contentType: string;
  fileName: string;
  id: string;
  sizeBytes: number;
  storageKey: string;
};

export type InvalidSessionPhaseTransitionProblem = {
  code: "invalid_session_phase_transition";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/invalid_session_phase_transition";
  [key: string]: unknown;
};

export type InvalidSpotifyTrackUriProblem = {
  code: "invalid_spotify_track_uri";
  detail?: string;
  instance?: string;
  status: 400;
  title: string;
  type: "https://api.prompster.dev/problems/invalid_spotify_track_uri";
  [key: string]: unknown;
};

export type NoCurrentAssistantMessageProblem = {
  code: "no_current_assistant_message";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/no_current_assistant_message";
  [key: string]: unknown;
};

export type NoPendingToolCallSequenceProblem = {
  code: "no_pending_tool_call_sequence";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/no_pending_tool_call_sequence";
  [key: string]: unknown;
};

export type OnboardingQuestionResponse = {
  answers?: string[];
  hint?: string | null;
  id: string;
  isAnswered?: boolean;
  isLastQuestion: boolean;
  options?: string[];
  questionText: string;
  recommendedOption?: string | null;
  selectionMode?: OnboardingQuestionSelectionMode;
  sequenceNumber: number;
};

export type PendingToolCallsProblem = {
  code: "pending_tool_calls";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/pending_tool_calls";
  [key: string]: unknown;
};

export type Phase = "onboarding" | "build";

export type PlaylistReferenceResponse = {
  coverUrl?: string | null;
  id: string;
  name: string;
  owner?: string | null;
  spotifyPlaylistId: string;
  totalTracks?: number | null;
};

export type PlaylistResponse = {
  id: string;
  name?: string | null;
  tracks: PlaylistTrackResponse[];
};

export type PlaylistTrackLimitExceededProblem = {
  code: "playlist_track_limit_exceeded";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "https://api.prompster.dev/problems/playlist_track_limit_exceeded";
  [key: string]: unknown;
};

export type PlaylistTrackLimitExceededProblemEmbedded = globalThis.Pick<PlaylistTrackLimitExceededProblem, "code" | "detail" | "instance" | "title" | "type"> & {status?: never; [key: string]: unknown};

export type PlaylistTrackNotFoundProblem = {
  code: "playlist_track_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "https://api.prompster.dev/problems/playlist_track_not_found";
  [key: string]: unknown;
};

export type PlaylistTrackNotFoundProblemEmbedded = globalThis.Pick<PlaylistTrackNotFoundProblem, "code" | "detail" | "instance" | "title" | "type"> & {status?: never; [key: string]: unknown};

export type SendMessageParams = {
  attachments?: SessionMessageAttachmentRequest[];
  content: string;
  imageAttachments?: ImageAttachmentReferenceRequest[];
  modelId?: string | null;
  sessionId: SessionId;
};

export type SessionAccessDeniedProblem = {
  code: "session_access_denied";
  detail?: string;
  instance?: string;
  status: 403;
  title: string;
  type: "https://api.prompster.dev/problems/session_access_denied";
  [key: string]: unknown;
};

export type SessionAccessDeniedProblemEmbedded = globalThis.Pick<SessionAccessDeniedProblem, "code" | "detail" | "instance" | "title" | "type"> & {status?: never; [key: string]: unknown};

export type SessionExportRequiresSpotifyConnectionProblem = {
  code: "session_export_requires_spotify_connection";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/session_export_requires_spotify_connection";
  [key: string]: unknown;
};

export type SessionMessageAttachmentRequest = {
  externalId: string;
  imageUrl?: string | null;
  kind: SessionMessageAttachmentKind;
  spotifyId?: string | null;
  subtitle?: string | null;
  title: string;
};

export type SessionNotFoundProblem = {
  code: "session_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "https://api.prompster.dev/problems/session_not_found";
  [key: string]: unknown;
};

export type SessionNotFoundProblemEmbedded = globalThis.Pick<SessionNotFoundProblem, "code" | "detail" | "instance" | "title" | "type"> & {status?: never; [key: string]: unknown};

export type SessionPlaylistEmptyProblem = {
  code: "session_playlist_empty";
  detail?: string;
  instance?: string;
  status: 400;
  title: string;
  type: "https://api.prompster.dev/problems/session_playlist_empty";
  [key: string]: unknown;
};

export type SessionPlaylistEmptyProblemEmbedded = globalThis.Pick<SessionPlaylistEmptyProblem, "code" | "detail" | "instance" | "title" | "type"> & {status?: never; [key: string]: unknown};

export type SessionPlaylistMissingSpotifyTracksProblem = {
  code: "session_playlist_missing_spotify_tracks";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/session_playlist_missing_spotify_tracks";
  [key: string]: unknown;
};

export type SessionResponse = {
  artistReferences?: ArtistReferenceResponse[];
  createdAt: string;
  entries: (UserMessageEntryResponse | AssistantMessageEntryResponse | ToolCallSequenceEntryResponse)[];
  id: SessionId;
  isStarred: boolean;
  onboardingQuestions?: OnboardingQuestionResponse[];
  phase: Phase;
  playlist?: PlaylistResponse | null;
  playlistReferences?: PlaylistReferenceResponse[];
  title: string;
  unconsumedUserCurationEvents?: UserCurationEventResponse[];
};

export type SessionRunFailedProblem = {
  code: "session_run_failed";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/session_run_failed";
  [key: string]: unknown;
};

export type SessionRunInProgressProblem = {
  code: "session_run_in_progress";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/session_run_in_progress";
  [key: string]: unknown;
};

export type SessionRunInterruptedProblem = {
  code: "session_run_interrupted";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/session_run_interrupted";
  [key: string]: unknown;
};

export type SessionRunParams = {
  sessionId: SessionId;
};

export type SessionSummaryListResponse = {
  items: SessionSummaryResponse[];
};

export type SessionSummaryResponse = {
  coverUrls?: string[];
  createdAt: string;
  id: SessionId;
  isStarred: boolean;
  lastActivityAt: string;
  title: string;
};

export type SessionUpdateRequest = {
  title: string;
};

export type SpotifyTrackNotFoundProblem = {
  code: "spotify_track_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "https://api.prompster.dev/problems/spotify_track_not_found";
  [key: string]: unknown;
};

export type SpotifyTrackYearMissingProblem = {
  code: "spotify_track_year_missing";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "https://api.prompster.dev/problems/spotify_track_year_missing";
  [key: string]: unknown;
};

export type SubmitOnboardingAnswerRequest = {
  answer?: string | null;
  answers?: string[];
  questionId: string;
};

export type ToolCallAlreadyResolvedProblem = {
  code: "tool_call_already_resolved";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/tool_call_already_resolved";
  [key: string]: unknown;
};

export type ToolCallNotFoundProblem = {
  code: "tool_call_not_found";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/tool_call_not_found";
  [key: string]: unknown;
};

export type UserCurationEventAlreadyConsumedProblem = {
  code: "user_curation_event_already_consumed";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "https://api.prompster.dev/problems/user_curation_event_already_consumed";
  [key: string]: unknown;
};

export type UserCurationEventMissingTrackYearProblem = {
  code: "user_curation_event_missing_track_year";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "https://api.prompster.dev/problems/user_curation_event_missing_track_year";
  [key: string]: unknown;
};

export type UserCurationEventNotFoundProblem = {
  code: "user_curation_event_not_found";
  detail?: string;
  instance?: string;
  status: 404;
  title: string;
  type: "https://api.prompster.dev/problems/user_curation_event_not_found";
  [key: string]: unknown;
};

export type WatchRunParams = {
  runId: string;
  sessionId: SessionId;
};

function parseUuid(value: unknown, name: string): string {
  const pattern = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
  if (typeof value !== "string" || !pattern.test(value)) {
    throw new globalThis.TypeError(`Invalid ${name}`);
  }
  return value;
}

declare const brand: unique symbol;

export type PlaylistTrackId = string & {
  readonly [brand]: "PlaylistTrackId";
};
export const PlaylistTrackId = {
  parse(value: unknown): PlaylistTrackId {
    return parseUuid(value, "PlaylistTrackId") as PlaylistTrackId;
  },
};

export type SessionId = string & {
  readonly [brand]: "SessionId";
};
export const SessionId = {
  parse(value: unknown): SessionId {
    return parseUuid(value, "SessionId") as SessionId;
  },
};

export type UserCurationEventId = string & {
  readonly [brand]: "UserCurationEventId";
};
export const UserCurationEventId = {
  parse(value: unknown): UserCurationEventId {
    return parseUuid(value, "UserCurationEventId") as UserCurationEventId;
  },
};
