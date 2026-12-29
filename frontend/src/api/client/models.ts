export interface ActiveRunResponse {
  runId: string | null;
}

export interface AddPlaylistTrackRequest {
  title: string;
  artist: string;
  year: number;
  spotifyUri?: string | null | undefined;
  coverUrl?: string | null | undefined;
}

export interface AddSpotifyPlaylistTrackRequest {
  spotifyUri: string;
}

export interface ArtistReferenceResponse {
  id: string;
  spotifyArtistId: string;
  name: string;
  imageUrl: string | null;
  genres: Array<string>;
  followers: number | null;
  popularity: number | null;
}

export interface AssistantMessageCancelledEvent {
  type: "message.assistant_cancelled";
  messageId: string;
}

export interface AssistantMessageChunkEvent {
  type: "message.assistant_chunk";
  messageId: string;
  chunk: string;
}

export interface AssistantMessageCompletedEvent {
  type: "message.assistant_completed";
  message: AssistantMessageEntryResponse;
}

export interface AssistantMessageEntryResponse {
  kind: "assistant_message";
  id: string;
  content: string;
  createdAt: string;
}

export interface AssistantMessageStartedEvent {
  type: "message.assistant_started";
  messageId: string;
  createdAt: string;
}

export interface ContextCompactedEvent {
  type: "session.context_compacted";
  tokensBefore: number;
  tokensAfter: number;
}

export type EntryKind = "user_message" | "assistant_message" | "tool_call_sequence";

export type EntryKindSchema = EntryKind;

export interface HealthResponse {
  status: "ok";
}

export interface ImageAttachmentReferenceRequest {
  id: string;
  storageKey: string;
  contentType: string;
  fileName: string;
  sizeBytes: number;
}

export type JsonValue = unknown;

export interface LLMCapabilitiesResponse {
  temperature: boolean;
  reasoningEffort: Array<ReasoningEffort>;
}

export interface LLMDefaultsResponse {
  reasoningEffort: ReasoningEffort | null;
}

export interface LLMOptionResponse {
  id: string;
  provider: LLMProvider;
  label: string;
  profile: string;
  capabilities: LLMCapabilitiesResponse;
  defaults: LLMDefaultsResponse;
  isDefault: boolean;
}

export interface LLMOptionsResponse {
  items: Array<LLMOptionResponse>;
}

export type LLMProvider = "openai" | "codex";

export interface OnboardingQuestionAskedEvent {
  type: "session.onboarding_question_asked";
  question: string;
  hint: string | null;
  options: Array<string>;
  recommendedOption: string | null;
  selectionMode: OnboardingQuestionSelectionMode;
  questionId: string | null;
  isLastQuestion: boolean;
}

export interface OnboardingQuestionResponse {
  id: string;
  sequenceNumber: number;
  questionText: string;
  hint: string | null;
  options: Array<string>;
  recommendedOption: string | null;
  selectionMode: OnboardingQuestionSelectionMode;
  isLastQuestion: boolean;
  answers: Array<string>;
  isAnswered: boolean;
}

export type OnboardingQuestionSelectionMode = "single_select" | "multi_select";

export type Phase = "onboarding" | "build";

export interface PlaylistPayload {
  id: string;
  name: string | null;
  tracks: Array<PlaylistTrackResponse>;
}

export interface PlaylistReferenceResponse {
  id: string;
  spotifyPlaylistId: string;
  name: string;
  owner: string | null;
  coverUrl: string | null;
  totalTracks: number | null;
}

export interface PlaylistResponse {
  id: string;
  name: string | null;
  tracks: Array<PlaylistTrackResponse>;
}

export interface PlaylistSetEvent {
  type: "playlist.set";
  playlist: PlaylistPayload;
}

export interface PlaylistTrackAddedEvent {
  type: "playlist.track_added";
  playlistId: string;
  track: PlaylistTrackResponse;
}

export interface PlaylistTrackRemovedEvent {
  type: "playlist.track_removed";
  playlistId: string;
  trackId: string;
}

export interface PlaylistTrackReplacedEvent {
  type: "playlist.track_replaced";
  playlistId: string;
  trackId: string;
  track: PlaylistTrackResponse;
}

export interface PlaylistTrackResponse {
  id: string;
  title: string;
  artist: string;
  year: number;
  spotifyUri: string | null;
  coverUrl: string | null;
}

export interface ReadinessResponse {
  status: "ready";
}

export type ReasoningEffort = "low" | "medium" | "high" | "xhigh";

export type RunStatus = "running" | "paused" | "compacting";

export interface RunStatusChangedEvent {
  type: "session.run_status_changed";
  status: RunStatus;
}

export interface SendMessageParams {
  sessionId: string;
  content: string;
  modelId?: string | null | undefined;
  attachments?: Array<SessionMessageAttachmentRequest> | undefined;
  imageAttachments?: Array<ImageAttachmentReferenceRequest> | undefined;
}

export type SessionMessageAttachmentKind = "spotify-playlist" | "spotify-artist";

export interface SessionMessageAttachmentRequest {
  kind: SessionMessageAttachmentKind;
  externalId: string;
  title: string;
  subtitle?: string | null | undefined;
  imageUrl?: string | null | undefined;
  spotifyId?: string | null | undefined;
}

export interface SessionMessageAttachmentResponse {
  kind: SessionMessageAttachmentKind;
  externalId: string;
  title: string;
  subtitle: string | null;
  imageUrl: string | null;
  spotifyId: string | null;
}

export interface SessionResponse {
  id: string;
  title: string;
  isStarred: boolean;
  phase: Phase;
  createdAt: string;
  entries: Array<UserMessageEntryResponse | AssistantMessageEntryResponse | ToolCallSequenceEntryResponse>;
  playlist: PlaylistResponse | null;
  playlistReferences: Array<PlaylistReferenceResponse>;
  artistReferences: Array<ArtistReferenceResponse>;
  unconsumedUserCurationEvents: Array<UserCurationEventResponse>;
  onboardingQuestions: Array<OnboardingQuestionResponse>;
}

export interface SessionSnapshotEvent {
  type: "session.snapshot";
  session: SessionSnapshotPayload;
}

export interface SessionSnapshotPayload {
  id: string;
  title: string;
  createdAt: string;
  entries: Array<UserMessageEntryResponse | AssistantMessageEntryResponse | ToolCallSequenceEntryResponse>;
  playlist: PlaylistPayload | null;
}

export type SessionStreamEvent = SessionSnapshotEvent | TitleGeneratedEvent | AssistantMessageStartedEvent | AssistantMessageChunkEvent | AssistantMessageCompletedEvent | AssistantMessageCancelledEvent | ToolCallSequenceAddedEvent | ToolCallResolvedEvent | ToolCallFailedEvent | ToolCallRetryEvent | ToolCallSequenceCompletedEvent | ContextCompactedEvent | RunStatusChangedEvent | PlaylistSetEvent | PlaylistTrackAddedEvent | PlaylistTrackRemovedEvent | PlaylistTrackReplacedEvent | OnboardingQuestionAskedEvent | SuspendedForInputEvent;

export interface SessionSummaryListResponse {
  items: Array<SessionSummaryResponse>;
}

export interface SessionSummaryResponse {
  id: string;
  title: string;
  isStarred: boolean;
  createdAt: string;
  lastActivityAt: string;
  coverUrls: Array<string>;
}

export interface SessionUpdateRequest {
  title: string;
}

export interface SpotifyAccessTokenResponse {
  accessToken: string;
  expiresIn: number;
  scope: string;
}

export interface SpotifyArtistResponse {
  id: string;
  name: string;
  genres: Array<string>;
  followers: number | null;
  popularity: number | null;
  imageUrl: string | null;
}

export interface SpotifyExportCompletedEvent {
  type: "spotify_export.completed";
  playlist: SpotifyPlaylistExportResponse;
}

export type SpotifyExportEvent = SpotifyExportRetryEvent | SpotifyExportCompletedEvent;

export interface SpotifyExportRetryEvent {
  type: "spotify_export.retry";
  attempt: number;
  maxAttempts: number;
  retryInSeconds: number | null;
}

export interface SpotifyPlaylistExportResponse {
  id: string;
  name: string;
  description: string;
  url: string;
  trackCount: number;
}

export interface SpotifyPlaylistResponse {
  id: string;
  name: string;
  owner: string | null;
  coverUrl: string | null;
  totalTracks: number | null;
}

export type SpotifySearchType = "track" | "playlist" | "artist";

export interface SpotifyTrackResponse {
  id: string;
  title: string;
  artist: string;
  album: string | null;
  year: number;
  coverUrl: string | null;
  url: string | null;
}

export interface SpotifyUnifiedSearchResponse {
  tracks: Array<SpotifyTrackResponse>;
  playlists: Array<SpotifyPlaylistResponse>;
  artists: Array<SpotifyArtistResponse>;
}

export interface SubmitOnboardingAnswerRequest {
  questionId: string;
  answer?: string | null | undefined;
  answers?: Array<string> | undefined;
}

export interface SuspendedForInputEvent {
  type: "session.suspended_for_input";
  kind: string;
  question: string | null;
  hint: string | null;
  options: Array<string>;
  recommendedOption: string | null;
  selectionMode: OnboardingQuestionSelectionMode;
  questionId: string | null;
  isLastQuestion: boolean;
}

export interface TitleGeneratedEvent {
  type: "session.title_generated";
  title: string;
}

export interface ToolCallFailedEvent {
  type: "tool_call.failed";
  sequenceId: string;
  toolCallId: string;
  error: string;
}

export interface ToolCallResolvedEvent {
  type: "tool_call.resolved";
  sequenceId: string;
  toolCallId: string;
  result: string;
  resultItems: Array<ToolCallResultItemResponse>;
}

export interface ToolCallResponse {
  id: string;
  function: ToolFunctionResponse;
  state: ToolCallState;
  result: string | null;
  error: string | null;
  resultItems: Array<ToolCallResultItemResponse>;
}

export interface ToolCallResultItemResponse {
  title: string;
  coverUrl: string | null;
  artist: string | null;
  trackUri: string | null;
}

export interface ToolCallRetryEvent {
  type: "tool_call.retry";
  toolCallId: string;
  name: string;
  attempt: number;
  maxAttempts: number;
  retryInSeconds: number | null;
  sequenceId: string | null;
}

export interface ToolCallSequenceAddedEvent {
  type: "tool_call.sequence_added";
  sequence: ToolCallSequenceEntryResponse;
}

export interface ToolCallSequenceCompletedEvent {
  type: "tool_call.sequence_completed";
  sequenceId: string;
}

export interface ToolCallSequenceEntryResponse {
  kind: "tool_call_sequence";
  id: string;
  createdAt: string;
  label: string | null;
  calls: Array<ToolCallResponse>;
}

export type ToolCallState = "pending" | "completed" | "failed";

export interface ToolFunctionResponse {
  name: string;
  arguments: Record<string, unknown>;
  statusLabel: string | null;
  actionType: string | null;
}

export interface UploadedImageAttachmentResponse {
  id: string;
  url: string | null;
  contentType: string;
  fileName: string;
  sizeBytes: number;
  storageKey: string;
}

export interface UserCurationEventResponse {
  id: string;
  eventType: UserCurationEventTypeResponse;
  trackId: string;
  trackTitle: string;
  trackArtist: string;
  trackYear: number | null;
  trackSpotifyUri: string | null;
  trackCoverUrl: string | null;
  occurredAt: string;
}

export type UserCurationEventTypeResponse = "track_added" | "track_removed";

export interface UserDeleteInformationResponse {
  sessionCount: number;
}

export interface UserMeResponse {
  id: string;
  name: string;
  createdAt: string;
  spotifyConnected: boolean;
  spotifyPremium: boolean;
}

export interface UserMessageEntryResponse {
  kind: "user_message";
  id: string;
  content: string;
  attachments: Array<SessionMessageAttachmentResponse>;
  imageAttachments: Array<string>;
  userCurationEvents: Array<UserCurationEventResponse>;
  createdAt: string;
}
