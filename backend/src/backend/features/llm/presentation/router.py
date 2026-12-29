from canon import Feature, inject, public
from canon.integrations import http

from backend.features.llm.domain import LLMRegistry
from backend.features.llm.presentation.mapper import to_llm_options_response
from backend.features.llm.presentation.schema import (
    LLMOptionsResponse,
)


class LLMOptions(Feature, name="llm", requires=public):
    @http.get("/api/v1/llm-options")
    async def list_options(
        self, registry: LLMRegistry = inject()
    ) -> LLMOptionsResponse:
        return to_llm_options_response(registry)
