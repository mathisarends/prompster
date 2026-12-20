from collections.abc import Mapping

from backend.features.session.application import (
    ImageReference,
    MessageAttachment,
    StashedImage,
)
from backend.features.session.domain import (
    ImageAttachment,
    UserMessageAttachment,
)
from backend.features.session.presentation.attachments.schema import (
    ImageAttachmentReferenceRequest,
    SessionMessageAttachmentRequest,
    SessionMessageAttachmentResponse,
    UploadedImageAttachmentResponse,
)


def to_session_message_attachments(
    attachments: list[SessionMessageAttachmentRequest],
) -> list[MessageAttachment]:
    return [
        MessageAttachment(
            kind=attachment.kind,
            external_id=attachment.external_id,
            title=attachment.title,
            subtitle=attachment.subtitle,
            image_url=attachment.image_url,
            spotify_id=attachment.spotify_id,
        )
        for attachment in attachments
    ]


def to_session_image_attachment_references(
    attachments: list[ImageAttachmentReferenceRequest],
) -> list[ImageReference]:
    return [
        ImageReference(
            id=attachment.id,
            storage_key=attachment.storage_key,
            content_type=attachment.content_type,
            file_name=attachment.file_name,
            size_bytes=attachment.size_bytes,
        )
        for attachment in attachments
    ]


def to_user_message_attachment_response(
    attachment: UserMessageAttachment,
) -> SessionMessageAttachmentResponse:
    return SessionMessageAttachmentResponse(
        kind=attachment.kind.value,
        external_id=attachment.external_id,
        title=attachment.title,
        subtitle=attachment.subtitle,
        image_url=attachment.image_url,
        spotify_id=attachment.spotify_id,
    )


def to_image_attachment_urls(
    attachments: tuple[ImageAttachment, ...],
    *,
    image_urls_by_storage_key: Mapping[str, str] | None = None,
) -> list[str]:
    urls_by_storage_key = (
        image_urls_by_storage_key if image_urls_by_storage_key is not None else {}
    )
    return [
        url
        for attachment in attachments
        if (url := urls_by_storage_key.get(attachment.storage_key)) is not None
    ]


def to_uploaded_image_response(image: StashedImage) -> UploadedImageAttachmentResponse:
    return UploadedImageAttachmentResponse(
        id=image.id,
        storage_key=image.storage_key,
        url=image.url,
        content_type=image.content_type,
        file_name=image.file_name,
        size_bytes=image.size_bytes,
    )
