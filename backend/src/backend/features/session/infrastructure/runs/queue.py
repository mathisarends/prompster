from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.session.application import (
    Run,
    RunInProgressError,
    RunKind,
    RunQueue,
)
from backend.features.session.infrastructure.models import RunRow


class SqlRunQueue(RunQueue):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, run: Run) -> None:
        row = RunRow(
            id=run.id,
            created_at=datetime.now(UTC),
            session_id=run.session_id,
            kind=run.kind.value,
            model_id=run.model_id,
        )
        try:
            async with self._session.begin_nested():
                self._session.add(row)
                await self._session.flush()
        except IntegrityError as error:
            raise RunInProgressError(
                f"Session {run.session_id} is already running."
            ) from error

    async def claim(self, *, lease_seconds: float) -> Run | None:
        oldest_queued = (
            select(RunRow)
            .where(RunRow.lease_expires_at.is_(None))
            .order_by(RunRow.created_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        row = await self._session.scalar(oldest_queued)
        if row is None:
            return None
        row.lease_expires_at = _lease_end(lease_seconds)
        await self._session.flush()
        return _to_run(row)

    async def renew(self, run_id: UUID, *, lease_seconds: float) -> bool:
        renewed = await self._session.scalar(
            update(RunRow)
            .where(RunRow.id == run_id, RunRow.lease_expires_at.is_not(None))
            .values(lease_expires_at=_lease_end(lease_seconds))
            .returning(RunRow.id)
        )
        return renewed is not None

    async def remove(self, run_id: UUID) -> bool:
        removed = await self._session.scalar(
            delete(RunRow).where(RunRow.id == run_id).returning(RunRow.id)
        )
        return removed is not None

    async def remove_expired(self) -> Sequence[Run]:
        expired = await self._session.scalars(
            delete(RunRow)
            .where(RunRow.lease_expires_at < datetime.now(UTC))
            .returning(RunRow)
        )
        return [_to_run(row) for row in expired.all()]

    async def find_for_session(self, session_id: UUID) -> Run | None:
        row = await self._session.scalar(
            select(RunRow).where(RunRow.session_id == session_id)
        )
        return _to_run(row) if row is not None else None


def _lease_end(lease_seconds: float) -> datetime:
    return datetime.now(UTC) + timedelta(seconds=lease_seconds)


def _to_run(row: RunRow) -> Run:
    if row.id is None:
        raise ValueError("A stored run has an id.")
    return Run(
        id=row.id,
        session_id=row.session_id,
        kind=RunKind(row.kind),
        model_id=row.model_id,
    )
