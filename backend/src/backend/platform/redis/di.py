from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide

from backend.platform.redis import RedisSettings, RedisStreams
from backend.shared.streams import Streams


class StreamsProvider(Provider):
    @provide(scope=Scope.APP)
    def redis_settings(self) -> RedisSettings:
        return RedisSettings()

    @provide(scope=Scope.APP)
    async def streams(self, settings: RedisSettings) -> AsyncIterator[Streams]:
        streams = RedisStreams.connect(settings.redis_url.get_secret_value())
        try:
            yield streams
        finally:
            await streams.aclose()
