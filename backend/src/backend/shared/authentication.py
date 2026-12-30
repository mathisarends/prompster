from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

type SameSitePolicy = Literal["lax", "strict", "none"]

DEFAULT_ACCESS_COOKIE = "access_token"
DEFAULT_REFRESH_COOKIE = "refresh_token"


class SessionExpiredError(Exception):
    pass


class SessionInvalidError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    id: UUID
    access_expires_at: datetime


class AuthSession(BaseModel):
    access_token: str
    refresh_token: str


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"


class TokenPayload(BaseModel):
    user_id: UUID
    expires_at: datetime


class TokenIssuer(ABC):
    @abstractmethod
    def create_session(self, user_id: UUID) -> AuthSession: ...

    @abstractmethod
    def validate(
        self,
        token: str,
        expected_type: TokenType = TokenType.ACCESS,
    ) -> TokenPayload: ...
