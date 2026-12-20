import hashlib
import json
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass

from harnessed.errors import SessionFormatError
from harnessed.models.values import JSONValue
from harnessed.sessions import (
    SessionCommit,
    SessionRecovery,
    SessionState,
    StoredSession,
)

type JSONObject = Mapping[str, JSONValue]

_SPLIT_CHECKPOINT_VERSION = 6


@dataclass(frozen=True, slots=True)
class AgentCheckpoint:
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
        if self.execution.get("version") == _SPLIT_CHECKPOINT_VERSION:
            return _session_from_split_checkpoint(self.state, self.execution)
        return self.state, self.execution["journal"]


@dataclass(frozen=True, slots=True)
class AgentCommit:
    execution: JSONObject
    state: JSONObject | None = None


type CommitSink = Callable[[AgentCommit], Awaitable[None]]


class CheckpointStore:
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
        first_uncovered = current["sequence"]
        journal = [
            entry for entry in self._journal if entry["sequence"] >= first_uncovered
        ]
        first_new = first_uncovered + len(journal)
        journal.extend(
            entry.to_dict() for entry in commit.journal if entry.sequence >= first_new
        )
        await self._save(AgentCommit(execution={"journal": journal}, state=snapshot))
        self._snapshot = current
        self._journal = journal


def _session_from_split_checkpoint(
    state: JSONObject, execution: JSONObject
) -> tuple[JSONObject, list[JSONObject]]:
    _require_matching_checksum(state, execution)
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


def _require_matching_checksum(state: JSONObject, execution: JSONObject) -> None:
    canonical = json.dumps(state, sort_keys=True, separators=(",", ":"))
    checksum = hashlib.sha256(canonical.encode("ascii")).hexdigest()
    if checksum != execution["state_sha256"]:
        raise SessionFormatError("Execution belongs to another conversation state")
