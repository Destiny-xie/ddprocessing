export interface ArtifactListResult {
  items: string[];
}

/** GET /portal/conversation/artifact/list 单条记录 */
export interface ConversationArtifact {
  filename: string;
  url: string;
}

/** GET /portal/conversation/upload/list 单条记录 */
export interface ConversationUploadFile {
  filename: string;
  size: number;
  extension: string | null;
  modified: number | null;
  virtual_path: string | null;
  artifact_url: string | null;
}

/** Artifact 预览/下载用的 path 参数（优先 virtual_path） */
export function conversationUploadArtifactPath(file: ConversationUploadFile): string | null {
  return file.virtual_path;
}
