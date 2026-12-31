from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import Field, model_validator

from backend.features.session.presentation.identifiers import SessionId
from backend.presentation import Schema


class SessionUpdateRequest(Schema):
    title: str = Field(min_length=1, max_length=120)


class SessionSummaryResponse(Schema):
    id: SessionId
    title: str
    is_starred: bool
    created_at: datetime
    last_activity_at: datetime
    cover_urls: list[str] = Field(default_factory=list)


class SessionSummaryListResponse(Schema):
    items: list[SessionSummaryResponse]


class ActiveRunResponse(Schema):
    run_id: UUID | None = None


class SubmitOnboardingAnswerRequest(Schema):
    question_id: UUID
    answer: str | None = Field(default=None, min_length=1, max_length=2000)
    answers: list[str] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def validate_answer_payload(self) -> Self:
        if self.answer is not None and self.answer.strip():
            return self
        if any(answer.strip() for answer in self.answers):
            return self
        raise ValueError("At least one onboarding answer is required.")
