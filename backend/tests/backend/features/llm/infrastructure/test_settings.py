import pytest

from backend.features.llm.domain import LLMProvider
from backend.features.llm.infrastructure.settings import LLMCredentials


def test_openai_has_credentials_with_an_api_key() -> None:
    credentials = LLMCredentials(openai_api_key="key")

    assert credentials.providers_with_credentials() == {
        LLMProvider.OPENAI,
        LLMProvider.CODEX,
    }


@pytest.mark.parametrize("api_key", [None, ""])
def test_codex_counts_without_an_api_key_because_codex_login_signs_it_in(
    api_key: str | None,
) -> None:
    credentials = LLMCredentials(openai_api_key=api_key)

    assert credentials.providers_with_credentials() == {LLMProvider.CODEX}
