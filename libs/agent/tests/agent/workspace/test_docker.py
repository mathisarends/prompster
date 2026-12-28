import json
import os
from collections.abc import Callable

import pytest
from harnessed.events import ToolCallFinishedEvent
from tests.agent.conftest import TAKE_ON_ME, FakeSpotify, ScriptedLlm

from agent import Agent, Phase, docker_workspace

_SEARCH = {"call-search": ("search_tracks", {"query": "a-ha"})}
_COUNT_AND_NOTE = {
    "call-shell": (
        "run_command",
        {
            "argv": [
                "sh",
                "-c",
                "grep -c 'a-ha' research/*.jsonl > notes.txt && id -u >> notes.txt",
            ],
            "status": "Zähle",
        },
    )
}
_READ_NOTE = {
    "call-read": ("run_command", {"argv": ["cat", "notes.txt"], "status": "Lese"})
}
_REACH_OUT = {
    "call-net": (
        "run_command",
        {
            "argv": [
                "python3",
                "-c",
                "import socket; socket.create_connection(('1.1.1.1', 53), 3)",
            ],
            "status": "Teste",
        },
    )
}


@pytest.fixture
def image() -> str:
    image = os.getenv("TEST_SANDBOX_IMAGE")
    if not image:
        pytest.skip("Set TEST_SANDBOX_IMAGE to a pulled image with python3 and tar")
    return image


async def _outputs_of_a_turn(
    llm: ScriptedLlm,
    image: str,
    *,
    archive: bytes | None = None,
    kept: list[bytes | None] | None = None,
) -> dict[str, str]:
    async def keep(packed: bytes | None) -> None:
        if kept is not None:
            kept.append(packed)

    agent = Agent(
        llm.model,
        phase=Phase.BUILD,
        spotify=FakeSpotify(TAKE_ON_ME),
        workspace=docker_workspace(image, archive=archive, on_archive=keep),
    )
    async with agent:
        events = [event async for event in agent.stream("Los")]
    return {
        event.call.id: event.result.text
        for event in events
        if isinstance(event, ToolCallFinishedEvent)
    }


@pytest.mark.asyncio
async def test_a_container_keeps_the_agents_files_for_the_next_turn(
    scripted_llm: Callable[..., ScriptedLlm], image: str
) -> None:
    kept: list[bytes | None] = []
    await _outputs_of_a_turn(
        scripted_llm(_SEARCH, _COUNT_AND_NOTE, "Fertig"), image, kept=kept
    )

    outputs = await _outputs_of_a_turn(
        scripted_llm(_READ_NOTE, "Gelesen"), image, archive=kept[-1]
    )

    note = json.loads(outputs["call-read"])["stdout"]
    matching_lines, unprivileged_user = note.split()
    assert (matching_lines, unprivileged_user) == ("1", "65532")


@pytest.mark.asyncio
async def test_a_container_has_no_network(
    scripted_llm: Callable[..., ScriptedLlm], image: str
) -> None:
    outputs = await _outputs_of_a_turn(scripted_llm(_REACH_OUT, "Fertig"), image)

    assert "Network is unreachable" in outputs["call-net"]
