from collections.abc import Mapping
from dataclasses import dataclass
from uuid import UUID

from backend.presentation.authentication.errors import (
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
    cookies: Mapping[str, str],
    token_issuer: TokenIssuer,
    *,
    cookie_name: str,
    expected_type: TokenType,
) -> TokenPayload:
    token = cookies.get(cookie_name)
    if not token:
        raise AuthenticationRequiredError

    try:
        return token_issuer.validate(token, expected_type=expected_type)
    except (SessionExpiredError, SessionInvalidError) as exc:
        raise AuthenticationRequiredError from exc
