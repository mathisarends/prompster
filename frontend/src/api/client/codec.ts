import { Codec } from "./transport/values.js";

export const codec = new Codec({
  "ActiveRunResponse": {
    "fields": [
      [
        "runId",
        "runId",
        null
      ]
    ]
  },
  "AddPlaylistTrackRequest": {
    "fields": [
      [
        "title",
        "title",
        null
      ],
      [
        "artist",
        "artist",
        null
      ],
      [
        "year",
        "year",
        null
      ],
      [
        "spotifyUri",
        "spotifyUri",
        null
      ],
      [
        "coverUrl",
        "coverUrl",
        null
      ]
    ]
  },
  "AddSpotifyPlaylistTrackRequest": {
    "fields": [
      [
        "spotifyUri",
        "spotifyUri",
        null
      ]
    ]
  },
  "ArtistReferenceResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "spotifyArtistId",
        "spotifyArtistId",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "imageUrl",
        "imageUrl",
        null
      ],
      [
        "genres",
        "genres",
        {
          "items": null
        }
      ],
      [
        "followers",
        "followers",
        null
      ],
      [
        "popularity",
        "popularity",
        null
      ]
    ]
  },
  "AssistantMessageCancelledEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "message.assistant_cancelled"
      ],
      [
        "messageId",
        "messageId",
        null
      ]
    ]
  },
  "AssistantMessageChunkEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "message.assistant_chunk"
      ],
      [
        "messageId",
        "messageId",
        null
      ],
      [
        "chunk",
        "chunk",
        null
      ]
    ]
  },
  "AssistantMessageCompletedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "message.assistant_completed"
      ],
      [
        "message",
        "message",
        "AssistantMessageEntryResponse"
      ]
    ]
  },
  "AssistantMessageEntryResponse": {
    "fields": [
      [
        "kind",
        "kind",
        null,
        "assistant_message"
      ],
      [
        "id",
        "id",
        null
      ],
      [
        "content",
        "content",
        null
      ],
      [
        "createdAt",
        "createdAt",
        null
      ]
    ]
  },
  "AssistantMessageStartedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "message.assistant_started"
      ],
      [
        "messageId",
        "messageId",
        null
      ],
      [
        "createdAt",
        "createdAt",
        null
      ]
    ]
  },
  "ContextCompactedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "session.context_compacted"
      ],
      [
        "tokensBefore",
        "tokensBefore",
        null
      ],
      [
        "tokensAfter",
        "tokensAfter",
        null
      ]
    ]
  },
  "EntryKind": null,
  "EntryKindSchema": "EntryKind",
  "HealthResponse": {
    "fields": [
      [
        "status",
        "status",
        null,
        "ok"
      ]
    ]
  },
  "ImageAttachmentReferenceRequest": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "storageKey",
        "storageKey",
        null
      ],
      [
        "contentType",
        "contentType",
        null
      ],
      [
        "fileName",
        "fileName",
        null
      ],
      [
        "sizeBytes",
        "sizeBytes",
        null
      ]
    ]
  },
  "JsonValue": null,
  "LLMCapabilitiesResponse": {
    "fields": [
      [
        "temperature",
        "temperature",
        null
      ],
      [
        "reasoningEffort",
        "reasoningEffort",
        {
          "items": "ReasoningEffort"
        }
      ]
    ]
  },
  "LLMDefaultsResponse": {
    "fields": [
      [
        "reasoningEffort",
        "reasoningEffort",
        "ReasoningEffort"
      ]
    ]
  },
  "LLMOptionResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "provider",
        "provider",
        "LLMProvider"
      ],
      [
        "label",
        "label",
        null
      ],
      [
        "profile",
        "profile",
        null
      ],
      [
        "capabilities",
        "capabilities",
        "LLMCapabilitiesResponse"
      ],
      [
        "defaults",
        "defaults",
        "LLMDefaultsResponse"
      ],
      [
        "isDefault",
        "isDefault",
        null
      ]
    ]
  },
  "LLMOptionsResponse": {
    "fields": [
      [
        "items",
        "items",
        {
          "items": "LLMOptionResponse"
        }
      ]
    ]
  },
  "LLMProvider": null,
  "OnboardingQuestionAskedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "session.onboarding_question_asked"
      ],
      [
        "question",
        "question",
        null
      ],
      [
        "hint",
        "hint",
        null
      ],
      [
        "options",
        "options",
        {
          "items": null
        }
      ],
      [
        "recommendedOption",
        "recommendedOption",
        null
      ],
      [
        "selectionMode",
        "selectionMode",
        "OnboardingQuestionSelectionMode"
      ],
      [
        "questionId",
        "questionId",
        null
      ],
      [
        "isLastQuestion",
        "isLastQuestion",
        null
      ]
    ]
  },
  "OnboardingQuestionResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "sequenceNumber",
        "sequenceNumber",
        null
      ],
      [
        "questionText",
        "questionText",
        null
      ],
      [
        "hint",
        "hint",
        null
      ],
      [
        "options",
        "options",
        {
          "items": null
        }
      ],
      [
        "recommendedOption",
        "recommendedOption",
        null
      ],
      [
        "selectionMode",
        "selectionMode",
        "OnboardingQuestionSelectionMode"
      ],
      [
        "isLastQuestion",
        "isLastQuestion",
        null
      ],
      [
        "answers",
        "answers",
        {
          "items": null
        }
      ],
      [
        "isAnswered",
        "isAnswered",
        null
      ]
    ]
  },
  "OnboardingQuestionSelectionMode": null,
  "Phase": null,
  "PlaylistPayload": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "tracks",
        "tracks",
        {
          "items": "PlaylistTrackResponse"
        }
      ]
    ]
  },
  "PlaylistReferenceResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "spotifyPlaylistId",
        "spotifyPlaylistId",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "owner",
        "owner",
        null
      ],
      [
        "coverUrl",
        "coverUrl",
        null
      ],
      [
        "totalTracks",
        "totalTracks",
        null
      ]
    ]
  },
  "PlaylistResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "tracks",
        "tracks",
        {
          "items": "PlaylistTrackResponse"
        }
      ]
    ]
  },
  "PlaylistSetEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "playlist.set"
      ],
      [
        "playlist",
        "playlist",
        "PlaylistPayload"
      ]
    ]
  },
  "PlaylistTrackAddedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "playlist.track_added"
      ],
      [
        "playlistId",
        "playlistId",
        null
      ],
      [
        "track",
        "track",
        "PlaylistTrackResponse"
      ]
    ]
  },
  "PlaylistTrackRemovedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "playlist.track_removed"
      ],
      [
        "playlistId",
        "playlistId",
        null
      ],
      [
        "trackId",
        "trackId",
        null
      ]
    ]
  },
  "PlaylistTrackReplacedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "playlist.track_replaced"
      ],
      [
        "playlistId",
        "playlistId",
        null
      ],
      [
        "trackId",
        "trackId",
        null
      ],
      [
        "track",
        "track",
        "PlaylistTrackResponse"
      ]
    ]
  },
  "PlaylistTrackResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "title",
        "title",
        null
      ],
      [
        "artist",
        "artist",
        null
      ],
      [
        "year",
        "year",
        null
      ],
      [
        "spotifyUri",
        "spotifyUri",
        null
      ],
      [
        "coverUrl",
        "coverUrl",
        null
      ]
    ]
  },
  "ReadinessResponse": {
    "fields": [
      [
        "status",
        "status",
        null,
        "ready"
      ]
    ]
  },
  "ReasoningEffort": null,
  "RunStatus": null,
  "RunStatusChangedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "session.run_status_changed"
      ],
      [
        "status",
        "status",
        "RunStatus"
      ]
    ]
  },
  "SendMessageParams": {
    "fields": [
      [
        "sessionId",
        "sessionId",
        null
      ],
      [
        "content",
        "content",
        null
      ],
      [
        "modelId",
        "modelId",
        null
      ],
      [
        "attachments",
        "attachments",
        {
          "items": "SessionMessageAttachmentRequest"
        }
      ],
      [
        "imageAttachments",
        "imageAttachments",
        {
          "items": "ImageAttachmentReferenceRequest"
        }
      ]
    ]
  },
  "SessionMessageAttachmentKind": null,
  "SessionMessageAttachmentRequest": {
    "fields": [
      [
        "kind",
        "kind",
        "SessionMessageAttachmentKind"
      ],
      [
        "externalId",
        "externalId",
        null
      ],
      [
        "title",
        "title",
        null
      ],
      [
        "subtitle",
        "subtitle",
        null
      ],
      [
        "imageUrl",
        "imageUrl",
        null
      ],
      [
        "spotifyId",
        "spotifyId",
        null
      ]
    ]
  },
  "SessionMessageAttachmentResponse": {
    "fields": [
      [
        "kind",
        "kind",
        "SessionMessageAttachmentKind"
      ],
      [
        "externalId",
        "externalId",
        null
      ],
      [
        "title",
        "title",
        null
      ],
      [
        "subtitle",
        "subtitle",
        null
      ],
      [
        "imageUrl",
        "imageUrl",
        null
      ],
      [
        "spotifyId",
        "spotifyId",
        null
      ]
    ]
  },
  "SessionResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "title",
        "title",
        null
      ],
      [
        "isStarred",
        "isStarred",
        null
      ],
      [
        "phase",
        "phase",
        "Phase"
      ],
      [
        "createdAt",
        "createdAt",
        null
      ],
      [
        "entries",
        "entries",
        {
          "items": {
            "variants": [
              "UserMessageEntryResponse",
              "AssistantMessageEntryResponse",
              "ToolCallSequenceEntryResponse"
            ]
          }
        }
      ],
      [
        "playlist",
        "playlist",
        "PlaylistResponse"
      ],
      [
        "playlistReferences",
        "playlistReferences",
        {
          "items": "PlaylistReferenceResponse"
        }
      ],
      [
        "artistReferences",
        "artistReferences",
        {
          "items": "ArtistReferenceResponse"
        }
      ],
      [
        "unconsumedUserCurationEvents",
        "unconsumedUserCurationEvents",
        {
          "items": "UserCurationEventResponse"
        }
      ],
      [
        "onboardingQuestions",
        "onboardingQuestions",
        {
          "items": "OnboardingQuestionResponse"
        }
      ]
    ]
  },
  "SessionSnapshotEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "session.snapshot"
      ],
      [
        "session",
        "session",
        "SessionSnapshotPayload"
      ]
    ]
  },
  "SessionSnapshotPayload": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "title",
        "title",
        null
      ],
      [
        "createdAt",
        "createdAt",
        null
      ],
      [
        "entries",
        "entries",
        {
          "items": {
            "variants": [
              "UserMessageEntryResponse",
              "AssistantMessageEntryResponse",
              "ToolCallSequenceEntryResponse"
            ]
          }
        }
      ],
      [
        "playlist",
        "playlist",
        "PlaylistPayload"
      ]
    ]
  },
  "SessionStreamEvent": {
    "variants": [
      "SessionSnapshotEvent",
      "TitleGeneratedEvent",
      "AssistantMessageStartedEvent",
      "AssistantMessageChunkEvent",
      "AssistantMessageCompletedEvent",
      "AssistantMessageCancelledEvent",
      "ToolCallSequenceAddedEvent",
      "ToolCallResolvedEvent",
      "ToolCallFailedEvent",
      "ToolCallRetryEvent",
      "ToolCallSequenceCompletedEvent",
      "ContextCompactedEvent",
      "RunStatusChangedEvent",
      "PlaylistSetEvent",
      "PlaylistTrackAddedEvent",
      "PlaylistTrackRemovedEvent",
      "PlaylistTrackReplacedEvent",
      "OnboardingQuestionAskedEvent",
      "SuspendedForInputEvent"
    ]
  },
  "SessionSummaryListResponse": {
    "fields": [
      [
        "items",
        "items",
        {
          "items": "SessionSummaryResponse"
        }
      ]
    ]
  },
  "SessionSummaryResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "title",
        "title",
        null
      ],
      [
        "isStarred",
        "isStarred",
        null
      ],
      [
        "createdAt",
        "createdAt",
        null
      ],
      [
        "lastActivityAt",
        "lastActivityAt",
        null
      ],
      [
        "coverUrls",
        "coverUrls",
        {
          "items": null
        }
      ]
    ]
  },
  "SessionUpdateRequest": {
    "fields": [
      [
        "title",
        "title",
        null
      ]
    ]
  },
  "SpotifyAccessTokenResponse": {
    "fields": [
      [
        "accessToken",
        "accessToken",
        null
      ],
      [
        "expiresIn",
        "expiresIn",
        null
      ],
      [
        "scope",
        "scope",
        null
      ]
    ]
  },
  "SpotifyArtistResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "genres",
        "genres",
        {
          "items": null
        }
      ],
      [
        "followers",
        "followers",
        null
      ],
      [
        "popularity",
        "popularity",
        null
      ],
      [
        "imageUrl",
        "imageUrl",
        null
      ]
    ]
  },
  "SpotifyExportCompletedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "spotify_export.completed"
      ],
      [
        "playlist",
        "playlist",
        "SpotifyPlaylistExportResponse"
      ]
    ]
  },
  "SpotifyExportEvent": {
    "variants": [
      "SpotifyExportRetryEvent",
      "SpotifyExportCompletedEvent"
    ]
  },
  "SpotifyExportRetryEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "spotify_export.retry"
      ],
      [
        "attempt",
        "attempt",
        null
      ],
      [
        "maxAttempts",
        "maxAttempts",
        null
      ],
      [
        "retryInSeconds",
        "retryInSeconds",
        null
      ]
    ]
  },
  "SpotifyPlaylistExportResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "description",
        "description",
        null
      ],
      [
        "url",
        "url",
        null
      ],
      [
        "trackCount",
        "trackCount",
        null
      ]
    ]
  },
  "SpotifyPlaylistResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "owner",
        "owner",
        null
      ],
      [
        "coverUrl",
        "coverUrl",
        null
      ],
      [
        "totalTracks",
        "totalTracks",
        null
      ]
    ]
  },
  "SpotifySearchType": null,
  "SpotifyTrackResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "title",
        "title",
        null
      ],
      [
        "artist",
        "artist",
        null
      ],
      [
        "album",
        "album",
        null
      ],
      [
        "year",
        "year",
        null
      ],
      [
        "coverUrl",
        "coverUrl",
        null
      ],
      [
        "url",
        "url",
        null
      ]
    ]
  },
  "SpotifyUnifiedSearchResponse": {
    "fields": [
      [
        "tracks",
        "tracks",
        {
          "items": "SpotifyTrackResponse"
        }
      ],
      [
        "playlists",
        "playlists",
        {
          "items": "SpotifyPlaylistResponse"
        }
      ],
      [
        "artists",
        "artists",
        {
          "items": "SpotifyArtistResponse"
        }
      ]
    ]
  },
  "SubmitOnboardingAnswerRequest": {
    "fields": [
      [
        "questionId",
        "questionId",
        null
      ],
      [
        "answer",
        "answer",
        null
      ],
      [
        "answers",
        "answers",
        {
          "items": null
        }
      ]
    ]
  },
  "SuspendedForInputEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "session.suspended_for_input"
      ],
      [
        "kind",
        "kind",
        null
      ],
      [
        "question",
        "question",
        null
      ],
      [
        "hint",
        "hint",
        null
      ],
      [
        "options",
        "options",
        {
          "items": null
        }
      ],
      [
        "recommendedOption",
        "recommendedOption",
        null
      ],
      [
        "selectionMode",
        "selectionMode",
        "OnboardingQuestionSelectionMode"
      ],
      [
        "questionId",
        "questionId",
        null
      ],
      [
        "isLastQuestion",
        "isLastQuestion",
        null
      ]
    ]
  },
  "TitleGeneratedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "session.title_generated"
      ],
      [
        "title",
        "title",
        null
      ]
    ]
  },
  "ToolCallFailedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "tool_call.failed"
      ],
      [
        "sequenceId",
        "sequenceId",
        null
      ],
      [
        "toolCallId",
        "toolCallId",
        null
      ],
      [
        "error",
        "error",
        null
      ]
    ]
  },
  "ToolCallResolvedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "tool_call.resolved"
      ],
      [
        "sequenceId",
        "sequenceId",
        null
      ],
      [
        "toolCallId",
        "toolCallId",
        null
      ],
      [
        "result",
        "result",
        null
      ],
      [
        "resultItems",
        "resultItems",
        {
          "items": "ToolCallResultItemResponse"
        }
      ]
    ]
  },
  "ToolCallResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "function",
        "function",
        "ToolFunctionResponse"
      ],
      [
        "state",
        "state",
        "ToolCallState"
      ],
      [
        "result",
        "result",
        null
      ],
      [
        "error",
        "error",
        null
      ],
      [
        "resultItems",
        "resultItems",
        {
          "items": "ToolCallResultItemResponse"
        }
      ]
    ]
  },
  "ToolCallResultItemResponse": {
    "fields": [
      [
        "title",
        "title",
        null
      ],
      [
        "coverUrl",
        "coverUrl",
        null
      ],
      [
        "artist",
        "artist",
        null
      ],
      [
        "trackUri",
        "trackUri",
        null
      ]
    ]
  },
  "ToolCallRetryEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "tool_call.retry"
      ],
      [
        "toolCallId",
        "toolCallId",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "attempt",
        "attempt",
        null
      ],
      [
        "maxAttempts",
        "maxAttempts",
        null
      ],
      [
        "retryInSeconds",
        "retryInSeconds",
        null
      ],
      [
        "sequenceId",
        "sequenceId",
        null
      ]
    ]
  },
  "ToolCallSequenceAddedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "tool_call.sequence_added"
      ],
      [
        "sequence",
        "sequence",
        "ToolCallSequenceEntryResponse"
      ]
    ]
  },
  "ToolCallSequenceCompletedEvent": {
    "fields": [
      [
        "type",
        "type",
        null,
        "tool_call.sequence_completed"
      ],
      [
        "sequenceId",
        "sequenceId",
        null
      ]
    ]
  },
  "ToolCallSequenceEntryResponse": {
    "fields": [
      [
        "kind",
        "kind",
        null,
        "tool_call_sequence"
      ],
      [
        "id",
        "id",
        null
      ],
      [
        "createdAt",
        "createdAt",
        null
      ],
      [
        "label",
        "label",
        null
      ],
      [
        "calls",
        "calls",
        {
          "items": "ToolCallResponse"
        }
      ]
    ]
  },
  "ToolCallState": null,
  "ToolFunctionResponse": {
    "fields": [
      [
        "name",
        "name",
        null
      ],
      [
        "arguments",
        "arguments",
        null
      ],
      [
        "statusLabel",
        "statusLabel",
        null
      ],
      [
        "actionType",
        "actionType",
        null
      ]
    ]
  },
  "UploadedImageAttachmentResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "url",
        "url",
        null
      ],
      [
        "contentType",
        "contentType",
        null
      ],
      [
        "fileName",
        "fileName",
        null
      ],
      [
        "sizeBytes",
        "sizeBytes",
        null
      ],
      [
        "storageKey",
        "storageKey",
        null
      ]
    ]
  },
  "UserCurationEventResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "eventType",
        "eventType",
        "UserCurationEventTypeResponse"
      ],
      [
        "trackId",
        "trackId",
        null
      ],
      [
        "trackTitle",
        "trackTitle",
        null
      ],
      [
        "trackArtist",
        "trackArtist",
        null
      ],
      [
        "trackYear",
        "trackYear",
        null
      ],
      [
        "trackSpotifyUri",
        "trackSpotifyUri",
        null
      ],
      [
        "trackCoverUrl",
        "trackCoverUrl",
        null
      ],
      [
        "occurredAt",
        "occurredAt",
        null
      ]
    ]
  },
  "UserCurationEventTypeResponse": null,
  "UserDeleteInformationResponse": {
    "fields": [
      [
        "sessionCount",
        "sessionCount",
        null
      ]
    ]
  },
  "UserMeResponse": {
    "fields": [
      [
        "id",
        "id",
        null
      ],
      [
        "name",
        "name",
        null
      ],
      [
        "createdAt",
        "createdAt",
        null
      ],
      [
        "spotifyConnected",
        "spotifyConnected",
        null
      ],
      [
        "spotifyPremium",
        "spotifyPremium",
        null
      ]
    ]
  },
  "UserMessageEntryResponse": {
    "fields": [
      [
        "kind",
        "kind",
        null,
        "user_message"
      ],
      [
        "id",
        "id",
        null
      ],
      [
        "content",
        "content",
        null
      ],
      [
        "attachments",
        "attachments",
        {
          "items": "SessionMessageAttachmentResponse"
        }
      ],
      [
        "imageAttachments",
        "imageAttachments",
        {
          "items": null
        }
      ],
      [
        "userCurationEvents",
        "userCurationEvents",
        {
          "items": "UserCurationEventResponse"
        }
      ],
      [
        "createdAt",
        "createdAt",
        null
      ]
    ]
  }
});
