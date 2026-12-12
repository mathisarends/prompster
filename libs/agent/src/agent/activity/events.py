from enum import StrEnum

from harnessed import event
from harnessed.events import TransientEvent
from harnessed.models import ToolCall

from agent.activity.labels import ActionType


class ActivityEventKind(StrEnum):
    TOOL_CALL_ANNOUNCED = "activity.tool_call.announced"


@event(ActivityEventKind.TOOL_CALL_ANNOUNCED)
class ToolCallAnnouncedEvent(TransientEvent):
    """A tool call the UI shows, with the labels the model gave it.

    It follows harnessed's ``Tool.CallRequestedEvent`` for the same call; its
    ``Tool.CallFinishedEvent`` resolves it.
    """

    call: ToolCall
    status_label: str | None = None
    batch_label: str | None = None
    action_type: ActionType | None = None
