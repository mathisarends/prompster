import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from harnessed.backends import Filesystem, LocalFilesystem, LocalShell, Shell
from harnessed.events import ToolCallFinishedEvent
from harnessed.models import ToolResult, ToolStatus
from harnessed.plugins import Sandbox
from harnessed.sandbox import SandboxConfig
from tests.agent.conftest import TAKE_ON_ME, FakeSpotify, ScriptedLlm

from agent import Agent, Phase, Workspace

_SEARCH = {"call-search": ("search_tracks", {"query": "a-ha"})}
_ADD = {"call-add": ("add_deck_tracks", {"uris": [TAKE_ON_ME.uri], "status": "Baue"})}
_NOTE = {
    "call-note": (
        "write_file",
        {"path": "notes/shortlist.md", "text": "Synthpop zuerst", "status": "Notiere"},
    )
}


class _DirectorySandbox:
    def __init__(self, root: Path) -> None:
        self._root = root

    async def start(self, config: SandboxConfig) -> None:
        shutil.copytree(config.workspace.path, self._root)

    @property
    def shell(self) -> Shell:
        return LocalShell(root=self._root)

    @property
    def filesystem(self) -> Filesystem:
        return LocalFilesystem(self._root)

    async def aclose(self) -> None:
        return None


class _KeptFiles:
    def __init__(self) -> None:
        self.archives: list[bytes | None] = []

    async def __call__(self, archive: bytes | None) -> None:
        self.archives.append(archive)


async def _run_turn(
    llm: ScriptedLlm,
    root: Path,
    *,
    archive: bytes | None = None,
    kept: _KeptFiles | None = None,
) -> dict[str, ToolResult]:
    workspace = Workspace(
        sandbox=Sandbox(backend=lambda: _DirectorySandbox(root)),
        archive=archive,
        on_archive=kept,
    )
    agent = Agent(
        llm.model,
        phase=Phase.BUILD,
        spotify=FakeSpotify(TAKE_ON_ME),
        workspace=workspace,
    )
    async with agent:
        return {
            event.call.id: event.result
            async for event in agent.stream("Los")
            if isinstance(event, ToolCallFinishedEvent)
        }


def _json_lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


@pytest.mark.asyncio
async def test_the_workspace_holds_the_deck_and_every_research_result(
    scripted_llm: Callable[..., ScriptedLlm], tmp_path: Path
) -> None:
    llm = scripted_llm(_SEARCH, _ADD, "Fertig")
    root = tmp_path / "workspace"

    await _run_turn(llm, root)

    assert _json_lines(root / "research" / "tracks-call-search.jsonl") == [
        {
            "uri": TAKE_ON_ME.uri,
            "title": "Take On Me",
            "artist": "a-ha",
            "year": 1985,
            "cover_url": None,
        }
    ]
    deck = _json_lines(root / "deck" / "tracks.jsonl")
    assert [(track["title"], track["spotify_uri"]) for track in deck] == [
        ("Take On Me", TAKE_ON_ME.uri)
    ]
    assert "deck/tracks.jsonl" in (root / "README.md").read_text("utf-8")


@pytest.mark.asyncio
async def test_the_agent_gets_shell_and_file_tools_with_the_workspace(
    scripted_llm: Callable[..., ScriptedLlm], tmp_path: Path
) -> None:
    llm = scripted_llm("Fertig")

    await _run_turn(llm, tmp_path / "workspace")

    assert {"run_command", "read_file", "write_file", "grep"} <= llm.tool_names[0]


@pytest.mark.asyncio
async def test_files_of_one_turn_are_restored_in_the_next(
    scripted_llm: Callable[..., ScriptedLlm], tmp_path: Path
) -> None:
    kept = _KeptFiles()
    await _run_turn(scripted_llm(_NOTE, "Notiert"), tmp_path / "first", kept=kept)
    next_turn = tmp_path / "second"

    await _run_turn(scripted_llm("Weiter"), next_turn, archive=kept.archives[-1])

    assert (next_turn / "notes" / "shortlist.md").read_text(
        "utf-8"
    ) == "Synthpop zuerst"
    assert sorted(path.name for path in next_turn.iterdir()) == [
        "README.md",
        "deck",
        "notes",
        "research",
    ]


@pytest.mark.asyncio
async def test_an_overlapping_edit_leaves_the_shortlist_intact_for_the_next_turn(
    scripted_llm: Callable[..., ScriptedLlm], tmp_path: Path
) -> None:
    path = "notes/shortlist.md"
    note = "Naughty Boy - La La La"
    write = {"call-note": ("write_file", {"path": path, "text": note})}
    edit = {"call-edit": ("edit", {"path": path, "old": "La La", "new": "La"})}
    kept = _KeptFiles()

    results = await _run_turn(
        scripted_llm(write, edit, "Fertig"), tmp_path / "first", kept=kept
    )
    next_turn = tmp_path / "second"
    await _run_turn(scripted_llm("Weiter"), next_turn, archive=kept.archives[-1])

    assert results["call-edit"].status is ToolStatus.ERROR
    assert (next_turn / path).read_text("utf-8") == note


@pytest.mark.asyncio
async def test_the_deck_is_not_kept_with_the_files_of_a_turn(
    scripted_llm: Callable[..., ScriptedLlm], tmp_path: Path
) -> None:
    kept = _KeptFiles()
    await _run_turn(
        scripted_llm(_SEARCH, _ADD, "Fertig"), tmp_path / "first", kept=kept
    )
    next_turn = tmp_path / "second"

    await _run_turn(scripted_llm("Weiter"), next_turn, archive=kept.archives[-1])

    assert (next_turn / "deck" / "tracks.jsonl").read_text("utf-8") == ""
    assert (next_turn / "research" / "tracks-call-search.jsonl").exists()


@pytest.mark.asyncio
async def test_no_workspace_means_no_shell_or_file_tools(
    scripted_llm: Callable[..., ScriptedLlm],
) -> None:
    llm = scripted_llm("Fertig")
    agent = Agent(llm.model, phase=Phase.BUILD, spotify=FakeSpotify(TAKE_ON_ME))

    async with agent:
        async for _ in agent.stream("Los"):
            pass

    assert not {"run_command", "write_file"} & llm.tool_names[0]
