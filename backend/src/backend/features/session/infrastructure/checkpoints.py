from collections.abc import Mapping
from typing import Any
from uuid import UUID

from agent import AgentCheckpoint, AgentCommit
from sqlalchemy import Update, update
from sqlalchemy.dialects.postgresql import Insert, insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend.features.session.infrastructure.orm import AgentCheckpointRow


class SqlAgentCheckpointStore:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def load(self, *, session_id: UUID) -> AgentCheckpoint | None:
        async with self._session_factory() as session:
            row = await session.get(AgentCheckpointRow, session_id)
            if row is None:
                return None
            return AgentCheckpoint(state=row.state, execution=row.execution)

    async def save(self, *, session_id: UUID, commit: AgentCommit) -> None:
        async with self._session_factory() as session, session.begin():
            if commit.state is None:
                statement = _replace_execution_only(session_id, commit)
            else:
                statement = _replace_state_and_execution(
                    session_id, commit, state=commit.state
                )
            await session.execute(statement)


def _replace_execution_only(session_id: UUID, commit: AgentCommit) -> Update:
    return (
        update(AgentCheckpointRow)
        .where(AgentCheckpointRow.session_id == session_id)
        .values(execution=dict(commit.execution))
    )


def _replace_state_and_execution(
    session_id: UUID, commit: AgentCommit, *, state: Mapping[str, Any]
) -> Insert:
    columns = {"state": dict(state), "execution": dict(commit.execution)}
    return (
        insert(AgentCheckpointRow)
        .values(session_id=session_id, **columns)
        .on_conflict_do_update(
            index_elements=[AgentCheckpointRow.session_id], set_=columns
        )
    )
