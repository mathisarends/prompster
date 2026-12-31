from contextlib import AbstractAsyncContextManager
from typing import Protocol


class UnitOfWork[ServiceT](Protocol):
    def open(self) -> AbstractAsyncContextManager[ServiceT]: ...
