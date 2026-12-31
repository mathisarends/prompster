import pytest
from pydantic import ValidationError

from backend.features.session.presentation.schemas.sessions import (
    SubmitOnboardingAnswerRequest,
)


class TestSubmitOnboardingAnswerRequest:
    def test_requires_non_empty_answer(self) -> None:
        with pytest.raises(ValidationError, match="at least 1 character"):
            SubmitOnboardingAnswerRequest(
                question_id="cbba96da-2ea9-44bc-878b-4898fb3c3593",
                answer="",
            )
