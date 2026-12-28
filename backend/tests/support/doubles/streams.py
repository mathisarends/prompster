import asyncio
from collections.abc import Mapping, Sequence

from backend.shared.streams import StreamEntry, Streams


class InMemoryStreams(Streams):
    def __init__(self) -> None:
        self.kept_seconds: dict[str, int] = {}
        self._entries: dict[str, list[StreamEntry]] = {}
        self._appended: dict[str, int] = {}
        self._changed = asyncio.Condition()

    async def append(
        self,
        stream: str,
        fields: Mapping[str, str],
        *,
        max_entries: int,
        keep_seconds: int,
    ) -> str:
        async with self._changed:
            position = self._appended.get(stream, 0) + 1
            self._appended[stream] = position
            entries = self._entries.setdefault(stream, [])
            entries.append(StreamEntry(cursor=str(position), fields=dict(fields)))
            del entries[:-max_entries]
            self.kept_seconds[stream] = keep_seconds
            self._changed.notify_all()
        return str(position)

    async def read(
        self, stream: str, *, after: str | None, wait_seconds: float
    ) -> Sequence[StreamEntry]:
        position = int(after) if after is not None else 0
        async with self._changed:
            try:
                async with asyncio.timeout(wait_seconds):
                    await self._changed.wait_for(lambda: self._after(stream, position))
            except TimeoutError:
                return []
            return self._after(stream, position)

    def fields_of(self, stream: str) -> list[Mapping[str, str]]:
        return [entry.fields for entry in self._entries.get(stream, [])]

    def _after(self, stream: str, position: int) -> list[StreamEntry]:
        return [
            entry
            for entry in self._entries.get(stream, [])
            if int(entry.cursor) > position
        ]
