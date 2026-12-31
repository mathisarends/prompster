from fastapi import Response

from backend.env import EnvSettings
from backend.features.auth.presentation import AuthCookies
from backend.shared.authentication import AuthCookieSettings, AuthSession

_COOKIE_SETTINGS = AuthCookieSettings(
    access_token_name="access_token",
    refresh_token_name="refresh_token",
    access_token_max_age_seconds=3600,
    refresh_token_max_age_seconds=86400,
    same_site_dev="lax",
    same_site_prod="strict",
)


def _set_cookie_headers(response: Response) -> list[str]:
    return [
        value.decode("latin-1")
        for name, value in response.raw_headers
        if name == b"set-cookie"
    ]


class TestAuthCookies:
    def test_set_uses_host_only_cookies(self) -> None:
        response = Response()
        cookies = AuthCookies(
            cookie_settings=_COOKIE_SETTINGS,
            env_config=EnvSettings(frontend_base_url="http://127.0.0.1:5173"),
        )

        cookies.set(
            response=response,
            auth_session=AuthSession(
                access_token="access-1",
                refresh_token="refresh-1",
            ),
        )

        headers = _set_cookie_headers(response)
        active_cookie_headers = [
            header for header in headers if "Max-Age=0" not in header
        ]

        assert len(headers) == 2
        assert len(active_cookie_headers) == 2
        assert all("Domain=" not in header for header in active_cookie_headers)
        assert any(
            header.startswith("access_token=access-1")
            and "HttpOnly" in header
            and "SameSite=lax" in header
            for header in active_cookie_headers
        )
        assert any(
            header.startswith("refresh_token=refresh-1")
            and "HttpOnly" in header
            and "SameSite=lax" in header
            for header in active_cookie_headers
        )
