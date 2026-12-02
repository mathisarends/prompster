from dataclasses import replace
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.session.application import (
    Summary,
    SummaryQuery,
)
from backend.features.session.infrastructure.orm import (
    PlaylistRow,
    PlaylistTrackRow,
    SessionRow,
)

# A deck shows a 2x2 mosaic like a Spotify playlist, so four covers are enough.
_MOSAIC_SIZE = 4


class SqlSummaryQuery(SummaryQuery):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_owner(
        self,
        *,
        owner_id: UUID,
        limit: int,
        offset: int,
    ) -> list[Summary]:
        stmt = self._select(owner_id)
        return await self._fetch(stmt, limit=limit, offset=offset)

    async def search_for_owner(
        self,
        *,
        owner_id: UUID,
        query: str,
        limit: int,
        offset: int,
    ) -> list[Summary]:
        stmt = self._select(owner_id).where(
            SessionRow.title.ilike(f"%{query.strip()}%")
        )
        return await self._fetch(stmt, limit=limit, offset=offset)

    @staticmethod
    def _select(owner_id: UUID) -> Select:
        return select(
            SessionRow.id,
            SessionRow.title,
            SessionRow.is_starred,
            SessionRow.created_at,
            SessionRow.last_activity_at,
        ).where(SessionRow.owner_id == owner_id)

    async def _fetch(self, stmt: Select, *, limit: int, offset: int) -> list[Summary]:
        page = (
            stmt.order_by(SessionRow.last_activity_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(page)
        summaries = [
            Summary(
                id=row.id,
                title=row.title,
                is_starred=row.is_starred,
                created_at=row.created_at or row.last_activity_at,
                last_activity_at=row.last_activity_at or row.created_at,
            )
            for row in result.all()
        ]
        session_ids = [summary.id for summary in summaries]
        covers = await self._covers(session_ids)
        return [
            replace(summary, cover_urls=tuple(covers.get(summary.id, [])))
            for summary in summaries
        ]

    async def _covers(self, session_ids: list[UUID]) -> dict[UUID, list[str]]:
        """First distinct track covers per deck, in playlist order."""
        if not session_ids:
            return {}
        stmt = (
            select(PlaylistRow.session_id, PlaylistTrackRow.cover_url)
            .join(
                PlaylistRow,
                PlaylistTrackRow.playlist_id == PlaylistRow.id,
            )
            .where(PlaylistRow.session_id.in_(session_ids))
            .where(PlaylistTrackRow.cover_url.is_not(None))
            .order_by(PlaylistRow.session_id, PlaylistTrackRow.position)
        )
        result = await self._session.execute(stmt)
        covers: dict[UUID, list[str]] = {}
        for session_id, cover_url in result.all():
            deck = covers.setdefault(session_id, [])
            if len(deck) < _MOSAIC_SIZE and cover_url not in deck:
                deck.append(cover_url)
        return covers
