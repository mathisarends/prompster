from typing import Annotated

from fastapi import File, UploadFile, status
from fastapi_canon import APIRouter, Inject

from backend.features.session.application import (
    ImageUpload,
    StashImage,
)
from backend.features.session.presentation.attachments.mapper import (
    to_uploaded_image_response,
)
from backend.features.session.presentation.attachments.schema import (
    UploadedImageAttachmentResponse,
)
from backend.features.session.presentation.errors import (
    INVALID_IMAGE_ATTACHMENT_ERROR,
)
from backend.shared.authentication import AuthenticatedUser

image_attachment_router = APIRouter(
    prefix="/image-attachments",
    tags=["image-attachments"],
)


@image_attachment_router.post(
    "",
    response_model=UploadedImageAttachmentResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="upload_image_attachment",
    raises=(INVALID_IMAGE_ATTACHMENT_ERROR,),
)
async def upload_image_attachment(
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
