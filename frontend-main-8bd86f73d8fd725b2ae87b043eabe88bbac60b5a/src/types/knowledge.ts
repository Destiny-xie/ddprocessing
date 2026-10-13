/** 个人 / 全局知识库相关类型，契约见 backend/knowledge-base-api.md */

export type KnowledgeBaseScope = "personal" | "global";
export type KnowledgeBaseStatus = "active" | "archived";

export type KnowledgeFileType = "pdf" | "docx" | "xlsx" | "image";

export type KnowledgeDocumentStatus = "active" | "archived";

export type KnowledgeVersionStatus =
  | "pending_upload"
  | "uploaded"
  | "parsing"
  | "normalizing"
  | "tree_built"
  | "chunked"
  | "ready"
  | "failed";

export type KnowledgeIngestionJobStatus =
  | "queued"
  | "parsing"
  | "normalizing"
  | "tree_building"
  | "chunking"
  | "embedding"
  | "indexing"
  | "verifying"
  | "ready"
  | "failed"
  | "cancelled";

export type KnowledgeImportMode = "link" | "fork";

export type KnowledgeSourceType = "text" | "table" | "image";

export type KnowledgeTreeNodeType = "document" | "section" | "leaf";

export interface KnowledgeBase {
  id: string;
  owner_user_id: string;
  name: string;
  description: string | null;
  scope: KnowledgeBaseScope;
  status: KnowledgeBaseStatus;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeFolder {
  id: string;
  knowledge_base_id: string;
  parent_folder_id: string | null;
  name: string;
  sort_order: number;
  status: KnowledgeBaseStatus;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeDocument {
  id: string;
  knowledge_base_id: string;
  folder_id: string | null;
  owner_user_id: string;
  name: string;
  file_type: KnowledgeFileType;
  active_version_id: string | null;
  status: KnowledgeDocumentStatus;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

/** 列表项附带的摄取摘要（GET /knowledge-document/list） */
export interface KnowledgeDocumentIngestionSummary {
  status: KnowledgeIngestionJobStatus;
  stage: string | null;
  progress: number;
  error_code: string | null;
  error_message: string | null;
}

/** KnowledgeDocumentListItemRead */
export interface KnowledgeDocumentListItem extends KnowledgeDocument {
  ingestion: KnowledgeDocumentIngestionSummary | null;
}

export interface KnowledgeDocumentVersion {
  id: string;
  document_id: string;
  version: number;
  bucket: string;
  object_key: string;
  original_name: string;
  content_type: string;
  size_bytes: number;
  sha256: string;
  file_type: KnowledgeFileType;
  status: KnowledgeVersionStatus;
  parser_version: string | null;
  tree_builder_version: string | null;
  chunker_version: string | null;
  embedding_model_version: string | null;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeIngestionJob {
  id: string;
  document_id: string;
  document_version_id: string;
  status: KnowledgeIngestionJobStatus;
  stage: string | null;
  progress: number;
  attempt_count: number;
  max_retries: number;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeUploadUrlResult {
  document: KnowledgeDocument;
  version: KnowledgeDocumentVersion;
  upload_url: string;
  expires_in_seconds: number;
  method?: "PUT" | string;
  headers?: Record<string, string>;
}

export interface KnowledgeDocumentDetail {
  document: KnowledgeDocument;
  active_version: KnowledgeDocumentVersion | null;
}

export interface KnowledgeDocumentStatusResult {
  document: KnowledgeDocument;
  active_version: KnowledgeDocumentVersion | null;
  job: KnowledgeIngestionJob | null;
}

export interface KnowledgeTreeNode {
  id: string;
  parent_id: string | null;
  node_type: KnowledgeTreeNodeType;
  title: string;
  level: number;
  sort_order: number;
  page_start: number | null;
  page_end: number | null;
  sheet_name: string | null;
  row_start: number | null;
  row_end: number | null;
  summary: string | null;
  element_count: number;
}

export interface KnowledgeDocumentTree {
  document: KnowledgeDocument;
  nodes: KnowledgeTreeNode[];
}

export interface KnowledgeGlobalDocument {
  id: string;
  knowledge_base_id: string;
  knowledge_base_name: string;
  owner_user_id: string;
  name: string;
  file_type: KnowledgeFileType;
  active_version_id: string;
  status: KnowledgeDocumentStatus;
  created_at: string;
}

export interface KnowledgeImportResult {
  import_id: string | null;
  mode: KnowledgeImportMode;
  document_id: string | null;
  already_imported: boolean;
}

export interface KnowledgeImport {
  id: string;
  user_id: string;
  personal_kb_id: string;
  source_document_id: string;
  source_kb_id: string;
  import_mode: KnowledgeImportMode;
  created_at: string;
}

export interface KnowledgeQueryEvidence {
  document_id: string;
  document_name: string;
  heading_path: string;
  source_type: KnowledgeSourceType;
  page_start: number | null;
  page_end: number | null;
  sheet_name: string | null;
  row_start: number | null;
  row_end: number | null;
  snippet: string;
  score: number;
}

export interface KnowledgeQueryTraceStep {
  document_id: string;
  path: string[][];
}

export interface KnowledgeSearchResult {
  query: string;
  evidence: KnowledgeQueryEvidence[];
  trace?: KnowledgeQueryTraceStep[];
}

export interface KnowledgeAnswerResult {
  query: string;
  answer: string;
  citations: KnowledgeQueryEvidence[];
  trace?: KnowledgeQueryTraceStep[];
}

export interface CreateKnowledgeBasePayload {
  name: string;
  description?: string;
  scope?: KnowledgeBaseScope;
}

export interface UpdateKnowledgeBasePayload {
  knowledge_base_id: string;
  name?: string;
  description?: string;
}

export interface CreateUploadUrlPayload {
  knowledge_base_id: string;
  folder_id?: string | null;
  original_name: string;
  content_type?: string | null;
  size_bytes?: number | null;
}

export interface ConfirmUploadPayload {
  document_id: string;
  sha256?: string | null;
  size_bytes?: number | null;
  content_type?: string | null;
}

export interface KnowledgeAnswerPayload {
  knowledge_base_ids: string[];
  query: string;
  top_k?: number;
}

export interface KnowledgeFeedbackPayload {
  query: string;
  answer: string;
  feedback: "good" | "bad";
  detail?: string;
  evidence_count?: number;
}

/** 超管治理：metrics / scan（以 OpenAPI / 联调环境实际返回为准） */
export interface KnowledgeAdminMetrics {
  knowledge_base_count: number;
  document_count: number;
  version_count: number;
  version_status_counts: Record<string, number>;
  job_status_counts: Record<string, number>;
  indexed_chunk_count: number;
  unindexed_chunk_count: number;
}

export interface KnowledgeAdminScan {
  unindexed_ready_versions: string[];
  stale_job_count: number;
  dangling_active_versions: string[];
  failed_job_count: number;
}
