from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
import pytest_asyncio
from fastapi_canon import Composition, Feature
from fastapi_canon.integrations import AppIntegrations, FeatureIntegrations
from fastapi_canon.integrations.database import Database
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.session.infrastructure.orm import (
    PlaylistRow,
    PlaylistTrackRow,
    SessionRow,
)
from backend.features.session.infrastructure.summary import (
    SqlSummaryQuery,
)

_NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)
_OWNER_ID = UUID(int=1)


@pytest_asyncio.fixture
async def orm() -> AsyncIterator[AsyncSession]:
    feature = Feature(
        name="session",
        integrations=FeatureIntegrations(
            tables=[SessionRow, PlaylistRow, PlaylistTrackRow]
        ),
    )
    composition = Composition(
        features=[feature], integrations=AppIntegrations(database=Database.for_test())
    )
    async with composition.container() as container, container() as request:
        yield await request.get(AsyncSession)


def _deck(
    orm: AsyncSession,
    *,
    number: int,
    covers: list[str | None],
    owner_id: UUID = _OWNER_ID,
) -> UUID:
    deck_id = UUID(int=100 + number)
    orm.add(
        SessionRow(
            id=deck_id,
            title=f"Deck {number}",
            owner_id=owner_id,
            is_starred=False,
            created_at=_NOW,
            last_activity_at=_NOW + timedelta(minutes=number),
        )
    )
    if covers:
        playlist_id = UUID(int=200 + number)
        orm.add(PlaylistRow(id=playlist_id, session_id=deck_id, created_at=_NOW))
        for position, cover in enumerate(covers):
            orm.add(
                PlaylistTrackRow(
                    id=UUID(int=1000 + number * 10 + position),
                    playlist_id=playlist_id,
                    position=position,
                    title=f"Song {position}",
                    artist="Artist",
                    year=1990,
                    cover_url=cover,
                    created_at=_NOW,
                )
            )
    return deck_id


@pytest.mark.asyncio
async def test_summaries_collect_up_to_four_distinct_covers_in_playlist_order(
    orm: AsyncSession,
) -> None:
    covers = [None, "https://img/1", "https://img/1", "https://img/2"]
    covers += ["https://img/3", "https://img/4", "https://img/5"]
    mosaic = _deck(orm, number=1, covers=covers)
    single = _deck(orm, number=2, covers=["https://img/9"])
    empty = _deck(orm, number=3, covers=[])
    await orm.flush()
    query = SqlSummaryQuery(orm)

    summaries = await query.list_for_owner(owner_id=_OWNER_ID, limit=10, offset=0)

    assert {summary.id: summary.cover_urls for summary in summaries} == {
        mosaic: ("https://img/1", "https://img/2", "https://img/3", "https://img/4"),
        single: ("https://img/9",),
        empty: (),
    }


@pytest.mark.asyncio
async def test_search_only_returns_matching_decks_for_the_owner(
    orm: AsyncSession,
) -> None:
    matching = _deck(orm, number=1, covers=["https://img/1"])
    _deck(orm, number=2, covers=[])
    _deck(orm, number=10, covers=[], owner_id=UUID(int=2))
    await orm.flush()
    query = SqlSummaryQuery(orm)

    summaries = await query.search_for_owner(
        owner_id=_OWNER_ID, query=" deck 1 ", limit=10, offset=0
    )

    assert [summary.id for summary in summaries] == [matching]
