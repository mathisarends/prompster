from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StreamEntry:
    cursor: str
    fields: Mapping[str, str]


class Streams(ABC):
    @abstractmethod
    async def append(
        self,
        stream: str,
        fields: Mapping[str, str],
        *,
        max_entries: int,
        keep_seconds: int,
    ) -> str:
        """Add an entry and return its cursor.

        The oldest entries beyond max_entries are dropped, and the stream is
        deleted once nothing was added for keep_seconds.
        """

    @abstractmethod
    async def read(
        self, stream: str, *, after: str | None, wait_seconds: float
    ) -> Sequence[StreamEntry]:
        """Return the entries after the cursor, waiting for the first one.

        Nothing is returned when none arrived in time, which may be sooner
        than wait_seconds.
        """
