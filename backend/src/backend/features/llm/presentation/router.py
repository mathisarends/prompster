from fastapi import status
from fastapi_canon import APIRouter, Inject

from backend.features.llm.domain import LLMRegistry
from backend.features.llm.presentation.mapper import to_llm_options_response
from backend.features.llm.presentation.schema import (
    LLMOptionsResponse,
)

router = APIRouter(
    prefix="/llm-options",
    tags=["llm-options"],
)


@router.get(
    "",
    response_model=LLMOptionsResponse,
    status_code=status.HTTP_200_OK,
    operation_id="list_llm_options",
)
async def list_llm_options(
    registry: Inject[LLMRegistry],
) -> LLMOptionsResponse:
    return to_llm_options_response(registry)
