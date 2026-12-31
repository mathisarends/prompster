from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import ConfigDict, Field, JsonValue, RootModel, WithJsonSchema

from backend.features.session.domain import OnboardingQuestionSelectionMode, Phase
from backend.features.session.presentation.identifiers import SessionId
from backend.features.session.presentation.schemas.attachments import (
    SessionMessageAttachmentResponse,
)
from backend.features.session.presentation.schemas.playlist import (
    PlaylistResponse,
    UserCurationEventResponse,
)
from backend.presentation import Schema


class EntryKind(StrEnum):
    USER_MESSAGE = "user_message"
    ASSISTANT_MESSAGE = "assistant_message"
    TOOL_CALL_SEQUENCE = "tool_call_sequence"


class EntryKindSchema(RootModel[EntryKind]):
    model_config = ConfigDict(
        json_schema_extra={
            "description": "Schema-only model to expose EntryKind in OpenAPI."
        }
    )


class UserMessageEntryResponse(Schema):
    kind: Literal[EntryKind.USER_MESSAGE] = EntryKind.USER_MESSAGE
    id: UUID
    content: str
    attachments: list[SessionMessageAttachmentResponse] = Field(default_factory=list)
    image_attachments: list[str] = Field(default_factory=list)
    user_curation_events: list[UserCurationEventResponse] = Field(default_factory=list)
    created_at: datetime


class AssistantMessageEntryResponse(Schema):
    kind: Literal[EntryKind.ASSISTANT_MESSAGE] = EntryKind.ASSISTANT_MESSAGE
    id: UUID
    content: str
    created_at: datetime


class ToolCallState(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class ToolFunctionResponse(Schema):
    name: str
    arguments: Annotated[
        dict[str, JsonValue],
        WithJsonSchema({"type": "object", "additionalProperties": True}),
    ]
    status_label: str | None = None
    action_type: str | None = None


class ToolCallResultItemResponse(Schema):
    title: str
    cover_url: str | None = None
    artist: str | None = None
    track_uri: str | None = None


class ToolCallResponse(Schema):
    id: str
    function: ToolFunctionResponse
    state: ToolCallState
    result: str | None = None
    error: str | None = None
    result_items: list[ToolCallResultItemResponse] = Field(default_factory=list)


class ToolCallSequenceEntryResponse(Schema):
    kind: Literal[EntryKind.TOOL_CALL_SEQUENCE] = EntryKind.TOOL_CALL_SEQUENCE
    id: UUID
    created_at: datetime
    label: str | None = None
    calls: list[ToolCallResponse]


class PlaylistReferenceResponse(Schema):
    id: UUID
    spotify_playlist_id: str
    name: str
    owner: str | None = None
    cover_url: str | None = None
    total_tracks: int | None = None


class ArtistReferenceResponse(Schema):
    id: UUID
    spotify_artist_id: str
    name: str
    image_url: str | None = None
    genres: list[str] = Field(default_factory=list)
    followers: int | None = None
    popularity: int | None = None


class OnboardingQuestionResponse(Schema):
    id: UUID
    sequence_number: int
    question_text: str
    hint: str | None = None
    options: list[str] = Field(default_factory=list)
    recommended_option: str | None = None
    selection_mode: OnboardingQuestionSelectionMode = (
        OnboardingQuestionSelectionMode.SINGLE_SELECT
    )
    is_last_question: bool
    answers: list[str] = Field(default_factory=list)
    is_answered: bool = False


SessionEntryResponse = Annotated[
    UserMessageEntryResponse
    | AssistantMessageEntryResponse
    | ToolCallSequenceEntryResponse,
    Field(discriminator="kind"),
]


class SessionResponse(Schema):
    id: SessionId
    title: str
    is_starred: bool
    phase: Phase
    created_at: datetime
    entries: list[SessionEntryResponse]
    playlist: PlaylistResponse | None = None
    playlist_references: list[PlaylistReferenceResponse] = Field(default_factory=list)
    artist_references: list[ArtistReferenceResponse] = Field(default_factory=list)
    unconsumed_user_curation_events: list[UserCurationEventResponse] = Field(
        default_factory=list
    )
    onboarding_questions: list[OnboardingQuestionResponse] = Field(default_factory=list)
