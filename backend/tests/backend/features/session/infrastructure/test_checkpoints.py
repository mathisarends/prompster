import asyncio
import os
from uuid import UUID

import pytest
from fastapi_canon import Application, Feature, Scoped
from fastapi_canon.integrations.database import Database, Tables
from sqlalchemy import Column, MetaData, Table, Uuid
from sqlalchemy.ext.asyncio import AsyncSession

from agent import AgentCheckpoint, AgentCommit
from backend.features.session.infrastructure.checkpoints import AgentCheckpoints
from backend.features.session.infrastructure.models import AgentCheckpointRow
from backend.features.session.infrastructure.provider import CheckpointProvider


@pytest.mark.asyncio
async def test_checkpoint_survives_stream_rollback_and_execution_only_updates() -> None:
    url = os.getenv("TEST_POSTGRES_URI")
    if not url:
        pytest.skip("Set TEST_POSTGRES_URI to exercise PostgreSQL checkpoint storage")
    sessions = Table("sessions", MetaData(), Column("id", Uuid, primary_key=True))
    feature = Feature(
        name="session",
        providers=[CheckpointProvider],
        integrations=[Tables(sessions, AgentCheckpointRow)],
    )
    composition = Application(
        features=[feature],
        integrations=[Database.for_test(url=url)],
    )
    session_id = UUID(int=1)
    async with composition.container() as container:
        async with container() as request:
            db = await request.get(AsyncSession)
            await db.execute(sessions.insert().values(id=session_id))

        scoped = await container.get(Scoped[AgentCheckpoints])
        async with scoped.open() as checkpoints:
            assert await checkpoints.load(session_id) is None

        with pytest.raises(asyncio.CancelledError):
            async with container() as stream:
                db = await stream.get(AsyncSession)
                await db.execute(sessions.insert().values(id=UUID(int=2)))
                async with scoped.open() as checkpoints:
                    await checkpoints.save(
                        session_id,
                        AgentCommit(state={"step": 1}, execution={"messages": []}),
                    )
                raise asyncio.CancelledError

        async with container() as request:
            db = await request.get(AsyncSession)
            assert (await db.scalars(sessions.select())).all() == [session_id]
        async with scoped.open() as checkpoints:
            assert await checkpoints.load(session_id) == AgentCheckpoint(
                state={"step": 1}, execution={"messages": []}
            )
        async with scoped.open() as checkpoints:
            await checkpoints.save(session_id, AgentCommit(execution={"messages": [1]}))
        async with scoped.open() as checkpoints:
            assert await checkpoints.load(session_id) == AgentCheckpoint(
                state={"step": 1}, execution={"messages": [1]}
            )
