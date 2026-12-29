import asyncio
from datetime import UTC, datetime
from io import BytesIO
from uuid import UUID

from doubles.sessions import FakeMessageAttachmentStore
from fastapi import UploadFile
from starlette.datastructures import Headers

from backend.features.session.application import (
    StashImage,
)
from backend.features.session.presentation import (
    ImageAttachments,
)
from backend.shared.authentication import AuthenticatedUser


class TestUploadImageAttachmentRoute:
    def test_uploads_image_and_returns_reference(self) -> None:
        user_id = UUID(int=15)
        store = FakeMessageAttachmentStore()
        service = StashImage(store)
        file = UploadFile(
            file=BytesIO(b"1234"),
            filename="shot.png",
            headers=Headers({"content-type": "image/png"}),
        )

        attachments = ImageAttachments()
        attachments.current_user = AuthenticatedUser(
            id=user_id, access_expires_at=datetime(2100, 1, 1, tzinfo=UTC)
        )
        response = asyncio.run(attachments.upload(file, stash_image=service))

        assert response.storage_key == f"users/{user_id}/stash/{response.id}.png"
        assert store.signed_url_requests == [(response.storage_key, 900)]
        assert response.url == f"https://example.com/{response.storage_key}"
        assert response.content_type == "image/png"
        assert response.file_name == "shot.png"
        assert response.size_bytes == 4
