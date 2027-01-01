from enum import StrEnum

from pydantic import Field, SecretStr, field_validator

from backend.env import AppSettings
from backend.shared.authentication import SameSitePolicy


class _JwtAlgorithm(StrEnum):
    HS256 = "HS256"
    RS256 = "RS256"


class AuthSettings(AppSettings):
    access_token_cookie_name: str = "access_token"
    jwt_refresh_token_cookie_name: str = "refresh_token"
    spotify_login_state_cookie_name: str = "spotify_login_state"

    cookie_samesite_dev: SameSitePolicy = Field(
        default="lax", description="lax, strict or none. Default: lax."
    )
    cookie_samesite_prod: SameSitePolicy = Field(
        default="strict", description="lax, strict or none. Default: strict."
    )


class JwtSettings(AppSettings):
    jwt_secret: SecretStr = Field(
        default=SecretStr("dev-secret-change-me"),
        description=(
            "Signs sessions and OAuth state. The default is public, so set your own "
            "outside development: bash scripts/generate_jwt_secret.sh"
        ),
    )
    jwt_algorithm: _JwtAlgorithm = Field(
        default=_JwtAlgorithm.HS256, description="HS256 or RS256."
    )
    jwt_access_token_expire_minutes: int = 60 * 24
    jwt_refresh_token_expire_days: int = 7


class GoogleAuthSettings(AppSettings, env_prefix="GOOGLE_"):
    client_id: str = Field(
        default="", description="Google OAuth client. Leave empty without Google."
    )
    client_secret: SecretStr = SecretStr("")
    redirect_uri: str = Field(
        default="",
        description="http://127.0.0.1:8000/api/v1/auth/google/callback locally.",
    )
    authorization_endpoint: str = "https://accounts.google.com/o/oauth2/v2/auth"
    scope: str = "openid profile"
    token_endpoint: str = "https://oauth2.googleapis.com/token"
    userinfo_endpoint: str = "https://openidconnect.googleapis.com/v1/userinfo"
    state_cookie_name: str = "oauth_state"

    @field_validator(
        "redirect_uri",
        "authorization_endpoint",
        "token_endpoint",
        "userinfo_endpoint",
    )
    @classmethod
    def validate_google_urls(cls, v: str) -> str:
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("Google URLs must start with http:// or https://")
        return v.rstrip("/") if v else v


class OAuthStateSettings(AppSettings, env_prefix="OAUTH_STATE_"):
    ttl_seconds: int = 60 * 10
