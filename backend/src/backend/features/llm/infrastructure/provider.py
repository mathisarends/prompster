from collections.abc import AsyncGenerator
from pathlib import Path

from dishka import Provider, Scope, provide
from pydantic_ai.models import Model

from backend.features.llm.application import ChatModels
from backend.features.llm.domain import LLMRegistry
from backend.features.llm.infrastructure.chat_models import LLMChatModels
from backend.features.llm.infrastructure.registry_loader import (
    load_llm_registry,
)
from backend.features.llm.infrastructure.settings import LLMCredentials

_LLM_CONFIG_PATH = Path(__file__).parents[1] / "models.yml"


class LLMFeatureProvider(Provider):
    @provide(scope=Scope.APP)
    def credentials(self) -> LLMCredentials:
        return LLMCredentials()

    @provide(scope=Scope.APP)
    def registry(self, credentials: LLMCredentials) -> LLMRegistry:
        return load_llm_registry(
            _LLM_CONFIG_PATH,
            providers_with_credentials=credentials.providers_with_credentials(),
        )

    @provide(scope=Scope.APP)
    async def chat_models(
        self,
        credentials: LLMCredentials,
    ) -> AsyncGenerator[ChatModels]:
        chat_models = LLMChatModels(credentials=credentials)
        try:
            yield chat_models
        finally:
            await chat_models.aclose()

    @provide(scope=Scope.APP)
    def default_llm(
        self,
        registry: LLMRegistry,
        chat_models: ChatModels,
    ) -> Model:
        return chat_models.get(registry.default_model)
