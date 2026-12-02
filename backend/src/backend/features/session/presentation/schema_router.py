from fastapi import status
from fastapi_canon import APIRouter

from backend.features.auth.presentation.authentication import AUTHENTICATED
from backend.features.session.presentation.schemas import EntryKindSchema

session_schema_router = APIRouter(
    prefix="/sessions",
    tags=["session_schemas"],
    policy=AUTHENTICATED,
)


@session_schema_router.get(
    "/entries/kind/schema",
    response_model=EntryKindSchema,
    status_code=status.HTTP_200_OK,
    operation_id="get_session_entry_kind_schema",
)
async def get_session_entry_kind_schema() -> EntryKindSchema:
    return EntryKindSchema("user_message")
