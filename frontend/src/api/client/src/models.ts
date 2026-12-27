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
export type AssistantMessageCancelledEvent = {
  messageId: string;
  type: "message.assistant_cancelled";
};
export type AssistantMessageChunkEvent = {
  chunk: string;
  messageId: string;
  type: "message.assistant_chunk";
};
export type AssistantMessageCompletedEvent = {
  message: AssistantMessageEntryResponse;
  type: "message.assistant_completed";
};
export type AssistantMessageEntryResponse = {
  content: string;
  createdAt: string;
  id: string;
  kind: "assistant_message";
};
export type AssistantMessageStartedEvent = {
  createdAt: string;
  messageId: string;
  type: "message.assistant_started";
};
export type AuthenticationRequiredProblem = {
  code: "authentication_required";
  detail?: string;
  instance?: string;
  status: 401;
  title: string;
  type: "https://api.prompster.dev/problems/authentication_required";
  [key: string]: unknown;
};
export type CompleteOnboardingParams = {
  modelId?: string | null;
  sessionId: SessionId;
};
export type ContextCompactedEvent = {
  tokensAfter: number;
  tokensBefore: number;
  type: "session.context_compacted";
};
export type EntryKind = "user_message" | "assistant_message" | "tool_call_sequence";
export type EntryKindSchema = EntryKind;
export type ExportSpotifyParams = {
  sessionId: SessionId;
};
export type HealthResponse = {
  status?: "ok";
};
export type ImageAttachmentReferenceRequest = {
  contentType: string;
  fileName: string;
  id: string;
  sizeBytes: number;
  storageKey: string;
};
export type InternalServerProblem = {
  code: "internal_error";
  detail?: string;
  instance?: string;
  status: 500;
  title: string;
  type: "https://api.prompster.dev/problems/internal_error";
  [key: string]: unknown;
};
export type InvalidImageAttachmentProblem = {
  code: "invalid_image_attachment";
  detail?: string;
  instance?: string;
  status: 400;
  title: string;
  type: "https://api.prompster.dev/problems/invalid_image_attachment";
  [key: string]: unknown;
};
export type InvalidImageAttachmentProblemEmbedded = globalThis.Pick<InvalidImageAttachmentProblem, "code" | "detail" | "instance" | "title" | "type"> & {status?: never; [key: string]: unknown};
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
export type LlmCapabilitiesResponse = {
  reasoningEffort: ReasoningEffort[];
  temperature: boolean;
};
export type LlmDefaultsResponse = {
  reasoningEffort: ReasoningEffort | null;
};
export type LlmOptionResponse = {
  capabilities: LlmCapabilitiesResponse;
  defaults: LlmDefaultsResponse;
  id: string;
  isDefault: boolean;
  label: string;
  profile: string;
  provider: LlmProvider;
};
export type LlmOptionsResponse = {
  items: LlmOptionResponse[];
};
export type LlmProvider = "openai" | "codex";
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
export type OnboardingQuestionAskedEvent = {
  hint?: string | null;
  isLastQuestion?: boolean;
  options?: string[];
  question: string;
  questionId?: string | null;
  recommendedOption?: string | null;
  selectionMode?: OnboardingQuestionSelectionMode;
  type: "session.onboarding_question_asked";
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
export type OnboardingQuestionSelectionMode = "single_select" | "multi_select";
export type PendingToolCallsProblem = {
  code: "pending_tool_calls";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/pending_tool_calls";
  [key: string]: unknown;
};
export type Phase = "onboarding" | "build";
export type PlaylistPayload = {
  id: string;
  name?: string | null;
  tracks: PlaylistTrackResponse[];
};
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
export type PlaylistSetEvent = {
  playlist: PlaylistPayload;
  type: "playlist.set";
};
export type PlaylistTrackAddedEvent = {
  playlistId: string;
  track: PlaylistTrackResponse;
  type: "playlist.track_added";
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
export type PlaylistTrackRemovedEvent = {
  playlistId: string;
  trackId: PlaylistTrackId;
  type: "playlist.track_removed";
};
export type PlaylistTrackReplacedEvent = {
  playlistId: string;
  track: PlaylistTrackResponse;
  trackId: PlaylistTrackId;
  type: "playlist.track_replaced";
};
export type PlaylistTrackResponse = {
  artist: string;
  coverUrl?: string | null;
  id: PlaylistTrackId;
  spotifyUri?: string | null;
  title: string;
  year: number;
};
export type ReadinessResponse = {
  status?: "ready";
};
export type ReasoningEffort = "low" | "medium" | "high" | "xhigh";
export type RequestValidationProblem = {
  code: "validation_error";
  detail?: string;
  instance?: string;
  issues: ({
    code: string;
    message: string;
    path: (string | number)[];
  })[];
  status: 422;
  title: string;
  type: "https://api.prompster.dev/problems/validation_error";
  [key: string]: unknown;
};
export type RunStatus = "running" | "paused" | "compacting";
export type RunStatusChangedEvent = {
  status: RunStatus;
  type: "session.run_status_changed";
};
export type SendMessageParams = {
  attachments?: SessionMessageAttachmentRequest[];
  content: string;
  imageAttachments?: ImageAttachmentReferenceRequest[];
  modelId?: string | null;
  sessionId: SessionId;
};
export type ServiceNotReadyProblem = {
  code: "service_not_ready";
  detail?: string;
  instance?: string;
  status: 503;
  title: string;
  type: "https://api.prompster.dev/problems/service_not_ready";
  [key: string]: unknown;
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
export type SessionInvalidProblem = {
  code: "session_invalid";
  detail?: string;
  instance?: string;
  status: 401;
  title: string;
  type: "https://api.prompster.dev/problems/session_invalid";
  [key: string]: unknown;
};
export type SessionMessageAttachmentKind = "spotify-playlist" | "spotify-artist";
export type SessionMessageAttachmentRequest = {
  externalId: string;
  imageUrl?: string | null;
  kind: SessionMessageAttachmentKind;
  spotifyId?: string | null;
  subtitle?: string | null;
  title: string;
};
export type SessionMessageAttachmentResponse = {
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
export type SessionRunInProgressProblem = {
  code: "session_run_in_progress";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/session_run_in_progress";
  [key: string]: unknown;
};
export type SessionRunParams = {
  sessionId: SessionId;
};
export type SessionSnapshotEvent = {
  session: SessionSnapshotPayload;
  type: "session.snapshot";
};
export type SessionSnapshotPayload = {
  createdAt: string;
  entries: (UserMessageEntryResponse | AssistantMessageEntryResponse | ToolCallSequenceEntryResponse)[];
  id: SessionId;
  playlist?: PlaylistPayload | null;
  title: string;
};
export type SessionStreamEvent = SessionSnapshotEvent | TitleGeneratedEvent | AssistantMessageStartedEvent | AssistantMessageChunkEvent | AssistantMessageCompletedEvent | AssistantMessageCancelledEvent | ToolCallSequenceAddedEvent | ToolCallResolvedEvent | ToolCallFailedEvent | ToolCallRetryEvent | ToolCallSequenceCompletedEvent | ContextCompactedEvent | RunStatusChangedEvent | PlaylistSetEvent | PlaylistTrackAddedEvent | PlaylistTrackRemovedEvent | PlaylistTrackReplacedEvent | OnboardingQuestionAskedEvent | SuspendedForInputEvent;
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
export type SpotifyAccessTokenResponse = {
  accessToken: string;
  expiresIn: number;
  scope: string;
};
export type SpotifyArtistResponse = {
  followers?: number | null;
  genres: string[];
  id: string;
  imageUrl?: string | null;
  name: string;
  popularity?: number | null;
};
export type SpotifyConnectionNotFoundProblem = {
  code: "spotify_connection_not_found";
  detail?: string;
  instance?: string;
  status: 409;
  title: string;
  type: "https://api.prompster.dev/problems/spotify_connection_not_found";
  [key: string]: unknown;
};
export type SpotifyExportCompletedEvent = {
  playlist: SpotifyPlaylistExportResponse;
  type: "spotify_export.completed";
};
export type SpotifyExportEvent = SpotifyExportRetryEvent | SpotifyExportCompletedEvent;
export type SpotifyExportRetryEvent = {
  attempt: number;
  maxAttempts: number;
  retryInSeconds?: number | null;
  type: "spotify_export.retry";
};
export type SpotifyPlaylistExportResponse = {
  description: string;
  id: string;
  name: string;
  trackCount: number;
  url: string;
};
export type SpotifyPlaylistResponse = {
  coverUrl?: string | null;
  id: string;
  name: string;
  owner?: string | null;
  totalTracks?: number | null;
};
export type SpotifySearchType = "track" | "playlist" | "artist";
export type SpotifyTokenRevokedProblem = {
  code: "spotify_token_revoked";
  detail?: string;
  instance?: string;
  status: 410;
  title: string;
  type: "https://api.prompster.dev/problems/spotify_token_revoked";
  [key: string]: unknown;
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
export type SpotifyTrackResponse = {
  album?: string | null;
  artist: string;
  coverUrl?: string | null;
  id: string;
  title: string;
  url?: string | null;
  year: number;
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
export type SpotifyUnifiedSearchResponse = {
  artists: SpotifyArtistResponse[];
  playlists: SpotifyPlaylistResponse[];
  tracks: SpotifyTrackResponse[];
};
export type SubmitOnboardingAnswerRequest = {
  answer?: string | null;
  answers?: string[];
  questionId: string;
};
export type SuspendedForInputEvent = {
  hint?: string | null;
  isLastQuestion?: boolean;
  kind: string;
  options?: string[];
  question?: string | null;
  questionId?: string | null;
  recommendedOption?: string | null;
  selectionMode?: OnboardingQuestionSelectionMode;
  type: "session.suspended_for_input";
};
export type TitleGeneratedEvent = {
  title: string;
  type: "session.title_generated";
};
export type ToolCallAlreadyResolvedProblem = {
  code: "tool_call_already_resolved";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/tool_call_already_resolved";
  [key: string]: unknown;
};
export type ToolCallFailedEvent = {
  error: string;
  sequenceId: string;
  toolCallId: string;
  type: "tool_call.failed";
};
export type ToolCallNotFoundProblem = {
  code: "tool_call_not_found";
  detail?: string;
  instance?: string;
  title: string;
  type: "https://api.prompster.dev/problems/tool_call_not_found";
  [key: string]: unknown;
};
export type ToolCallResolvedEvent = {
  result: string;
  resultItems?: ToolCallResultItemResponse[];
  sequenceId: string;
  toolCallId: string;
  type: "tool_call.resolved";
};
export type ToolCallResponse = {
  error?: string | null;
  function: ToolFunctionResponse;
  id: string;
  result?: string | null;
  resultItems?: ToolCallResultItemResponse[];
  state: ToolCallState;
};
export type ToolCallResultItemResponse = {
  artist?: string | null;
  coverUrl?: string | null;
  title: string;
  trackUri?: string | null;
};
export type ToolCallRetryEvent = {
  attempt: number;
  maxAttempts: number;
  name: string;
  retryInSeconds?: number | null;
  sequenceId?: string | null;
  toolCallId: string;
  type: "tool_call.retry";
};
export type ToolCallSequenceAddedEvent = {
  sequence: ToolCallSequenceEntryResponse;
  type: "tool_call.sequence_added";
};
export type ToolCallSequenceCompletedEvent = {
  sequenceId: string;
  type: "tool_call.sequence_completed";
};
export type ToolCallSequenceEntryResponse = {
  calls: ToolCallResponse[];
  createdAt: string;
  id: string;
  kind: "tool_call_sequence";
  label?: string | null;
};
export type ToolCallState = "pending" | "completed" | "failed";
export type ToolFunctionResponse = {
  actionType?: string | null;
  arguments: Record<string, unknown>;
  name: string;
  statusLabel?: string | null;
};
export type UploadedImageAttachmentResponse = {
  contentType: string;
  fileName: string;
  id: string;
  sizeBytes: number;
  storageKey: string;
  url?: string | null;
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
export type UserCurationEventResponse = {
  eventType: UserCurationEventTypeResponse;
  id: UserCurationEventId;
  occurredAt: string;
  trackArtist: string;
  trackCoverUrl?: string | null;
  trackId: PlaylistTrackId;
  trackSpotifyUri?: string | null;
  trackTitle: string;
  trackYear?: number | null;
};
export type UserCurationEventTypeResponse = "track_added" | "track_removed";
export type UserDeleteInformationResponse = {
  sessionCount: number;
};
export type UserMeResponse = {
  createdAt: string;
  id: string;
  name: string;
  spotifyConnected: boolean;
  spotifyPremium: boolean;
};
export type UserMessageEntryResponse = {
  attachments?: SessionMessageAttachmentResponse[];
  content: string;
  createdAt: string;
  id: string;
  imageAttachments?: string[];
  kind: "user_message";
  userCurationEvents?: UserCurationEventResponse[];
};
export type Upload = {
  file: string;
};
export type UploadForm = {
  file: globalThis.Blob;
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
