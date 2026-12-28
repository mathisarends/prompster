import {
  forOperation,
  isAuthenticationRequiredProblem,
  isInvalidImageAttachmentProblem,
} from "../problems.ts";
import type {
  AuthenticationRequiredProblem,
  InvalidImageAttachmentProblem,
} from "../models.ts";

export type UploadProblem = AuthenticationRequiredProblem | InvalidImageAttachmentProblem;
export const withUploadErrors = forOperation<UploadProblem>(isAuthenticationRequiredProblem, isInvalidImageAttachmentProblem);
