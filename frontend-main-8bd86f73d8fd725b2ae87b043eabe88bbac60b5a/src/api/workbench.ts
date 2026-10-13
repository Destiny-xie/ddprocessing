/**
 * Workbench 右侧结果页 API
 *
 * 接口返回的 data 经 normalizeWorkbenchPage 转为前端 WorkbenchPageData。
 * 刷新页面时用 latest 恢复；历史列表用 list + 单条 result_id 切换。
 *
 * @see backend/frontend-integration-guide.md §7
 */
import type { PaginatedListResponse } from "@/types/api";
import type { WorkbenchLatestResult, WorkbenchResultSummary } from "@/types/workbench";
import { request } from "@/utils/request";
import { normalizeWorkbenchPage, parseWorkbenchLatest } from "@/utils/workbench";

type ApiWorkbenchPage = Parameters<typeof normalizeWorkbenchPage>[0];

export async function fetchWorkbenchLatestByConversationApi(
  conversationId: string
): Promise<WorkbenchLatestResult> {
  const data = await request<Record<string, unknown> | null>(
    `/portal/workbench/latest?conversation_id=${conversationId}`,
    { method: "GET" }
  );
  return parseWorkbenchLatest(data);
}

/** 按 result_type 取最新，如 diurnal_correction */
export async function fetchWorkbenchLatestByTypeApi(options: {
  conversationId: string;
  resultType: string;
}): Promise<WorkbenchLatestResult> {
  const params = new URLSearchParams({
    result_type: options.resultType,
    conversation_id: options.conversationId,
  });

  const data = await request<Record<string, unknown> | null>(
    `/portal/workbench/latest?${params.toString()}`,
    { method: "GET" }
  );
  return parseWorkbenchLatest(data);
}

export async function fetchWorkbenchListApi(conversationId: string) {
  const data = await request<PaginatedListResponse<WorkbenchResultSummary>>(
    `/portal/workbench/list?conversation_id=${conversationId}`,
    { method: "GET" }
  );
  return data.infoLists;
}

export async function fetchWorkbenchResultApi(resultId: string) {
  const data = await request<ApiWorkbenchPage>(`/portal/workbench/${resultId}`, {
    method: "GET",
  });
  return normalizeWorkbenchPage(data);
}
