from pydantic_ai import Agent
from pydantic_ai.models import Model

from backend.features.session.application import (
    TitleGenerator,
)
from backend.features.session.infrastructure.model_calls import (
    run_with_shared_client_open,
)

_INSTRUCTIONS = (
    "Generate a short, concise title (max 5 words) for a session "
    "based on the user's initial prompt. Respond with only the title, no punctuation."
)


class LLMTitleGenerator(TitleGenerator):
    def __init__(self, llm: Model) -> None:
        self._llm = llm
        self._agent = Agent(llm, instructions=_INSTRUCTIONS)

    async def generate(self, initial_prompt: str) -> str:
        return await run_with_shared_client_open(self._agent, self._llm, initial_prompt)
