from pydantic import Field, SecretStr

from backend.env import AppSettings
from backend.features.llm.domain import LLMProvider

_PROVIDERS_SIGNED_IN_BY_CODEX_LOGIN = frozenset({LLMProvider.CODEX})


class LLMCredentials(AppSettings):
    openai_api_key: SecretStr | None = Field(
        default=None,
        description="Needed while the default model in models.yml is from OpenAI.",
    )

    def providers_with_credentials(self) -> frozenset[LLMProvider]:
        if self.openai_api_key:
            return _PROVIDERS_SIGNED_IN_BY_CODEX_LOGIN | {LLMProvider.OPENAI}
        return _PROVIDERS_SIGNED_IN_BY_CODEX_LOGIN
