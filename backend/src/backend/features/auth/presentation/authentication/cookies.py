from dataclasses import dataclass
from uuid import UUID

from backend.features.auth.presentation.authentication.errors import (
    AuthenticationRequiredError,
)
from backend.shared.authentication import (
    SameSitePolicy,
    SessionExpiredError,
    SessionInvalidError,
    TokenIssuer,
    TokenPayload,
    TokenType,
)


@dataclass(frozen=True, slots=True)
class AuthCookieSettings:
    access_token_name: str
    refresh_token_name: str
    access_token_max_age_seconds: int
    refresh_token_max_age_seconds: int
    same_site_dev: SameSitePolicy
    same_site_prod: SameSitePolicy


@dataclass(frozen=True, slots=True)
class RefreshingUser:
    id: UUID


def token_payload(
    token: str,
    token_issuer: TokenIssuer,
    *,
    expected_type: TokenType,
) -> TokenPayload:
    try:
        return token_issuer.validate(token, expected_type=expected_type)
    except (SessionExpiredError, SessionInvalidError) as exc:
        raise AuthenticationRequiredError from exc
