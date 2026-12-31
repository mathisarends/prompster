from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, SecretStr

type SameSitePolicy = Literal["lax", "strict", "none"]


class AuthenticationRequiredError(Exception):
    pass


class ForbiddenOriginError(Exception):
    pass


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


@dataclass(frozen=True, slots=True)
class AuthCookieSettings:
    access_token_name: str
    refresh_token_name: str
    access_token_max_age_seconds: int
    refresh_token_max_age_seconds: int
    same_site_dev: SameSitePolicy
    same_site_prod: SameSitePolicy


@dataclass(frozen=True, slots=True)
class OAuthStatePolicy:
    ttl_seconds: int
    signing_secret: SecretStr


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
