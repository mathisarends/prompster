from uuid import UUID

from backend.features.session.application import (
    MessageAttachmentStore,
    StoredAttachment,
    Summary,
    SummaryQuery,
)
from backend.features.session.domain import (
    Session,
    SessionNotFoundError,
    SessionRepository,
)


class FakeSessionRepository(SessionRepository):
    def __init__(self, *sessions: Session) -> None:
        self.sessions = {session.id: session for session in sessions}
        self.saved_sessions: list[Session] = []

    async def get_by_id(self, session_id: UUID) -> Session:
        if session_id not in self.sessions:
            raise SessionNotFoundError
        return self.sessions[session_id]

    async def save(self, *, session: Session) -> Session:
        self.sessions[session.id] = session
        self.saved_sessions.append(session)
        return session

    async def update(self, session_id: UUID, title: str | None) -> Session:
        session = await self.get_by_id(session_id)
        if title is not None:
            session.title = title
        return await self.save(session=session)

    async def delete(self, session_id: UUID) -> None:
        if session_id not in self.sessions:
            raise SessionNotFoundError
        del self.sessions[session_id]


class FakeMessageAttachmentStore(MessageAttachmentStore):
    def __init__(self) -> None:
        self.deleted_sessions: list[tuple[UUID, UUID]] = []
        self.deleted_user_ids: list[UUID] = []
        self.promoted_calls: list[tuple[UUID, UUID, str]] = []
        self.existing_storage_keys: set[str] = set()
        self.signed_url_requests: list[tuple[str, int]] = []

    async def save_stashed_image_attachment(
        self,
        *,
        user_id: UUID,
        attachment_id: UUID,
        file_name: str,
        content_type: str,
        content: bytes,
    ) -> StoredAttachment:
        storage_key = f"users/{user_id}/stash/{attachment_id}.png"
        self.existing_storage_keys.add(storage_key)
        return StoredAttachment(
            storage_key=storage_key,
            content_type=content_type,
            file_name=file_name,
            size_bytes=len(content),
        )

    async def promote_stashed_image_attachment(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        stash_storage_key: str,
    ) -> str:
        self.promoted_calls.append((user_id, session_id, stash_storage_key))
        file_name = stash_storage_key.rsplit("/", 1)[-1]
        destination_key = f"users/{user_id}/chat/{session_id}/{file_name}"
        self.existing_storage_keys.discard(stash_storage_key)
        self.existing_storage_keys.add(destination_key)
        return destination_key

    async def exists(self, *, storage_key: str) -> bool:
        return storage_key in self.existing_storage_keys

    async def load_bytes(self, *, storage_key: str) -> bytes:
        return b""

    async def create_signed_url(
        self, *, storage_key: str, expires_in_seconds: int
    ) -> str:
        self.signed_url_requests.append((storage_key, expires_in_seconds))
        return f"https://example.com/{storage_key}"

    async def delete_session_attachments(
        self, *, user_id: UUID, session_id: UUID
    ) -> None:
        self.deleted_sessions.append((user_id, session_id))

    async def delete_user_attachments(self, *, user_id: UUID) -> None:
        self.deleted_user_ids.append(user_id)


class FakeSessionSummaryQuery(SummaryQuery):
    def __init__(self, summaries: list[Summary]) -> None:
        self._summaries = summaries
        self.received_owner_id: UUID | None = None
        self.received_query: str | None = None
        self.received_limit: int | None = None
        self.received_offset: int | None = None

    async def list_for_owner(
        self,
        *,
        owner_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Summary]:
        self.received_owner_id = owner_id
        self.received_limit = limit
        self.received_offset = offset
        return self._summaries

    async def search_for_owner(
        self,
        *,
        owner_id: UUID,
        query: str,
        limit: int,
        offset: int,
    ) -> list[Summary]:
        self.received_owner_id = owner_id
        self.received_query = query
        self.received_limit = limit
        self.received_offset = offset
        return self._summaries
