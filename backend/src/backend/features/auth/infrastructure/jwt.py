from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pydantic import AwareDatetime, BaseModel, ConfigDict, ValidationError

from backend.features.auth.infrastructure.settings import JwtSettings
from backend.shared.authentication import (
    AuthSession,
    SessionExpiredError,
    SessionInvalidError,
    TokenIssuer,
    TokenPayload,
    TokenType,
)


class _JwtClaims(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)

    sub: UUID
    exp: AwareDatetime
    type: TokenType


class JwtTokenIssuer(TokenIssuer):
    def __init__(self, jwt_settings: JwtSettings) -> None:
        self._config = jwt_settings

    def create_session(self, user_id: UUID) -> AuthSession:
        now = datetime.now(UTC)
        access_token = self._encode(
            user_id,
            now,
            now + timedelta(minutes=self._config.jwt_access_token_expire_minutes),
            token_type=TokenType.ACCESS,
        )
        refresh_token = self._encode(
            user_id,
            now,
            now + timedelta(days=self._config.jwt_refresh_token_expire_days),
            token_type=TokenType.REFRESH,
        )

        return AuthSession(access_token=access_token, refresh_token=refresh_token)

    def validate(
        self,
        token: str,
        expected_type: TokenType = TokenType.ACCESS,
    ) -> TokenPayload:
        claims = self._decode(token)
        if claims.type is not expected_type:
            raise SessionInvalidError(f"Expected token type '{expected_type.value}'")
        return TokenPayload(user_id=claims.sub, expires_at=claims.exp)

    def _encode(
        self,
        user_id: UUID,
        iat: datetime,
        exp: datetime,
        *,
        token_type: TokenType,
    ) -> str:
        return jwt.encode(
            {
                "sub": str(user_id),
                "iat": iat,
                "exp": exp,
                "type": token_type.value,
            },
            self._config.jwt_secret.get_secret_value(),
            algorithm=self._config.jwt_algorithm,
        )

    def _decode(self, token: str) -> _JwtClaims:
        try:
            claims = jwt.decode(
                token,
                self._config.jwt_secret.get_secret_value(),
                algorithms=[self._config.jwt_algorithm],
            )
            return _JwtClaims.model_validate(claims)
        except jwt.ExpiredSignatureError as exc:
            raise SessionExpiredError("Token has expired") from exc
        except jwt.InvalidTokenError as exc:
            raise SessionInvalidError(f"Invalid token: {exc}") from exc
        except ValidationError as exc:
            raise SessionInvalidError("Token claims are invalid") from exc
