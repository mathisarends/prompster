from collections.abc import Mapping, Sequence
from typing import Self

from redis.asyncio import Redis

from backend.shared.streams import StreamEntry, Streams

_FROM_THE_START = "0"
_MAX_ENTRIES_PER_READ = 256
_LONGEST_WAIT_SECONDS = 20.0
_ANSWER_OVERDUE_AFTER_SECONDS = _LONGEST_WAIT_SECONDS + 10.0


class RedisStreams(Streams):
    def __init__(self, client: Redis) -> None:
        self._client = client

    @classmethod
    def connect(cls, url: str) -> Self:
        client = Redis.from_url(
            url,
            decode_responses=True,
            socket_timeout=_ANSWER_OVERDUE_AFTER_SECONDS,
        )
        return cls(client)

    async def append(
        self,
        stream: str,
        fields: Mapping[str, str],
        *,
        max_entries: int,
        keep_seconds: int,
    ) -> str:
        async with self._client.pipeline(transaction=False) as pipeline:
            pipeline.xadd(stream, dict(fields), maxlen=max_entries, approximate=True)
            pipeline.expire(stream, keep_seconds)
            cursor, _expiry_was_set = await pipeline.execute()
        return cursor

    async def read(
        self, stream: str, *, after: str | None, wait_seconds: float
    ) -> Sequence[StreamEntry]:
        found = await self._client.xread(
            {stream: after or _FROM_THE_START},
            count=_MAX_ENTRIES_PER_READ,
            block=max(1, round(min(wait_seconds, _LONGEST_WAIT_SECONDS) * 1000)),
        )
        if not found:
            return []
        _stream, entries = found[0]
        return [StreamEntry(cursor=cursor, fields=fields) for cursor, fields in entries]

    async def aclose(self) -> None:
        await self._client.aclose()
