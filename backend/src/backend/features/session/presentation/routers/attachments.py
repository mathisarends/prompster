from typing import Annotated

from fastapi import File, UploadFile, status
from fastapi_canon import Inject, Router

from backend.features.session.application import (
    ImageUpload,
    StashImage,
)
from backend.features.session.presentation.errors import (
    INVALID_IMAGE_ATTACHMENT_ERROR,
)
from backend.features.session.presentation.mappers.attachments import (
    to_uploaded_image_response,
)
from backend.features.session.presentation.schemas.attachments import (
    UploadedImageAttachmentResponse,
)
from backend.shared.authentication import AuthenticatedUser

router = Router(
    namespace="image_attachments",
    prefix="/image-attachments",
    tags=["image-attachments"],
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    raises=[INVALID_IMAGE_ATTACHMENT_ERROR],
)
async def upload(
    current_user: Inject[AuthenticatedUser],
    stash_image: Inject[StashImage],
    file: Annotated[UploadFile, File()],
) -> UploadedImageAttachmentResponse:
    content = await file.read()
    image = await stash_image(
        user_id=current_user.id,
        image=ImageUpload(
            file_name=file.filename or "attachment",
            content_type=file.content_type or "application/octet-stream",
            content=content,
        ),
    )
    return to_uploaded_image_response(image)
