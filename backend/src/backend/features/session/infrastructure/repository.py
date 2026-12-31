from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.features.session.domain import (
    Session,
    SessionNotFoundError,
    SessionRepository,
)
from backend.features.session.infrastructure.models import (
    PlaylistRow,
    SessionRow,
    ToolCallSequenceRow,
    UserMessageRow,
)
from backend.features.session.infrastructure.orm_mapper import OrmMapper
from backend.platform.database import Repository


class SqlSessionRepository(Repository[SessionRow, Session], SessionRepository):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=SessionRow)
        self._mapper = OrmMapper()

    async def get_by_id(self, *, session_id: UUID) -> Session:
        session = await self.session.scalar(self._detail_query(session_id=session_id))
        if session is None:
            raise SessionNotFoundError
        return self._to_domain(session)

    async def update(
        self,
        *,
        session_id: UUID,
        title: str | None,
    ) -> Session:
        session = await self.get_by_id(session_id=session_id)
        if title is not None:
            session.title = title
        return await self.save(session=session)

    async def delete(self, *, session_id: UUID) -> None:
        deleted = await self.delete_by_id(session_id)
        if not deleted:
            raise SessionNotFoundError

    async def save(self, *, session: Session) -> Session:
        orm = await self.session.scalar(self._detail_query(session_id=session.id))
        if orm is None:
            orm = SessionRow(id=session.id)
            self.session.add(orm)

        self._mapper.sync(orm=orm, session=session)

        await self.session.flush()
        return self._to_domain(orm)

    def _to_domain(self, orm: SessionRow) -> Session:
        return self._mapper.to_domain(orm)

    def _to_orm(self, domain: Session) -> SessionRow:
        return self._mapper.to_orm(domain)

    def _detail_query(self, *, session_id: UUID):
        return (
            select(SessionRow)
            .where(SessionRow.id == session_id)
            .options(
                selectinload(SessionRow.user_messages).selectinload(
                    UserMessageRow.attachments
                ),
                selectinload(SessionRow.user_messages).selectinload(
                    UserMessageRow.image_attachments
                ),
                selectinload(SessionRow.assistant_messages),
                selectinload(SessionRow.user_curation_events),
                selectinload(SessionRow.playlist_references),
                selectinload(SessionRow.artist_references),
                selectinload(SessionRow.onboarding_questions),
                selectinload(SessionRow.tool_call_sequences).selectinload(
                    ToolCallSequenceRow.calls
                ),
                selectinload(SessionRow.playlist).selectinload(PlaylistRow.tracks),
            )
        )
