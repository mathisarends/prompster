from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Self
from uuid import UUID


class RunCommand(StrEnum):
    STOP = "stop"
    PAUSE = "pause"
    RESUME = "resume"


class RunKind(StrEnum):
    MESSAGE = "message"
    ONBOARDING = "onboarding"


class RunInProgressError(Exception):
    pass


class RunInterruptedError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class RunKey:
    session_id: UUID
    run_id: UUID


@dataclass(frozen=True, slots=True)
class Run:
    id: UUID
    session_id: UUID
    kind: RunKind
    model_id: str | None = None

    @property
    def key(self) -> RunKey:
        return RunKey(session_id=self.session_id, run_id=self.id)


@dataclass(frozen=True, slots=True)
class RunFailure:
    error: str
    message: str

    @classmethod
    def of(cls, error: BaseException) -> Self:
        return cls(error=type(error).__name__, message=str(error))


@dataclass(frozen=True, slots=True)
class RunUpdate:
    cursor: str
    payload: str | None = None
    closed: bool = False
    failure: RunFailure | None = None


class RunQueue(ABC):
    @abstractmethod
    async def add(self, run: Run) -> None:
        """Queue the run; a session with a queued or running run rejects it."""

    @abstractmethod
    async def claim(self, *, lease_seconds: float) -> Run | None:
        """Take the oldest queued run for the length of the lease."""

    @abstractmethod
    async def renew(self, run_id: UUID, *, lease_seconds: float) -> None:
        pass

    @abstractmethod
    async def remove(self, run_id: UUID) -> None:
        pass

    @abstractmethod
    async def remove_expired(self) -> Sequence[Run]:
        """Remove the runs whose worker stopped renewing the lease."""

    @abstractmethod
    async def find_for_session(self, session_id: UUID) -> Run | None:
        pass


class RunFeed(ABC):
    @abstractmethod
    async def publish(self, key: RunKey, payload: str) -> None:
        pass

    @abstractmethod
    async def close(self, key: RunKey, *, failure: RunFailure | None = None) -> None:
        pass

    @abstractmethod
    async def read(
        self, key: RunKey, *, after: str | None, wait_seconds: float
    ) -> Sequence[RunUpdate]:
        """Return the updates after the cursor, waiting for the first one."""


class RunInbox(ABC):
    @abstractmethod
    async def send(self, key: RunKey, command: RunCommand) -> None:
        pass

    @abstractmethod
    def commands(self, key: RunKey) -> AsyncGenerator[RunCommand]:
        """Yield every command sent to the run, including earlier ones."""


class RunSignal(ABC):
    @abstractmethod
    async def notify(self) -> None:
        """Tell the workers that a run was queued."""

    @abstractmethod
    def notifications(self) -> AsyncGenerator[None]:
        pass


class ActiveRun:
    def __init__(self, run: Run, inbox: RunInbox) -> None:
        self.session_id = run.session_id
        self._key = run.key
        self._inbox = inbox

    def commands(self) -> AsyncGenerator[RunCommand]:
        return self._inbox.commands(self._key)
