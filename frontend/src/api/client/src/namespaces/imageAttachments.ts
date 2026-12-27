import { Resource } from "../context.js";
import { operations } from "../problems.js";
import type * as M from "../models.js";
import type { HttpOptions } from "../runtime/http.js";

export class ImageAttachmentsApi extends Resource {
  /**
   * Upload
   *
   * HTTP POST /api/v1/image-attachments
   */
  readonly upload = Object.assign((
    input: { body: M.UploadForm },
    options?: HttpOptions,
  ): Promise<M.UploadedImageAttachmentResponse> => {
    return Resource.context(this).http.post("/api/v1/image-attachments", {
      ...options,
      operation: "image_attachments.upload",
      responses: { "201": ["application/json"] },
      body: input.body,
      contentType: "multipart/form-data",
    });
  }, { problemFrom: operations.ImageAttachmentsUploadProblem });
}
