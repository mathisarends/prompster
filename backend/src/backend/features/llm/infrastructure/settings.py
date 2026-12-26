from pydantic import SecretStr

from backend.env import AppSettings


class LLMCredentials(AppSettings):
    openai_api_key: SecretStr | None = None
