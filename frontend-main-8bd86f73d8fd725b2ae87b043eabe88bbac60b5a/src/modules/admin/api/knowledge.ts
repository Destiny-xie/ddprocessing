/**
 * 知识库超管治理 API（需 super_admin）
 *
 * @see backend/knowledge-base-api.md §6
 */
import type {
  ConfirmUploadPayload,
  CreateKnowledgeBasePayload,
  CreateUploadUrlPayload,
  KnowledgeAdminMetrics,
  KnowledgeAdminScan,
  KnowledgeBase,
  KnowledgeDocument,
  KnowledgeUploadUrlResult,
} from "@/types/knowledge";
import { request } from "@/utils/request";

export function fetchKnowledgeAdminMetricsApi() {
  return request<KnowledgeAdminMetrics>("/portal/knowledge-admin/metrics", { method: "GET" });
}

export function fetchKnowledgeAdminScanApi() {
  return request<KnowledgeAdminScan>("/portal/knowledge-admin/scan", { method: "GET" });
}

export function reindexKnowledgeAdminApi(versionId: string) {
  return request<Record<string, unknown>>("/portal/knowledge-admin/reindex", {
    method: "POST",
    body: { version_id: versionId },
  });
}

export function purgeKnowledgeAdminJobsApi() {
  return request<{ status: string; purged_jobs: number }>("/portal/knowledge-admin/purge-jobs", {
    method: "POST",
    body: {},
  });
}

export function createKnowledgeAdminGlobalBaseApi(
  payload: Omit<CreateKnowledgeBasePayload, "scope"> & { scope?: "global" }
) {
  return request<KnowledgeBase>("/portal/knowledge-admin/global-base/create", {
    method: "POST",
    body: { ...payload, scope: "global" },
  });
}

export function createKnowledgeAdminGlobalUploadUrlApi(payload: CreateUploadUrlPayload) {
  return request<KnowledgeUploadUrlResult>(
    "/portal/knowledge-admin/global-document/create-upload-url",
    {
      method: "POST",
      body: payload,
    }
  );
}

export function confirmKnowledgeAdminGlobalUploadApi(payload: ConfirmUploadPayload) {
  return request<KnowledgeDocument>("/portal/knowledge-admin/global-document/confirm-upload", {
    method: "POST",
    body: payload,
  });
}

export function reprocessKnowledgeAdminGlobalDocumentApi(documentId: string) {
  return request<KnowledgeDocument>("/portal/knowledge-admin/global-document/reprocess", {
    method: "POST",
    body: { document_id: documentId },
  });
}

export function deleteKnowledgeAdminGlobalDocumentApi(documentId: string) {
  return request<Record<string, string>>("/portal/knowledge-admin/global-document/delete", {
    method: "POST",
    body: { document_id: documentId },
  });
}
