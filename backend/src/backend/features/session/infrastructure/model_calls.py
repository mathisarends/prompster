from pydantic_ai import Agent
from pydantic_ai.models import Model


async def run_with_shared_client_open[OutputT](
    agent: Agent[None, OutputT], llm: Model, prompt: str
) -> OutputT:
    async with llm:
        result = await agent.run(prompt)
    return result.output
