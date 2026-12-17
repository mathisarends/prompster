from enum import StrEnum

from harnessed import event
from harnessed.events import TransientEvent


class SelectionMode(StrEnum):
    SINGLE_SELECT = "single_select"
    MULTI_SELECT = "multi_select"


class OnboardingEventKind(StrEnum):
    QUESTION_ASKED = "onboarding.question.asked"


@event(OnboardingEventKind.QUESTION_ASKED)
class QuestionAskedEvent(TransientEvent):
    question: str
    options: tuple[str, ...]
    hint: str | None = None
    recommended_option: str | None = None
    selection_mode: SelectionMode = SelectionMode.SINGLE_SELECT
    is_last_question: bool = False
