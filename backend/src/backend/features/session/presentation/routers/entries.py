from fastapi_canon import Router

from backend.features.session.presentation.schemas.session import (
    EntryKindSchema,
)

router = Router(
    namespace="session",
    prefix="/sessions",
    tags=["session_schemas"],
)


@router.get("/entries/kind/schema")
async def get_entry_kind_schema() -> EntryKindSchema:
    return EntryKindSchema("user_message")
