from urllib.parse import urlparse

from pydantic import Field, SecretStr, ValidationInfo, field_validator

from backend.env import AppSettings
from backend.features.oauth_connections.application import (
    SpotifyRedirectHostMismatchError,
)


class SpotifyAuthSettings(AppSettings, env_prefix="SPOTIFY_"):
    client_id: str = Field(description="From your Spotify developer app.")
    client_secret: SecretStr = Field(description="From the same app.")
    redirect_uri: str = Field(
        description=(
            "http://127.0.0.1:8000/api/v1/auth/spotify/callback locally. "
            "Needs the host of FRONTEND_BASE_URL."
        )
    )
    token_encryption_key: SecretStr = Field(
        description=(
            "Fernet key for stored Spotify tokens. Keep it stable. "
            "Create one: bash scripts/generate_fernet_key.sh"
        )
    )

    authorization_endpoint: str = "https://accounts.spotify.com/authorize"
    token_endpoint: str = "https://accounts.spotify.com/api/token"
    userinfo_endpoint: str = "https://api.spotify.com/v1/me"
    state_cookie_name: str = "spotify_oauth_state"

    def validate_redirect_host(self, frontend_base_url: str) -> None:
        redirect_host = urlparse(self.redirect_uri).hostname
        frontend_host = urlparse(frontend_base_url).hostname
        if (
            redirect_host
            and frontend_host
            and redirect_host.lower() != frontend_host.lower()
        ):
            raise SpotifyRedirectHostMismatchError(
                "SPOTIFY_REDIRECT_URI host must match frontend_base_url host "
                "so access cookies are sent on /auth/spotify/callback"
            )

    @field_validator("client_id", "redirect_uri")
    @classmethod
    def validate_required_values(cls, value: str, info: ValidationInfo) -> str:
        normalized = value.strip()
        if not normalized:
            if info.field_name == "client_id":
                raise ValueError("Spotify client ID is not configured")
            raise ValueError("Spotify redirect URI is not configured")
        return normalized

    @field_validator("client_secret", "token_encryption_key")
    @classmethod
    def validate_required_secrets(cls, value: SecretStr) -> SecretStr:
        normalized = value.get_secret_value().strip()
        if not normalized:
            raise ValueError("Spotify secret is not configured")
        return SecretStr(normalized)

    @field_validator(
        "redirect_uri",
        "authorization_endpoint",
        "token_endpoint",
        "userinfo_endpoint",
    )
    @classmethod
    def validate_spotify_urls(cls, v: str) -> str:
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("Spotify URLs must start with http:// or https://")
        return v.rstrip("/") if v else v
