from enum import StrEnum

from harnessed import Plugin, event, hook, needs
from harnessed.events import AssistantMessageEvent, TransientEvent
from harnessed.sessions import SessionContext


class ReplyEventKind(StrEnum):
    ASSISTANT_REPLIED = "conversation.assistant.replied"


@event(ReplyEventKind.ASSISTANT_REPLIED)
class AssistantRepliedEvent(TransientEvent):
    message_id: str
    text: str
    ends_tool_loop: bool


class ReplyPlugin(Plugin):
    emits = (AssistantRepliedEvent,)
    session = needs(SessionContext)

    @hook(AssistantMessageEvent)
    async def publish_reply(self, event: AssistantMessageEvent) -> None:
        message = event.message
        if event.interrupted or not (text := message.answer_text):
            return
        await self.session.emit(
            AssistantRepliedEvent(
                message_id=message.id,
                text=text,
                ends_tool_loop=not message.tool_calls,
            )
        )
