export type FileScope =
  | "project"
  | "conversation_upload"
  | "message_attachment"
  | "conversation_output";

/** FileRead — 文件元数据 */
export interface StoredFile {
  id: string;
  bucket: string;
  object_key: string;
  original_name: string;
  content_type: string | null;
  size_bytes: number | null;
  sha256: string | null;
  project_id: string | null;
  conversation_id: string | null;
  message_id: string | null;
  file_scope: FileScope;
  status: string;
  deerflow_filename: string | null;
  deerflow_virtual_path: string | null;
  deerflow_artifact_url: string | null;
  deerflow_markdown_virtual_path: string | null;
  deerflow_markdown_artifact_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface CreateUploadUrlPayload {
  original_name: string;
  file_scope: FileScope;
  project_id?: string | null;
  conversation_id?: string;
  message_id?: string;
  content_type?: string;
  size_bytes?: number;
  sha256?: string;
}

export interface CreateUploadUrlResult {
  file: StoredFile;
  upload_url: string;
  expires_in_seconds: number;
  method: string;
  headers: Record<string, string>;
}

export interface ConfirmUploadPayload {
  file_id: string;
  size_bytes?: number;
  sha256?: string;
  content_type?: string;
}
