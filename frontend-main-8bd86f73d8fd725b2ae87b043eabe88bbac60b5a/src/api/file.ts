/**
 * Portal 文件存储 API
 *
 * 航磁上传三步：create-upload-url → PUT 对象存储 → confirm-upload。
 * 会话内上传须 file_scope=conversation_upload，后端会触发数据体检确认卡。
 *
 * @see backend/frontend-integration-guide.md §5
 */
import type { PaginatedListResponse } from "@/types/api";
import type {
  ConfirmUploadPayload,
  CreateUploadUrlPayload,
  CreateUploadUrlResult,
  StoredFile,
} from "@/types/file";
import { request } from "@/utils/request";

export function createUploadUrlApi(payload: CreateUploadUrlPayload, signal?: AbortSignal) {
  return request<CreateUploadUrlResult>("/portal/file/create-upload-url", {
    method: "POST",
    body: payload,
    signal,
  });
}

export function confirmUploadApi(payload: ConfirmUploadPayload, signal?: AbortSignal) {
  return request<StoredFile>("/portal/file/confirm-upload", {
    method: "POST",
    body: payload,
    signal,
  });
}

/** 会话级文件列表 */
export async function fetchFileListApi(conversationId: string) {
  const data = await request<PaginatedListResponse<StoredFile>>(
    `/portal/file/list?conversation_id=${conversationId}`,
    { method: "GET" }
  );
  return data.infoLists;
}

export function fetchFileDetailApi(fileId: string) {
  return request<StoredFile>(`/portal/file/detail?file_id=${fileId}`, { method: "GET" });
}

export function createFileDownloadUrlApi(fileId: string) {
  return request<{ download_url: string; expires_in_seconds: number }>(
    "/portal/file/create-download-url",
    { method: "POST", body: { file_id: fileId } }
  );
}

export async function downloadStoredFile(fileId: string) {
  const { download_url } = await createFileDownloadUrlApi(fileId);
  const anchor = document.createElement("a");
  anchor.href = download_url;
  anchor.target = "_blank";
  anchor.rel = "noopener";
  anchor.click();
}

/** 第二步直传 MinIO，不携带平台 Bearer */
export async function uploadFileToStorage(options: {
  uploadUrl: string;
  method: string;
  headers: Record<string, string>;
  file: File;
  signal?: AbortSignal;
}) {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", options.file.type || "application/octet-stream");
  }

  const response = await fetch(options.uploadUrl, {
    method: options.method || "PUT",
    headers,
    body: options.file,
    signal: options.signal,
  });

  if (!response.ok) {
    throw new Error(`文件上传失败（${response.status}）`);
  }
}
