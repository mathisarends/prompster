from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LLMProvider(StrEnum):
    OPENAI = "openai"
    CODEX = "codex"


class ReasoningEffort(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    XHIGH = "xhigh"


class ModelPresentation(BaseModel):
    model_config = ConfigDict(frozen=True)

    label: str = Field(min_length=1)
    profile: str = Field(min_length=1)


class ModelCapabilities(BaseModel):
    model_config = ConfigDict(frozen=True)

    temperature: bool
    reasoning_effort: tuple[ReasoningEffort, ...]


class ModelDefaults(BaseModel):
    model_config = ConfigDict(frozen=True)

    reasoning_effort: ReasoningEffort | None


class LLMModelInfo(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1)
    provider_model: str = Field(min_length=1)
    provider: LLMProvider
    enabled: bool = True
    presentation: ModelPresentation
    capabilities: ModelCapabilities
    defaults: ModelDefaults
    input_token_limit: int = Field(gt=0)


class ReasoningEffortSupport(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    supported: tuple[ReasoningEffort, ...]
    default: ReasoningEffort | None = None

    @model_validator(mode="after")
    def default_is_supported(self) -> Self:
        if self.default is not None and self.default not in self.supported:
            raise ValueError(
                f"Default reasoning effort '{self.default}' is not supported."
            )
        return self


class ModelFacts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    input_token_limit: int = Field(gt=0)
    temperature: bool
    reasoning_effort: ReasoningEffortSupport


class Offering(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    model: str = Field(min_length=1)
    provider: LLMProvider
    label: str = Field(min_length=1)
    profile: str = Field(min_length=1)
    enabled: bool = True


class LLMConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    version: Literal[2]
    default: str = Field(min_length=1)
    models: Mapping[str, ModelFacts] = Field(min_length=1)
    offerings: tuple[Offering, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def offerings_are_consistent(self) -> Self:
        ids = [offering.id for offering in self.offerings]
        if len(ids) != len(set(ids)):
            raise ValueError("LLM offering ids must be unique.")

        for offering in self.offerings:
            if offering.model not in self.models:
                raise ValueError(
                    f"Offering '{offering.id}' refers to unknown model "
                    f"'{offering.model}'."
                )

        default = next(
            (offering for offering in self.offerings if offering.id == self.default),
            None,
        )
        if default is None:
            raise ValueError(f"Default model '{self.default}' is not configured.")
        if not default.enabled:
            raise ValueError(f"Default model '{self.default}' must be enabled.")
        return self

    def offerings_with_model_facts(self) -> tuple[LLMModelInfo, ...]:
        return tuple(
            _with_model_facts(offering, self.models[offering.model])
            for offering in self.offerings
        )


class LLMRegistry:
    def __init__(
        self,
        config: LLMConfig,
        *,
        providers_with_credentials: frozenset[LLMProvider],
    ) -> None:
        models = config.offerings_with_model_facts()
        self._models = _available(models, providers_with_credentials)
        self._default = _default_with_credentials(
            models, config.default, providers_with_credentials
        )

    @property
    def default_model(self) -> LLMModelInfo:
        return self._default

    @property
    def available_models(self) -> Sequence[LLMModelInfo]:
        return tuple(self._models.values())

    def get(self, model_id: str) -> LLMModelInfo:
        model = self._models.get(model_id)
        if model is not None:
            return model
        supported_models = ", ".join(self._models)
        msg = (
            f"Unsupported LLM model '{model_id}'. Supported models: {supported_models}."
        )
        raise ValueError(msg)


def _available(
    models: Sequence[LLMModelInfo],
    providers_with_credentials: frozenset[LLMProvider],
) -> dict[str, LLMModelInfo]:
    return {
        model.id: model
        for model in models
        if model.enabled and model.provider in providers_with_credentials
    }


def _default_with_credentials(
    models: Sequence[LLMModelInfo],
    default_id: str,
    providers_with_credentials: frozenset[LLMProvider],
) -> LLMModelInfo:
    default = next(model for model in models if model.id == default_id)
    if default.provider not in providers_with_credentials:
        raise ValueError(
            f"Default model '{default.id}' needs provider "
            f"'{default.provider}', which has no credentials configured."
        )
    return default


def _with_model_facts(offering: Offering, facts: ModelFacts) -> LLMModelInfo:
    return LLMModelInfo(
        id=offering.id,
        provider_model=offering.model,
        provider=offering.provider,
        enabled=offering.enabled,
        presentation=ModelPresentation(
            label=offering.label,
            profile=offering.profile,
        ),
        capabilities=ModelCapabilities(
            temperature=facts.temperature,
            reasoning_effort=facts.reasoning_effort.supported,
        ),
        defaults=ModelDefaults(reasoning_effort=facts.reasoning_effort.default),
        input_token_limit=facts.input_token_limit,
    )
