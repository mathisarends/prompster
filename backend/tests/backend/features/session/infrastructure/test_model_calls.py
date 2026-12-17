import asyncio
from typing import Any, Self

from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart
from pydantic_ai.models.function import FunctionModel

from backend.features.session.infrastructure.model_calls import (
    run_with_shared_client_open,
)


class _ModelWithSharedClient(FunctionModel):
    def __init__(self) -> None:
        super().__init__(self._respond)
        self.open_contexts = 0

    async def __aenter__(self) -> Self:
        self.open_contexts += 1
        return self

    async def __aexit__(self, *_exc_info: object) -> None:
        self.open_contexts -= 1

    def _respond(self, *_request: Any) -> ModelResponse:
        return ModelResponse(parts=[TextPart(f"{self.open_contexts} open")])


def test_client_is_held_open_for_the_call_and_released_afterwards() -> None:
    model = _ModelWithSharedClient()
    agent = Agent(FunctionModel(model.function))

    output = asyncio.run(run_with_shared_client_open(agent, model, "Titel?"))

    assert output == "1 open"
    assert model.open_contexts == 0
