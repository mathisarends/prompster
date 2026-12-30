from typing import Annotated

from canon import Feature, contract, inject
from canon.integrations import http
from fastapi import status
from pydantic import WithJsonSchema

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
from backend.presentation import api_v1
from backend.presentation.authentication import Authentication
from backend.shared.authentication import AuthenticatedUser


class ImageAttachments(Feature, requires=Authentication.signed_in):
    current_user = inject(AuthenticatedUser)

    @api_v1.post("/image-attachments", status_code=status.HTTP_201_CREATED)
    @contract(raises=[INVALID_IMAGE_ATTACHMENT_ERROR])
    async def upload(
        self,
        file: Annotated[
            http.Upload, WithJsonSchema({"type": "string", "format": "binary"})
        ],
        *,
        stash_image: StashImage = inject(),
    ) -> UploadedImageAttachmentResponse:
        content = await file.read()
        image = await stash_image(
            user_id=self.current_user.id,
            image=ImageUpload(
                file_name=file.filename or "attachment",
                content_type=file.content_type or "application/octet-stream",
                content=content,
            ),
        )
        return to_uploaded_image_response(image)
