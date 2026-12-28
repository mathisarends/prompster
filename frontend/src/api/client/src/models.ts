export type AuthenticationRequiredProblem = {
  code: "authentication_required";
  detail?: string;
  instance?: string;
  status: 401;
  title: string;
  type: "https://api.prompster.dev/problems/authentication_required";
  [key: string]: unknown;
};

export type InternalServerProblem = {
  code: "internal_error";
  detail?: string;
  instance?: string;
  status: 500;
  title: string;
  type: "https://api.prompster.dev/problems/internal_error";
  [key: string]: unknown;
};

export type InvalidImageAttachmentProblem = {
  code: "invalid_image_attachment";
  detail?: string;
  instance?: string;
  status: 400;
  title: string;
  type: "https://api.prompster.dev/problems/invalid_image_attachment";
  [key: string]: unknown;
};

export type InvalidImageAttachmentProblemEmbedded = globalThis.Pick<InvalidImageAttachmentProblem, "code" | "detail" | "instance" | "title" | "type"> & {status?: never; [key: string]: unknown};

export type RequestValidationProblem = {
  code: "validation_error";
  detail?: string;
  instance?: string;
  issues: ({
    code: string;
    message: string;
    path: (string | number)[];
  })[];
  status: 422;
  title: string;
  type: "https://api.prompster.dev/problems/validation_error";
  [key: string]: unknown;
};

export type SessionInvalidProblem = {
  code: "session_invalid";
  detail?: string;
  instance?: string;
  status: 401;
  title: string;
  type: "https://api.prompster.dev/problems/session_invalid";
  [key: string]: unknown;
};
