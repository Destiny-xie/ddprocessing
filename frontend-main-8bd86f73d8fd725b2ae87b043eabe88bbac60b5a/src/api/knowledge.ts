/**
 * 个人知识库 API
 *
 * @see backend/knowledge-base-api.md
 */
import type { PaginatedListResponse } from "@/types/api";
import type {
  ConfirmUploadPayload,
  CreateKnowledgeBasePayload,
  CreateUploadUrlPayload,
  KnowledgeAnswerPayload,
  KnowledgeAnswerResult,
  KnowledgeBase,
  KnowledgeDocument,
  KnowledgeDocumentDetail,
  KnowledgeDocumentListItem,
  KnowledgeDocumentStatusResult,
  KnowledgeDocumentTree,
  KnowledgeFeedbackPayload,
  KnowledgeFolder,
  KnowledgeGlobalDocument,
  KnowledgeImport,
  KnowledgeImportMode,
  KnowledgeImportResult,
  KnowledgeIngestionJob,
  KnowledgeSearchResult,
  KnowledgeUploadUrlResult,
  UpdateKnowledgeBasePayload,
} from "@/types/knowledge";
import { request } from "@/utils/request";

// ── 知识库 ──────────────────────────────────────────────────

export function fetchKnowledgeBaseListApi(params?: {
  include_archived?: boolean;
  pageNumber?: number;
  pageSize?: number;
}) {
  return request<PaginatedListResponse<KnowledgeBase>>("/portal/knowledge-base/list", {
    method: "GET",
    params,
  });
}

export function fetchKnowledgeBaseDetailApi(knowledgeBaseId: string) {
  return request<KnowledgeBase>("/portal/knowledge-base/detail", {
    method: "GET",
    params: { knowledge_base_id: knowledgeBaseId },
  });
}

export function createKnowledgeBaseApi(payload: CreateKnowledgeBasePayload) {
  return request<KnowledgeBase>("/portal/knowledge-base/create", {
    method: "POST",
    body: payload,
  });
}

export function updateKnowledgeBaseApi(payload: UpdateKnowledgeBasePayload) {
  return request<KnowledgeBase>("/portal/knowledge-base/update", {
    method: "POST",
    body: payload,
  });
}

// ── 目录 ────────────────────────────────────────────────────

export function fetchKnowledgeFolderListApi(params: {
  knowledge_base_id: string;
  parent_folder_id?: string | null;
  recursive?: boolean;
  include_archived?: boolean;
}) {
  return request<PaginatedListResponse<KnowledgeFolder>>("/portal/knowledge-folder/list", {
    method: "GET",
    params: {
      knowledge_base_id: params.knowledge_base_id,
      parent_folder_id: params.parent_folder_id,
      recursive: params.recursive,
      include_archived: params.include_archived,
    },
  }).then((data) => data.infoLists);
}

export function createKnowledgeFolderApi(payload: {
  knowledge_base_id: string;
  parent_folder_id?: string | null;
  name: string;
  sort_order?: number;
}) {
  return request<KnowledgeFolder>("/portal/knowledge-folder/create", {
    method: "POST",
    body: payload,
  });
}

export function updateKnowledgeFolderApi(payload: {
  folder_id: string;
  parent_folder_id?: string | null;
  name?: string;
  sort_order?: number;
}) {
  return request<KnowledgeFolder>("/portal/knowledge-folder/update", {
    method: "POST",
    body: payload,
  });
}

export function deleteKnowledgeFolderApi(folderId: string) {
  return request<{ status: string }>("/portal/knowledge-folder/delete", {
    method: "POST",
    body: { folder_id: folderId },
  });
}

// ── 文档 ────────────────────────────────────────────────────

export function createKnowledgeUploadUrlApi(payload: CreateUploadUrlPayload) {
  return request<KnowledgeUploadUrlResult>("/portal/knowledge-document/create-upload-url", {
    method: "POST",
    body: payload,
  });
}

export function confirmKnowledgeUploadApi(payload: ConfirmUploadPayload) {
  return request<KnowledgeDocument>("/portal/knowledge-document/confirm-upload", {
    method: "POST",
    body: payload,
  });
}

/** 直传对象存储：PUT 到 presigned URL，不走平台 envelope */
export async function putKnowledgeFileToUploadUrl(
  uploadUrl: string,
  file: File,
  headers: Record<string, string>
) {
  const response = await fetch(uploadUrl, {
    method: "PUT",
    headers,
    body: file,
  });
  if (!response.ok) {
    throw new Error(`文件上传失败（${response.status}）`);
  }
}

export function fetchKnowledgeDocumentListApi(params: {
  knowledge_base_id: string;
  folder_id?: string | null;
  recursive?: boolean;
  include_archived?: boolean;
  pageNumber?: number;
  pageSize?: number;
}) {
  // folder_id / parent 为 null 时由 request 省略 query，勿传空串（后端按 UUID 校验）
  return request<PaginatedListResponse<KnowledgeDocumentListItem>>(
    "/portal/knowledge-document/list",
    {
      method: "GET",
      params,
    }
  );
}

export function fetchKnowledgeDocumentDetailApi(documentId: string) {
  return request<KnowledgeDocumentDetail>("/portal/knowledge-document/detail", {
    method: "GET",
    params: { document_id: documentId },
  });
}

export function fetchKnowledgeDocumentStatusApi(documentId: string) {
  return request<KnowledgeDocumentStatusResult>("/portal/knowledge-document/status", {
    method: "GET",
    params: { document_id: documentId },
  });
}

export function fetchKnowledgeDocumentTreeApi(documentId: string) {
  return request<KnowledgeDocumentTree>("/portal/knowledge-document/tree", {
    method: "GET",
    params: { document_id: documentId },
  });
}

export function reprocessKnowledgeDocumentApi(documentId: string) {
  return request<KnowledgeIngestionJob>("/portal/knowledge-document/reprocess", {
    method: "POST",
    body: { document_id: documentId },
  });
}

export function deleteKnowledgeDocumentApi(documentId: string) {
  return request<{ status: string }>("/portal/knowledge-document/delete", {
    method: "POST",
    body: { document_id: documentId },
  });
}

// ── 全局库（用户侧）────────────────────────────────────────

export function fetchKnowledgeGlobalDocumentListApi(params?: {
  pageNumber?: number;
  pageSize?: number;
}) {
  return request<PaginatedListResponse<KnowledgeGlobalDocument>>(
    "/portal/knowledge-global/document/list",
    { method: "GET", params }
  );
}

export function importKnowledgeGlobalDocumentApi(payload: {
  personal_kb_id: string;
  source_document_id: string;
  mode: KnowledgeImportMode;
}) {
  return request<KnowledgeImportResult>("/portal/knowledge-global/import", {
    method: "POST",
    body: payload,
  });
}

export function unimportKnowledgeGlobalDocumentApi(payload: {
  personal_kb_id: string;
  source_document_id: string;
}) {
  return request<{ status: string }>("/portal/knowledge-global/unimport", {
    method: "POST",
    body: payload,
  });
}

export function fetchKnowledgeImportListApi(params?: {
  personal_kb_id?: string;
  pageNumber?: number;
  pageSize?: number;
}) {
  return request<PaginatedListResponse<KnowledgeImport>>("/portal/knowledge-global/import/list", {
    method: "GET",
    params,
  });
}

// ── 检索与问答 ──────────────────────────────────────────────

export function searchKnowledgeApi(payload: KnowledgeAnswerPayload) {
  return request<KnowledgeSearchResult>("/portal/knowledge-query/search", {
    method: "POST",
    body: payload,
  });
}

export function answerKnowledgeApi(payload: KnowledgeAnswerPayload) {
  return request<KnowledgeAnswerResult>("/portal/knowledge-query/answer", {
    method: "POST",
    body: payload,
  });
}

export function feedbackKnowledgeApi(payload: KnowledgeFeedbackPayload) {
  return request<{ status: string }>("/portal/knowledge-query/feedback", {
    method: "POST",
    body: payload,
  });
}
