from pathlib import Path

import structlog
import yaml

from backend.features.llm.domain import LLMConfig, LLMProvider, LLMRegistry

logger = structlog.get_logger(__name__)


def load_llm_registry(
    path: Path,
    *,
    providers_with_credentials: frozenset[LLMProvider],
) -> LLMRegistry:
    with path.open(encoding="utf-8") as config_file:
        raw_config = yaml.safe_load(config_file)
    config = LLMConfig.model_validate(raw_config)
    registry = LLMRegistry(
        config, providers_with_credentials=providers_with_credentials
    )

    hidden = [
        offering.id
        for offering in config.offerings
        if offering.enabled and offering.provider not in providers_with_credentials
    ]
    if hidden:
        logger.warning("llm.models_hidden_without_credentials", models=hidden)
    return registry
