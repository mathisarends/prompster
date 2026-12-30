from canon import Feature, inject, public

from backend.features.llm.domain import LLMRegistry
from backend.features.llm.presentation.mapper import to_llm_options_response
from backend.features.llm.presentation.schema import (
    LLMOptionsResponse,
)
from backend.presentation import api_v1


class LLMOptions(Feature, name="llm", requires=public):
    @api_v1.get("/llm-options")
    async def list_options(
        self, registry: LLMRegistry = inject()
    ) -> LLMOptionsResponse:
        return to_llm_options_response(registry)
