export type Upload = {
  file: string;
};

export type UploadForm = {
  file: globalThis.Blob;
};

export type UploadedImageAttachmentResponse = {
  contentType: string;
  fileName: string;
  id: string;
  sizeBytes: number;
  storageKey: string;
  url?: string | null;
};
