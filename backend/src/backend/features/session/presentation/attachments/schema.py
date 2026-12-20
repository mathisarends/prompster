from enum import StrEnum
from uuid import UUID

from pydantic import Field

from backend.presentation import Schema


class SessionMessageAttachmentKind(StrEnum):
    SPOTIFY_PLAYLIST = "spotify-playlist"
    SPOTIFY_ARTIST = "spotify-artist"


class SessionMessageAttachmentRequest(Schema):
    kind: SessionMessageAttachmentKind
    external_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=300)
    subtitle: str | None = Field(default=None, max_length=300)
    image_url: str | None = Field(default=None, max_length=2048)
    spotify_id: str | None = Field(default=None, min_length=1, max_length=128)


class SessionMessageAttachmentResponse(Schema):
    kind: SessionMessageAttachmentKind
    external_id: str
    title: str
    subtitle: str | None = None
    image_url: str | None = None
    spotify_id: str | None = None


class ImageAttachmentResponse(Schema):
    id: UUID
    url: str | None = None
    content_type: str
    file_name: str
    size_bytes: int


class UploadedImageAttachmentResponse(ImageAttachmentResponse):
    storage_key: str


class ImageAttachmentReferenceRequest(Schema):
    id: UUID
    storage_key: str = Field(min_length=1, max_length=1024)
    content_type: str = Field(min_length=1, max_length=128)
    file_name: str = Field(min_length=1, max_length=300)
    size_bytes: int = Field(gt=0)
