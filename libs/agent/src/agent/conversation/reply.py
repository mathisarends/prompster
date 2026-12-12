from enum import StrEnum

from harnessed import Plugin, event, hook, needs
from harnessed.events import Message, TransientEvent
from harnessed.sessions import SessionContext


class ReplyEventKind(StrEnum):
    ASSISTANT_REPLIED = "conversation.assistant.replied"


@event(ReplyEventKind.ASSISTANT_REPLIED)
class AssistantRepliedEvent(TransientEvent):
    """The complete text of one assistant message, after its text deltas.

    ``final`` marks the answer that ends the tool loop; other replies are the
    model's comments between tool calls.
    """

    message_id: str
    text: str
    final: bool


class ReplyPlugin(Plugin):
    """Put finished assistant messages on the stream, which carries only deltas."""

    emits = (AssistantRepliedEvent,)
    session = needs(SessionContext)

    @hook(Message.AssistantEvent)
    async def publish_reply(self, event: Message.AssistantEvent) -> None:
        message = event.message
        if event.interrupted or not (text := message.answer_text):
            return
        await self.session.emit(
            AssistantRepliedEvent(
                message_id=message.id,
                text=text,
                final=not message.tool_calls,
            )
        )
