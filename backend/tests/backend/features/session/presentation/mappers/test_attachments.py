from uuid import UUID

from backend.features.session.presentation.mappers.attachments import (
    to_session_image_attachment_references,
    to_session_message_attachments,
)
from backend.features.session.presentation.schemas.attachments import (
    ImageAttachmentReferenceRequest,
    SessionMessageAttachmentKind,
    SessionMessageAttachmentRequest,
)


def test_to_session_message_attachments_maps_request_models() -> None:
    attachments = to_session_message_attachments(
        [
            SessionMessageAttachmentRequest(
                kind=SessionMessageAttachmentKind.SPOTIFY_ARTIST,
                external_id="artist-1",
                title="Artist 1",
                subtitle="Pop",
                image_url="https://example.com/artist.png",
                spotify_id="spotify-artist-1",
            )
        ]
    )

    assert attachments[0].external_id == "artist-1"
    assert attachments[0].spotify_id == "spotify-artist-1"


def test_to_session_image_attachment_references_maps_request_models() -> None:
    attachment_id = UUID(int=4)

    attachments = to_session_image_attachment_references(
        [
            ImageAttachmentReferenceRequest(
                id=attachment_id,
                storage_key="users/a/stash/image.png",
                content_type="image/png",
                file_name="image.png",
                size_bytes=123,
            )
        ]
    )

    assert attachments[0].id == attachment_id
    assert attachments[0].storage_key == "users/a/stash/image.png"
