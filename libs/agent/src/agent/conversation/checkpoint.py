from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass

from harnessed.models import JSONValue
from harnessed.sessions import SessionCommit, SessionState, StoredSession

from agent.conversation.legacy import import_conversation

type JSONObject = Mapping[str, JSONValue]


@dataclass(frozen=True, slots=True)
class AgentCheckpoint:
    state: JSONObject
    execution: JSONObject | None = None

    @property
    def can_reopen(self) -> bool:
        return self.execution is not None and "checkpoint" in self.execution

    @property
    def session_id(self) -> str | None:
        return self.execution["checkpoint"]["session_id"] if self.can_reopen else None

    def stored_session(self) -> StoredSession:
        messages = [*self.state["messages"], *self.execution["messages"]]
        return StoredSession(messages, self.execution["checkpoint"])

    def imported_state(self) -> SessionState:
        return import_conversation(self.state, self.execution)


@dataclass(frozen=True, slots=True)
class AgentCommit:
    execution: JSONObject
    state: JSONObject | None = None


type CommitSink = Callable[[AgentCommit], Awaitable[None]]


class CheckpointStore:
    def __init__(
        self, save: CommitSink | None, checkpoint: AgentCheckpoint | None
    ) -> None:
        self._save = save
        can_reopen = checkpoint is not None and checkpoint.can_reopen
        self._checkpoint = checkpoint if can_reopen else None

    async def read(self, session_id: str) -> StoredSession | None:
        del session_id
        return self._checkpoint.stored_session() if self._checkpoint else None

    async def write(self, commit: SessionCommit) -> None:
        belongs_to_subagent = commit.checkpoint.parent is not None
        if belongs_to_subagent:
            return
        previous = self._checkpoint
        new = [message.to_dict() for message in commit.messages]
        turn_is_open = commit.checkpoint.turn is not None
        if previous is None:
            state = {"messages": new}
            of_open_turn = []
        elif turn_is_open:
            state = None
            of_open_turn = [*previous.execution["messages"], *new]
        else:
            settled = [*previous.execution["messages"], *new]
            state = {"messages": [*previous.state["messages"], *settled]}
            of_open_turn = []
        execution = {
            "checkpoint": commit.checkpoint.to_dict(),
            "messages": of_open_turn,
        }
        if self._save is not None:
            await self._save(AgentCommit(execution=execution, state=state))
        self._checkpoint = AgentCheckpoint(
            state=previous.state if state is None else state, execution=execution
        )
