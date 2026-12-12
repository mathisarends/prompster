import hashlib
import json
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

from harnessed.errors import SessionFormatError
from harnessed.sessions import (
    SessionCommit,
    SessionRecovery,
    SessionState,
    StoredSession,
)

type JSONObject = Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class AgentCheckpoint:
    """The latest snapshot and the journal since it, in two JSONB columns."""

    state: JSONObject
    execution: JSONObject | None = None

    def restore(self) -> SessionState | SessionRecovery:
        if self.execution is None:
            return SessionState.from_dict(self.state)
        stored = StoredSession(*self.documents())
        return stored.recovery()

    def documents(self) -> tuple[JSONObject, list[JSONObject]]:
        if self.execution is None:
            raise SessionFormatError("A state without an execution has no session ID")
        if self.execution.get("version") == 6:
            return _legacy_session(self.state, self.execution)
        return self.state, self.execution["journal"]


@dataclass(frozen=True, slots=True)
class AgentCommit:
    """Replace the journal every time and the snapshot only when supplied."""

    execution: JSONObject
    state: JSONObject | None = None


type CommitSink = Callable[[AgentCommit], Awaitable[None]]


class CheckpointStore:
    """Adapt Harnessed's incremental writes to one Prompster checkpoint row."""

    def __init__(self, save: CommitSink, checkpoint: AgentCheckpoint | None) -> None:
        self._save = save
        self._snapshot: JSONObject | None = None
        self._journal: list[JSONObject] = []
        self.session_id: str | None = None
        if checkpoint is not None and checkpoint.execution is not None:
            snapshot, journal = checkpoint.documents()
            self._snapshot = snapshot
            self._journal = journal
            self.session_id = snapshot["session_id"]

    async def read(self, session_id: str) -> StoredSession | None:
        if self.session_id is None:
            self.session_id = session_id
        if self._snapshot is None:
            return None
        return StoredSession(self._snapshot, self._journal)

    async def write(self, commit: SessionCommit) -> None:
        if self.session_id is None:
            self.session_id = commit.session_id
        if commit.session_id != self.session_id:
            return
        snapshot = commit.snapshot.to_dict() if commit.snapshot is not None else None
        current = snapshot if snapshot is not None else self._snapshot
        if current is None:
            raise SessionFormatError("Missing initial session snapshot")
        # A snapshot can cover part or all of the incoming commit. Retain
        # only the suffix, including any earlier entries still needed on reopen.
        start = current["sequence"]
        journal = [entry for entry in self._journal if entry["sequence"] >= start]
        next_sequence = start + len(journal)
        journal.extend(
            entry.to_dict()
            for entry in commit.journal
            if entry.sequence >= next_sequence
        )
        await self._save(AgentCommit(execution={"journal": journal}, state=snapshot))
        self._snapshot = current
        self._journal = journal


def _legacy_session(
    state: JSONObject, execution: JSONObject
) -> tuple[JSONObject, list[JSONObject]]:
    """Convert the split Harnessed 0.26 checkpoint to a snapshot and journal.

    The old request slots already use the journal's message ID references.
    Keep the original state checksum check before the SDK upgrades the state.
    """
    canonical = json.dumps(state, sort_keys=True, separators=(",", ":"))
    if (
        hashlib.sha256(canonical.encode("ascii")).hexdigest()
        != execution["state_sha256"]
    ):
        raise SessionFormatError("Execution belongs to another conversation state")
    offset = execution["offset"]
    snapshot = {
        "version": 1,
        "state": state,
        "sequence": offset,
        **{
            key: execution[key]
            for key in ("session_id", "control", "seed", "assets", "files")
        },
    }
    entries = []
    for sequence, record in enumerate(execution["events"], start=offset):
        if record["type"] in ("checkpoint.request", "checkpoint.extension"):
            record = {
                **record,
                "type": record["type"].replace("checkpoint.", "journal."),
            }
        entries.append({"version": 1, "sequence": sequence, "record": record})
    if SessionState.from_dict(state).next_sequence != execution["state_sequence"]:
        raise SessionFormatError("Invalid conversation state sequence")
    return snapshot, entries
