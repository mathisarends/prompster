import asyncio
import os
from uuid import UUID

import pytest
from agent import AgentCheckpoint, AgentCommit
from fastapi_canon import Composition, Feature, Scoped
from fastapi_canon.integrations import AppIntegrations, FeatureIntegrations
from fastapi_canon.integrations.database import Database
from sqlalchemy import Column, MetaData, Table, Uuid
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.session.infrastructure.checkpoints import (
    LoadAgentCheckpoint,
    SaveAgentCheckpoint,
)
from backend.features.session.infrastructure.di import CheckpointProvider
from backend.features.session.infrastructure.orm import AgentCheckpointRow


@pytest.mark.asyncio
async def test_checkpoint_survives_stream_rollback_and_journal_only_updates() -> None:
    url = os.getenv("TEST_POSTGRES_URI")
    if not url:
        pytest.skip("Set TEST_POSTGRES_URI to exercise PostgreSQL checkpoint storage")
    sessions = Table("sessions", MetaData(), Column("id", Uuid, primary_key=True))
    feature = Feature(
        name="session",
        providers=[CheckpointProvider],
        integrations=FeatureIntegrations(tables=[sessions, AgentCheckpointRow]),
    )
    composition = Composition(
        features=[feature],
        integrations=AppIntegrations(database=Database.for_test(url=url)),
    )
    session_id = UUID(int=1)
    async with composition.container() as container:
        async with container() as request:
            db = await request.get(AsyncSession)
            await db.execute(sessions.insert().values(id=session_id))

        load = await container.get(Scoped[LoadAgentCheckpoint])
        save = await container.get(Scoped[SaveAgentCheckpoint])
        assert await load(session_id) is None

        with pytest.raises(asyncio.CancelledError):
            async with container() as stream:
                db = await stream.get(AsyncSession)
                await db.execute(sessions.insert().values(id=UUID(int=2)))
                await save(
                    session_id,
                    AgentCommit(state={"step": 1}, execution={"journal": []}),
                )
                raise asyncio.CancelledError

        async with container() as request:
            db = await request.get(AsyncSession)
            assert (await db.scalars(sessions.select())).all() == [session_id]
        assert await load(session_id) == AgentCheckpoint(
            state={"step": 1}, execution={"journal": []}
        )
        await save(session_id, AgentCommit(execution={"journal": [1]}))
        assert await load(session_id) == AgentCheckpoint(
            state={"step": 1}, execution={"journal": [1]}
        )
