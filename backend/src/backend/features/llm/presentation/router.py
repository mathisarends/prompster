from fastapi_canon import Inject, Router

from backend.features.llm.domain import LLMRegistry
from backend.features.llm.presentation.mapper import to_llm_options_response
from backend.features.llm.presentation.schemas import (
    LLMOptionsResponse,
)

router = Router(
    namespace="llm",
    prefix="/llm-options",
    tags=["llm-options"],
)


@router.get("")
async def list_options(
    registry: Inject[LLMRegistry],
) -> LLMOptionsResponse:
    return to_llm_options_response(registry)
