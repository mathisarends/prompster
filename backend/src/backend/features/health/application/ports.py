from abc import ABC, abstractmethod


class ReadinessCheck(ABC):
    @abstractmethod
    async def __call__(self) -> None:
        """Raise ServiceNotReadyError when the service cannot take traffic."""
