import json
import logging
import re
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import asdict, dataclass
from pathlib import PurePosixPath

from harnessed import Plugin, PluginScope, hook, needs
from harnessed.filesystem import Filesystem
from harnessed.shell import Shell
from harnessed.workspace import Blob, Directory, Mount, Text

from agent.deck import (
    DeckCreatedEvent,
    DeckStore,
    DeckTrack,
    DeckTracksAddedEvent,
    DeckTracksRemovedEvent,
    DeckTracksReplacedEvent,
)
from agent.research import (
    FoundPlaylist,
    FoundTrack,
    PlaylistsFoundEvent,
    TracksFoundEvent,
)

logger = logging.getLogger(__name__)

type ArchiveSink = Callable[[bytes | None], Awaitable[None]]

MAX_ARCHIVE_BYTES = 8 * 1_048_576
_ARCHIVE_TIMEOUT_SECONDS = 60.0
_DECK = "deck"
_DECK_TRACKS = f"{_DECK}/tracks.jsonl"
_README = "README.md"
_RESEARCH = "research"
_RESTORED_ARCHIVE = ".restored.tgz"
_NEXT_ARCHIVE = ".kept.tgz"
_REWRITTEN_EVERY_TURN = frozenset({_DECK, _README, _RESTORED_ARCHIVE, _NEXT_ARCHIVE})
_UNSAFE_IN_A_FILE_NAME = re.compile(r"[^A-Za-z0-9_-]+")

_LAYOUT = """\
# Workspace

- `deck/tracks.jsonl` is the current deck, one track per line. It is rewritten
  after every deck change; edit the deck with the deck tools, not this file.
- `research/` holds every Spotify result of this conversation as JSON lines,
  one file per search or playlist.
- Everything else is yours. Files you create stay for the next message.
"""

_INSTRUCTIONS = """\
<workspace>
You work in `/workspace`, an isolated directory without network access. `README.md` describes its layout.

- Every track search and playlist is saved under `research/` as JSON lines. Use `grep`, `sort`, `uniq`, `cut` and `wc` on these files to compare, dedupe and count candidates instead of searching again or recalling long results.
- `deck/tracks.jsonl` mirrors the deck. Read it for checks such as years or artists per decade. Change the deck only with the deck tools.
- `run_command` takes an argv without shell expansion. For pipes and redirects run `sh -c '...'`.
- Keep notes, shortlists and other artifacts in files of your own. They are still there at the next message.
</workspace>"""


@dataclass(frozen=True, slots=True)
class Workspace:
    sandbox: Plugin
    archive: bytes | None = None
    on_archive: ArchiveSink | None = None


class WorkspaceSeed(Plugin):
    def __init__(self, store: DeckStore, *, archive: bytes | None = None) -> None:
        super().__init__()
        self._store = store
        self._archive = archive

    def instructions(self) -> str:
        return _INSTRUCTIONS

    def workspace(self) -> Directory:
        deck = Text(lambda: _json_lines(_deck_tracks(self._store)))
        mounts = [
            Mount(_README, Text(_LAYOUT)),
            Mount(_DECK, Directory(Mount("tracks.jsonl", deck))),
            Mount(_RESEARCH, Directory()),
        ]
        if self._archive is not None:
            mounts.append(Mount(_RESTORED_ARCHIVE, Blob(self._archive)))
        return Directory(*mounts)


class WorkspaceFiles(Plugin):
    shell = needs(Shell)
    files = needs(Filesystem)

    def __init__(
        self,
        store: DeckStore,
        *,
        restores_archive: bool = False,
        on_archive: ArchiveSink | None = None,
    ) -> None:
        super().__init__()
        self._store = store
        self._restores_archive = restores_archive
        self._on_archive = on_archive

    async def setup(self, _scope: PluginScope) -> None:
        if not self._restores_archive:
            return
        unpacked = await self.shell.run(
            ["tar", "-xzf", _RESTORED_ARCHIVE],
            timeout_seconds=_ARCHIVE_TIMEOUT_SECONDS,
        )
        await self.files.delete(_RESTORED_ARCHIVE)
        if unpacked.returncode:
            logger.warning("Could not restore the workspace: %s", unpacked.stderr)

    async def teardown(self, _scope: PluginScope) -> None:
        if self._on_archive is None:
            return
        try:
            archive = await self._pack()
        except Exception:
            logger.exception("Could not pack the workspace; its files are not kept")
            return
        await self._on_archive(archive)

    @hook(TracksFoundEvent)
    async def save_found_tracks(self, event: TracksFoundEvent) -> None:
        await self._save_research("tracks", event.call_id, event.tracks)

    @hook(PlaylistsFoundEvent)
    async def save_found_playlists(self, event: PlaylistsFoundEvent) -> None:
        await self._save_research("playlists", event.call_id, event.playlists)

    @hook(DeckCreatedEvent)
    async def mirror_created_deck(self, _event: DeckCreatedEvent) -> None:
        await self._mirror_deck()

    @hook(DeckTracksAddedEvent)
    async def mirror_added_tracks(self, _event: DeckTracksAddedEvent) -> None:
        await self._mirror_deck()

    @hook(DeckTracksRemovedEvent)
    async def mirror_removed_tracks(self, _event: DeckTracksRemovedEvent) -> None:
        await self._mirror_deck()

    @hook(DeckTracksReplacedEvent)
    async def mirror_replaced_tracks(self, _event: DeckTracksReplacedEvent) -> None:
        await self._mirror_deck()

    async def _save_research(
        self,
        kind: str,
        call_id: str,
        found: Iterable[FoundTrack] | Iterable[FoundPlaylist],
    ) -> None:
        name = _UNSAFE_IN_A_FILE_NAME.sub("-", call_id).strip("-") or "result"
        await self.files.write(f"{_RESEARCH}/{kind}-{name}.jsonl", _json_lines(found))

    async def _mirror_deck(self) -> None:
        await self.files.write(_DECK_TRACKS, _json_lines(_deck_tracks(self._store)))

    async def _pack(self) -> bytes | None:
        kept = sorted(
            name
            for entry in await self.files.list(".")
            if (name := PurePosixPath(entry.path).name) not in _REWRITTEN_EVERY_TURN
        )
        if not kept:
            return None
        packed = await self.shell.run(
            ["tar", "-czf", _NEXT_ARCHIVE, "--", *kept],
            timeout_seconds=_ARCHIVE_TIMEOUT_SECONDS,
        )
        if packed.returncode:
            raise RuntimeError(f"tar failed: {packed.stderr}")
        archive = await self.files.read_bytes(
            _NEXT_ARCHIVE, limit=MAX_ARCHIVE_BYTES + 1
        )
        if len(archive) > MAX_ARCHIVE_BYTES:
            raise RuntimeError(f"The workspace exceeds {MAX_ARCHIVE_BYTES} bytes")
        return archive


def _deck_tracks(store: DeckStore) -> tuple[DeckTrack, ...]:
    deck = store.deck
    return deck.tracks if deck is not None else ()


def _json_lines(rows: Iterable[DeckTrack | FoundTrack | FoundPlaylist]) -> str:
    return "".join(json.dumps(asdict(row), ensure_ascii=False) + "\n" for row in rows)
