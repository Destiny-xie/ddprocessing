/**
 * 会话 Artifact 代理 API
 *
 * DeerFlow 产物路径须经平台代理读取；content 接口返回原始文件，不走 JSON envelope。
 * Workbench action-click 约定：artifact:preview:{path} / artifact:download:{path}
 *
 * @see backend/frontend-integration-guide.md §11
 */
import type { ConversationArtifact } from "@/types/artifact";
import { ApiError } from "@/types/api";
import { request, requestRaw } from "@/utils/request";

function buildArtifactContentUrl(conversationId: string, path: string, download = false) {
  const params = new URLSearchParams({
    conversation_id: conversationId,
    path,
  });
  if (download) params.set("download", "true");
  return `/portal/conversation/artifact/content?${params.toString()}`;
}

export async function fetchArtifactListApi(conversationId: string) {
  return request<ConversationArtifact[]>(
    `/portal/conversation/artifact/list?conversation_id=${conversationId}`,
    { method: "GET" }
  );
}

export function artifactExtension(filename: string) {
  const dot = filename.lastIndexOf(".");
  return dot >= 0 ? filename.slice(dot + 1).toLowerCase() : "";
}

export function isTextArtifact(filename: string) {
  return /\.(txt|csv|json|md|log)$/i.test(filename);
}

export function isImageArtifact(filename: string) {
  return /\.(png|jpg|jpeg|gif|webp)$/i.test(filename);
}

export function downloadArtifactUrl(url: string, filename: string) {
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  anchor.click();
}

/** 预览/下载原始内容，响应非 envelope */
export async function fetchArtifactContentRaw(
  conversationId: string,
  path: string,
  download = false
) {
  const response = await requestRaw(buildArtifactContentUrl(conversationId, path, download), {
    method: "GET",
  });

  if (!response.ok) {
    const requestId = response.headers.get("X-Request-ID") ?? undefined;
    try {
      const envelope = (await response.json()) as { message?: string; code?: number };
      throw new ApiError(
        envelope.message ?? "文件读取失败",
        envelope.code ?? response.status,
        requestId
      );
    } catch (error) {
      if (error instanceof ApiError) throw error;
      throw new ApiError("文件读取失败", response.status, requestId);
    }
  }

  return response;
}

export function filenameFromArtifactPath(path: string) {
  const parts = path.split("/");
  return parts[parts.length - 1] || path;
}

/** 禁止内嵌 html/svg，避免 XSS */
export function isSafeInlinePreview(path: string, contentType: string) {
  const lower = path.toLowerCase();
  if (/\.(html|svg|htm)$/i.test(lower)) return false;
  return (
    contentType.includes("text/") ||
    contentType.includes("application/json") ||
    /\.(txt|csv|json|log|md)$/i.test(lower)
  );
}

export async function downloadArtifactBlob(conversationId: string, path: string) {
  const response = await fetchArtifactContentRaw(conversationId, path, true);
  const blob = await response.blob();
  const filename = filenameFromArtifactPath(path);
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}
