from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from harnessed import Agent
from harnessed.testing import ScriptedModel

from agent import AgentCheckpoint, AgentCommit
from agent.conversation import CheckpointStore

_SPLIT_CONVERSATION_STATE = {
    "version": 4,
    "history": [
        {"position": 1, "message": {"role": "user", "id": "m1", "content": "Hallo"}}
    ],
    "plugin_values": {},
    "turns": [],
    "steps": [],
    "assets": [],
}
_SPLIT_OPEN_TURN = {"version": 6, "session_id": "s1", "events": []}


def _saving_to(commits: list[AgentCommit]) -> Callable[[AgentCommit], Awaitable[None]]:
    async def save(commit: AgentCommit) -> None:
        commits.append(commit)

    return save


async def _answer(store: CheckpointStore, text: str, *, reply: str) -> list[str]:
    agent = Agent(model=ScriptedModel([reply]))
    async with agent.session(id="s1", store=store) as session:
        await session.run(text)
        return [
            message.text for message in session.messages if message.type != "system"
        ]


@pytest.mark.asyncio
async def test_first_commit_already_holds_both_parts() -> None:
    commits: list[AgentCommit] = []

    await _answer(CheckpointStore(_saving_to(commits), None), "Hallo", reply="Hi")

    assert commits[0].state == {"messages": []}
    assert commits[0].execution["checkpoint"]["session_id"] == "s1"


@pytest.mark.asyncio
async def test_settled_messages_are_only_rewritten_after_the_turn() -> None:
    commits: list[AgentCommit] = []

    await _answer(CheckpointStore(_saving_to(commits), None), "Hallo", reply="Hi")

    during_turn = [c for c in commits if c.execution["checkpoint"]["turn"] is not None]
    settled = commits[-1]
    assert during_turn
    assert all(commit.state is None for commit in during_turn)
    assert during_turn[-1].execution["messages"]
    assert settled.execution["messages"] == []
    assert settled.state is not None
    assert _texts(settled.state) == ["Hallo", "Hi"]


@pytest.mark.asyncio
async def test_saved_parts_reopen_the_conversation() -> None:
    commits: list[AgentCommit] = []
    await _answer(CheckpointStore(_saving_to(commits), None), "Hallo", reply="Hi")
    saved = AgentCheckpoint(state=commits[-1].state, execution=commits[-1].execution)

    messages = await _answer(CheckpointStore(None, saved), "Weiter", reply="Ok")

    assert saved.can_reopen
    assert saved.session_id == "s1"
    assert messages == ["Hallo", "Hi", "Weiter", "Ok"]


@pytest.mark.asyncio
async def test_checkpoint_of_an_older_version_is_imported_instead_of_reopened() -> None:
    checkpoint = AgentCheckpoint(_SPLIT_CONVERSATION_STATE, _SPLIT_OPEN_TURN)

    state = checkpoint.imported_state()

    assert not checkpoint.can_reopen
    assert checkpoint.session_id is None
    assert await CheckpointStore(None, checkpoint).read("s1") is None
    assert [entry.message.text for entry in state.history] == ["Hallo"]


def _texts(state: Any) -> list[str]:
    return [stored["message"]["content"] for stored in state["messages"]]
