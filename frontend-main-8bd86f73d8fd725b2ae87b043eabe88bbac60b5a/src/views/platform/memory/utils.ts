/**
 * 记忆接口错误提示解析
 *
 * 当前后端业务错误均返回 HTTP 500，仅能依据 message 文本分支。
 * @see backend/user-memory-frontend-integration.md §7
 */
import { ApiError } from "@/types/api";

export function isMemoryDisabledError(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  const msg = error.message.toLowerCase();
  return (
    msg.includes("platform_memory_disabled") || (msg.includes("memory") && msg.includes("disabled"))
  );
}

export function isMemoryVersionConflict(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  const msg = error.message.toLowerCase();
  return (
    msg.includes("memory_version_conflict") ||
    msg.includes("updated by another session") ||
    msg.includes("version conflict")
  );
}

export function isMemoryContentTooLarge(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  const msg = error.message.toLowerCase();
  return (
    msg.includes("memory_content_too_large") ||
    msg.includes("token limit") ||
    msg.includes("too large")
  );
}

export function isSensitiveMemoryForbidden(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  const msg = error.message.toLowerCase();
  return msg.includes("sensitive_memory_forbidden") || msg.includes("sensitive");
}

export function isInvalidMemoryContent(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  const msg = error.message.toLowerCase();
  return (
    msg.includes("invalid_memory_content") || (msg.includes("content") && msg.includes("empty"))
  );
}

/** 将记忆相关错误转为用户可读文案；无法识别时返回原始 message */
export function resolveMemoryErrorMessage(error: unknown, fallback = "操作失败"): string {
  if (!(error instanceof Error)) return fallback;
  if (isMemoryDisabledError(error)) return "记忆功能暂未启用";
  if (isMemoryVersionConflict(error)) return "记忆已被其他会话更新，请重新加载后再保存";
  if (isMemoryContentTooLarge(error)) return "内容过长，请精简后再保存";
  if (isSensitiveMemoryForbidden(error)) return "包含凭据/密钥，无法保存";
  if (isInvalidMemoryContent(error)) return "内容不能为空";
  return error.message || fallback;
}
