import { Resource } from "../context.ts";
import type { HttpOptions } from "../transport/http.ts";
import type { UploadForm, UploadedImageAttachmentResponse } from "./models.ts";
import { withUploadErrors } from "./errors.ts";

export class ImageAttachmentsClient extends Resource {
  /**
   * Upload
   *
   * HTTP POST /api/v1/image-attachments
   */
  readonly upload = withUploadErrors((
    input: { body: UploadForm },
    options?: HttpOptions,
  ): Promise<UploadedImageAttachmentResponse> => {
    return Resource.context(this).http.post("/api/v1/image-attachments", {
      ...options,
      operation: "image_attachments.upload",
      responses: { "201": ["application/json"] },
      body: input.body,
      contentType: "multipart/form-data",
    });
  });
}
