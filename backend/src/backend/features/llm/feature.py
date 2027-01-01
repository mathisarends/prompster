from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi_canon import Feature, Inject

from backend.features.llm.domain import LLMRegistry
from backend.features.llm.infrastructure import LLMFeatureProvider
from backend.features.llm.presentation import router

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def _start_only_with_a_usable_model_catalogue(
    registry: Inject[LLMRegistry],
) -> AsyncGenerator[None]:
    models = [model.id for model in registry.available_models]
    logger.info(
        "llm.catalogue_loaded",
        default=registry.default_model.id,
        models=models,
    )
    yield


feature = Feature(
    name="llm",
    routers=[router],
    providers=[LLMFeatureProvider],
    lifespan=_start_only_with_a_usable_model_catalogue,
)
