import type {
  PlaylistTrackId,
  SessionId,
  UserCurationEventId,
} from "./models.ts";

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

export type ContextCompactedEvent = {
  tokensAfter: number;
  tokensBefore: number;
  type: "session.context_compacted";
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

export type OnboardingQuestionSelectionMode = "single_select" | "multi_select";

export type PlaylistPayload = {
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

export type RunStatus = "running" | "paused" | "compacting";

export type RunStatusChangedEvent = {
  status: RunStatus;
  type: "session.run_status_changed";
};

export type SessionMessageAttachmentKind = "spotify-playlist" | "spotify-artist";

export type SessionMessageAttachmentResponse = {
  externalId: string;
  imageUrl?: string | null;
  kind: SessionMessageAttachmentKind;
  spotifyId?: string | null;
  subtitle?: string | null;
  title: string;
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

export type ToolCallFailedEvent = {
  error: string;
  sequenceId: string;
  toolCallId: string;
  type: "tool_call.failed";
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

export type UserMessageEntryResponse = {
  attachments?: SessionMessageAttachmentResponse[];
  content: string;
  createdAt: string;
  id: string;
  imageAttachments?: string[];
  kind: "user_message";
  userCurationEvents?: UserCurationEventResponse[];
};
