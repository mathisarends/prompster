from typing import NamedTuple, Self
from uuid import UUID

from pydantic import Field, model_validator

from backend.features.session.presentation.identifiers import SessionId
from backend.features.session.presentation.schemas.attachments import (
    ImageAttachmentReferenceRequest,
    SessionMessageAttachmentRequest,
)
from backend.presentation import Schema


class _AttachmentKey(NamedTuple):
    kind: str
    external_id: str


class CompleteOnboardingParams(Schema):
    session_id: SessionId
    model_id: str | None = None


class ExportSpotifyParams(Schema):
    session_id: SessionId


class SessionRunParams(Schema):
    session_id: SessionId


class WatchRunParams(Schema):
    session_id: SessionId
    run_id: UUID


class SendMessageParams(Schema):
    session_id: SessionId
    content: str = Field(min_length=1, max_length=4000)
    model_id: str | None = None
    attachments: list[SessionMessageAttachmentRequest] = Field(
        default_factory=list,
        max_length=25,
    )
    image_attachments: list[ImageAttachmentReferenceRequest] = Field(
        default_factory=list,
        max_length=5,
    )

    @model_validator(mode="after")
    def validate_unique_attachments(self) -> Self:
        seen: set[_AttachmentKey] = set()
        for attachment in self.attachments:
            key = _AttachmentKey(attachment.kind.value, attachment.external_id)
            if key in seen:
                raise ValueError("Duplicate attachments are not allowed.")
            seen.add(key)
        image_ids: set[UUID] = set()
        image_storage_keys: set[str] = set()
        for attachment in self.image_attachments:
            if (
                attachment.id in image_ids
                or attachment.storage_key in image_storage_keys
            ):
                raise ValueError("Duplicate image attachments are not allowed.")
            image_ids.add(attachment.id)
            image_storage_keys.add(attachment.storage_key)
        return self
