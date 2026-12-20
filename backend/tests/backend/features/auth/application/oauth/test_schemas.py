import pytest
from pydantic import ValidationError

from backend.features.auth.application.oauth.schemas import (
    GoogleCallbackResult,
    SpotifyLoginCallbackResult,
)


@pytest.mark.parametrize(
    "result_type", [GoogleCallbackResult, SpotifyLoginCallbackResult]
)
def test_success_requires_a_session(result_type) -> None:
    with pytest.raises(ValidationError, match="must include only a session"):
        result_type(succeeded=True)


@pytest.mark.parametrize(
    "result_type", [GoogleCallbackResult, SpotifyLoginCallbackResult]
)
def test_failure_requires_a_reason(result_type) -> None:
    with pytest.raises(ValidationError, match="must include an error reason"):
        result_type(succeeded=False)
