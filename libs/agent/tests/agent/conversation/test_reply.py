import pytest
from harnessed import Agent
from harnessed.models import ModelChunk, TextPartRef, TextPurpose
from harnessed.testing import ScriptedModel

from agent.conversation import AssistantRepliedEvent, ReplyPlugin


@pytest.mark.asyncio
async def test_progress_does_not_become_part_of_the_finished_reply() -> None:
    model = ScriptedModel(
        [
            [
                ModelChunk(
                    text="Searching...", text_part=TextPartRef(0, TextPurpose.PROGRESS)
                ),
                ModelChunk(text="Done.", text_part=TextPartRef(1, TextPurpose.ANSWER)),
            ]
        ]
    )
    agent = Agent(model=model, plugins=[ReplyPlugin()])

    async with agent.session() as session, session.stream("Find a track") as stream:
        replies = [e async for e in stream if isinstance(e, AssistantRepliedEvent)]

    assert [reply.text for reply in replies] == ["Done."]
