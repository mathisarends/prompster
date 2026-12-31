import asyncio
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from doubles.sessions import FakeMessageAttachmentStore

from backend.features.session.application import ResolveImageUrls, Sessions
from backend.features.session.domain import Session
from backend.features.session.presentation.routers.sessions import create
from backend.shared.authentication import AuthenticatedUser


class _SessionCreationStub:
    def __init__(self, session: Session) -> None:
        self._session = session
        self.received_owner_id: UUID | None = None

    async def create(self, *, owner_id: UUID) -> Session:
        self.received_owner_id = owner_id
        return self._session


class TestCreateSessionRoute:
    def test_creates_empty_session(self) -> None:
        user_id = UUID(int=8)
        session = Session.create(
            title="",
            owner_id=user_id,
        )
        service = _SessionCreationStub(session=session)

        response = asyncio.run(
            create(
                current_user=AuthenticatedUser(
                    id=user_id, access_expires_at=datetime(2100, 1, 1, tzinfo=UTC)
                ),
                service=cast(Sessions, service),
                resolve_image_urls=ResolveImageUrls(FakeMessageAttachmentStore()),
            )
        )

        assert service.received_owner_id == user_id
        assert response.id == session.id
        assert response.title == ""
