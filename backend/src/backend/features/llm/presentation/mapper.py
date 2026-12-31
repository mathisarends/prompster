from backend.features.llm.domain import LLMRegistry
from backend.features.llm.presentation.schemas import (
    LLMCapabilitiesResponse,
    LLMDefaultsResponse,
    LLMOptionResponse,
    LLMOptionsResponse,
)


def to_llm_options_response(registry: LLMRegistry) -> LLMOptionsResponse:
    items = [
        LLMOptionResponse(
            id=model.id,
            provider=model.provider,
            label=model.presentation.label,
            profile=model.presentation.profile,
            capabilities=LLMCapabilitiesResponse(
                temperature=model.capabilities.temperature,
                reasoning_effort=list(model.capabilities.reasoning_effort),
            ),
            defaults=LLMDefaultsResponse(
                reasoning_effort=model.defaults.reasoning_effort,
            ),
            is_default=model.id == registry.default_model.id,
        )
        for model in registry.available_models
    ]
    return LLMOptionsResponse(items=items)
