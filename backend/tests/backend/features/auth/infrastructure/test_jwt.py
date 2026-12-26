from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
import pytest

from backend.features.auth.infrastructure import JwtSettings
from backend.features.auth.infrastructure.jwt import JwtTokenIssuer
from backend.shared.authentication import (
    SessionExpiredError,
    SessionInvalidError,
    TokenType,
)

_TEST_TIME = datetime(2024, 1, 1, tzinfo=UTC)
_FAR_FUTURE = 4_102_444_800
_SIGNING_SECRET = "test-signing-secret-with-at-least-32-bytes"


class TestJwtTokenIssuer:
    @staticmethod
    def _issuer() -> JwtTokenIssuer:
        return JwtTokenIssuer(
            JwtSettings(
                jwt_secret=_SIGNING_SECRET,
                jwt_access_token_expire_minutes=15,
                jwt_refresh_token_expire_days=14,
                _env_file=None,
            )
        )

    def test_creates_and_validates_access_and_refresh_tokens(self) -> None:
        issuer = self._issuer()
        user_id = UUID(int=1)

        session = issuer.create_session(user_id)

        assert issuer.validate(session.access_token).user_id == user_id
        assert (
            issuer.validate(
                session.refresh_token,
                expected_type=TokenType.REFRESH,
            ).user_id
            == user_id
        )

    def test_rejects_token_with_unexpected_type(self) -> None:
        issuer = self._issuer()

        access_token = issuer.create_session(UUID(int=2)).access_token

        with pytest.raises(SessionInvalidError, match="Expected token type 'refresh'"):
            issuer.validate(access_token, expected_type=TokenType.REFRESH)

    def test_translates_expired_and_malformed_jwt_errors(self) -> None:
        issuer = self._issuer()
        expired_token = jwt.encode(
            {
                "sub": str(UUID(int=3)),
                "iat": _TEST_TIME,
                "exp": _TEST_TIME - timedelta(seconds=1),
                "type": TokenType.ACCESS.value,
            },
            _SIGNING_SECRET,
            algorithm="HS256",
        )

        with pytest.raises(SessionExpiredError, match="expired"):
            issuer.validate(expired_token)

        with pytest.raises(SessionInvalidError, match="Invalid token"):
            issuer.validate("not-a-jwt")

    @pytest.mark.parametrize(
        "claims",
        [
            pytest.param({"type": "access", "exp": _FAR_FUTURE}, id="missing-subject"),
            pytest.param(
                {"type": "access", "sub": "not-a-uuid", "exp": _FAR_FUTURE},
                id="subject-is-no-uuid",
            ),
            pytest.param(
                {"type": "access", "sub": str(UUID(int=4))}, id="missing-expiry"
            ),
            pytest.param(
                {"type": "access", "sub": str(UUID(int=4)), "exp": "tomorrow"},
                id="expiry-is-no-timestamp",
            ),
            pytest.param(
                {"type": "other", "sub": str(UUID(int=4)), "exp": _FAR_FUTURE},
                id="unknown-type",
            ),
            pytest.param(
                {"sub": str(UUID(int=4)), "exp": _FAR_FUTURE}, id="missing-type"
            ),
        ],
    )
    def test_rejects_signed_token_with_invalid_claims(
        self, claims: dict[str, str | int]
    ) -> None:
        token = jwt.encode(claims, _SIGNING_SECRET, algorithm="HS256")

        with pytest.raises(SessionInvalidError):
            self._issuer().validate(token)

    def test_reports_the_expiry_of_the_token(self) -> None:
        token = jwt.encode(
            {"type": "access", "sub": str(UUID(int=4)), "exp": _FAR_FUTURE},
            _SIGNING_SECRET,
            algorithm="HS256",
        )

        payload = self._issuer().validate(token)

        assert payload.expires_at == datetime.fromtimestamp(_FAR_FUTURE, tz=UTC)
