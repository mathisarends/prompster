from uuid import UUID

import pytest
from obstore.store import MemoryStore, S3Store

from backend.features.session.domain import Session
from backend.features.session.infrastructure.workspaces import AgentWorkspaces
from backend.platform.storage import S3ObjectStorage

_IMAGE = "python:3.14-slim"
_OWNER_ID = UUID(int=6)


def _storage() -> S3ObjectStorage:
    return S3ObjectStorage(
        store=MemoryStore(), signing_store=S3Store(bucket="prompster")
    )


def _session() -> Session:
    return Session.create(title="Roadtrip", owner_id=_OWNER_ID)


@pytest.mark.asyncio
async def test_without_an_image_the_agent_gets_no_workspace() -> None:
    workspaces = AgentWorkspaces(_storage(), image=None)

    assert await workspaces.of(_session()) is None


@pytest.mark.asyncio
async def test_the_first_turn_of_a_session_starts_with_an_empty_workspace() -> None:
    workspaces = AgentWorkspaces(_storage(), image=_IMAGE)

    workspace = await workspaces.of(_session())

    assert workspace is not None
    assert workspace.archive is None


@pytest.mark.asyncio
async def test_files_kept_after_a_turn_are_restored_for_the_same_session_only() -> None:
    workspaces = AgentWorkspaces(_storage(), image=_IMAGE)
    session = _session()
    first_turn = await workspaces.of(session)
    assert first_turn is not None
    assert first_turn.on_archive is not None

    await first_turn.on_archive(b"packed files")

    next_turn = await workspaces.of(session)
    other_session = await workspaces.of(_session())
    assert next_turn is not None
    assert other_session is not None
    assert next_turn.archive == b"packed files"
    assert other_session.archive is None


@pytest.mark.asyncio
async def test_the_files_are_stored_with_the_attachments_of_the_session() -> None:
    storage = _storage()
    session = _session()
    workspace = await AgentWorkspaces(storage, image=_IMAGE).of(session)
    assert workspace is not None
    assert workspace.on_archive is not None

    await workspace.on_archive(b"packed files")

    stored = await storage.list_files(f"users/{_OWNER_ID}/chat/{session.id}/")
    assert [file.name for file in stored] == ["workspace.tgz"]


@pytest.mark.asyncio
async def test_a_workspace_the_agent_emptied_is_not_restored() -> None:
    workspaces = AgentWorkspaces(_storage(), image=_IMAGE)
    session = _session()
    workspace = await workspaces.of(session)
    assert workspace is not None
    assert workspace.on_archive is not None
    await workspace.on_archive(b"packed files")

    await workspace.on_archive(None)

    next_turn = await workspaces.of(session)
    assert next_turn is not None
    assert next_turn.archive is None
