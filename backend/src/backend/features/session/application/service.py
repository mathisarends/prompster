from uuid import UUID

from backend.features.session.application.access import get_authorized_session
from backend.features.session.application.ports import (
    MessageAttachmentStore,
    Summary,
    SummaryQuery,
)
from backend.features.session.domain import (
    PlaylistTrack,
    Session,
    SessionRepository,
)


class Sessions:
    def __init__(
        self,
        session_repository: SessionRepository,
        session_summary_query: SummaryQuery,
        message_attachment_store: MessageAttachmentStore,
    ) -> None:
        self._session_repository = session_repository
        self._session_summary_query = session_summary_query
        self._message_attachment_store = message_attachment_store

    async def get_by_id(self, *, session_id: UUID, user_id: UUID) -> Session:
        return await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )

    async def create(self, *, owner_id: UUID) -> Session:
        session = Session.create(owner_id=owner_id)
        session = await self._session_repository.create(session=session)
        return session

    async def update(
        self, *, session_id: UUID, user_id: UUID, title: str | None = None
    ) -> Session:
        session = await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )
        return await self._session_repository.update(
            session_id=session.id,
            title=title,
        )

    async def delete(self, *, session_id: UUID, user_id: UUID) -> None:
        session = await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )
        await self._session_repository.delete(session_id=session.id)
        await self._message_attachment_store.delete_session_attachments(
            user_id=session.owner_id,
            session_id=session.id,
        )

    async def star(self, *, session_id: UUID, user_id: UUID) -> Session:
        session = await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )
        session.star()
        return await self._session_repository.save(session=session)

    async def unstar(self, *, session_id: UUID, user_id: UUID) -> Session:
        session = await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )
        session.unstar()
        return await self._session_repository.save(session=session)

    async def add_track(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        title: str,
        artist: str,
        year: int,
        spotify_uri: str | None = None,
        cover_url: str | None = None,
    ) -> PlaylistTrack:
        session = await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )
        track = session.add_track(
            title=title,
            artist=artist,
            year=year,
            spotify_uri=spotify_uri,
            cover_url=cover_url,
        )
        await self._session_repository.save(session=session)
        return track

    async def remove_track(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        track_id: UUID,
    ) -> None:
        session = await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )
        session.remove_track(track_id=track_id)
        await self._session_repository.save(session=session)

    async def restore_user_curation_event(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        event_id: UUID,
    ) -> Session:
        session = await get_authorized_session(
            self._session_repository, session_id=session_id, user_id=user_id
        )
        session.restore_user_curation_event(event_id=event_id)
        return await self._session_repository.save(session=session)

    async def list(
        self,
        *,
        owner_id: UUID,
        limit: int,
        offset: int,
        query: str | None = None,
    ) -> list[Summary]:
        normalized_query = query.strip() if query else ""
        if normalized_query:
            return await self.search(
                owner_id=owner_id,
                query=normalized_query,
                limit=limit,
                offset=offset,
            )
        return await self._session_summary_query.list_for_owner(
            owner_id=owner_id,
            limit=limit,
            offset=offset,
        )

    async def search(
        self,
        *,
        owner_id: UUID,
        query: str,
        limit: int,
        offset: int,
    ) -> list[Summary]:
        return await self._session_summary_query.search_for_owner(
            owner_id=owner_id,
            query=query,
            limit=limit,
            offset=offset,
        )
