from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi_canon import ServiceScope


class FakeServiceScope[ServiceT](ServiceScope[ServiceT]):
    def __init__(self, service: ServiceT) -> None:
        self._fake = service
        self.is_open = False

    @asynccontextmanager
    async def __call__(self) -> AsyncGenerator[ServiceT]:
        self.is_open = True
        try:
            yield self._fake
        finally:
            self.is_open = False
