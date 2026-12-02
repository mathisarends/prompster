import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import chain
from uuid import UUID, uuid4

from backend.features.session.application.ports import MessageAttachmentStore
from backend.features.session.domain import Session, UserMessage

ALLOWED_IMAGE_CONTENT_TYPES = frozenset({"image/png", "image/jpeg", "image/webp"})
MAX_IMAGE_ATTACHMENT_SIZE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_ATTACHMENTS_PER_MESSAGE = 5


class InvalidImageAttachmentError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class SessionImageAttachmentUpload:
    file_name: str
    content_type: str
    content: bytes


@dataclass(frozen=True, slots=True)
class SessionImageAttachmentReference:
    id: UUID
    storage_key: str
    content_type: str
    file_name: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class StashedImageAttachment:
    id: UUID
    storage_key: str
    content_type: str
    file_name: str
    size_bytes: int


def normalize_content_type(content_type: str) -> str:
    return content_type.split(";", 1)[0].strip().lower()


class StashImage:
    """Handles loose image uploads that are not yet tied to a session.

    Uploads are stored in a per-user stash so screenshots can be attached even
    before a session exists. They are only moved into a session's chat folder
    when a message references them (see Conversation).
    """

    def __init__(self, message_attachment_store: MessageAttachmentStore) -> None:
        self._message_attachment_store = message_attachment_store

    async def __call__(
        self,
        *,
        user_id: UUID,
        image: SessionImageAttachmentUpload,
    ) -> StashedImageAttachment:
        content_type = normalize_content_type(image.content_type)
        self._validate_upload(content_type=content_type, image=image)
        attachment_id = uuid4()
        stored = await self._message_attachment_store.save_stashed_image_attachment(
            user_id=user_id,
            attachment_id=attachment_id,
            file_name=image.file_name,
            content_type=content_type,
            content=image.content,
        )
        return StashedImageAttachment(
            id=attachment_id,
            storage_key=stored.storage_key,
            content_type=stored.content_type,
            file_name=stored.file_name,
            size_bytes=stored.size_bytes,
        )

    def _validate_upload(
        self,
        *,
        content_type: str,
        image: SessionImageAttachmentUpload,
    ) -> None:
        if content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
            raise InvalidImageAttachmentError
        if len(image.content) == 0:
            raise InvalidImageAttachmentError
        if len(image.content) > MAX_IMAGE_ATTACHMENT_SIZE_BYTES:
            raise InvalidImageAttachmentError


_SIGNED_URL_TTL_SECONDS = 60 * 60 * 24


class ResolveImageUrls:
    """Resolves the private image references in a session for API delivery."""

    def __init__(self, message_attachment_store: MessageAttachmentStore) -> None:
        self._message_attachment_store = message_attachment_store

    async def __call__(self, *, session: Session) -> Mapping[str, str]:
        attachments = chain.from_iterable(
            entry.image_attachments
            for entry in session.entries
            if isinstance(entry, UserMessage)
        )
        storage_keys = tuple(
            dict.fromkeys(attachment.storage_key for attachment in attachments)
        )
        urls = await asyncio.gather(
            *(
                self._message_attachment_store.create_signed_url(
                    storage_key=storage_key,
                    expires_in_seconds=_SIGNED_URL_TTL_SECONDS,
                )
                for storage_key in storage_keys
            )
        )
        return dict(zip(storage_keys, urls, strict=True))
