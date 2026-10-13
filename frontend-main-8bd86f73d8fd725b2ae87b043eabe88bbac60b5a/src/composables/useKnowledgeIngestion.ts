import { computed, ref } from "vue";
import { useQueries, useQueryClient } from "@tanstack/vue-query";
import {
  confirmKnowledgeUploadApi,
  createKnowledgeUploadUrlApi,
  fetchKnowledgeDocumentStatusApi,
  putKnowledgeFileToUploadUrl,
} from "@/api/knowledge";
import { knowledgeKeys } from "@/query/keys";
import type {
  KnowledgeDocument,
  KnowledgeDocumentIngestionSummary,
  KnowledgeDocumentStatusResult,
  KnowledgeIngestionJobStatus,
} from "@/types/knowledge";

const TERMINAL_JOB_STATUSES: KnowledgeIngestionJobStatus[] = ["ready", "failed", "cancelled"];

const JOB_STATUS_LABELS: Record<string, string> = {
  queued: "排队中",
  parsing: "解析中",
  normalizing: "规范化",
  tree_building: "建树中",
  chunking: "分块中",
  embedding: "向量化",
  indexing: "索引中",
  verifying: "校验中",
  ready: "已就绪",
  failed: "失败",
  cancelled: "已取消",
};
/** 与后端默认一致 */
const MAX_FILE_BYTES = 100 * 1024 * 1024;

const CONTENT_TYPE_BY_EXT: Record<string, string> = {
  pdf: "application/pdf",
  docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  png: "image/png",
  webp: "image/webp",
};

export function resolveKnowledgeContentType(file: File) {
  if (file.type) return file.type;
  const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
  return CONTENT_TYPE_BY_EXT[ext] ?? "application/octet-stream";
}

export function isKnowledgeFileAllowed(file: File) {
  const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
  return ["pdf", "docx", "xlsx", "jpg", "jpeg", "png", "webp"].includes(ext);
}

export function assertKnowledgeFileValid(file: File) {
  if (!isKnowledgeFileAllowed(file)) {
    throw new Error("仅支持 PDF / DOCX / XLSX / JPG / PNG / WebP");
  }
  if (file.size > MAX_FILE_BYTES) {
    throw new Error("单文件不能超过 100MB");
  }
}

function isTerminalStatus(result: KnowledgeDocumentStatusResult) {
  const jobStatus = result.job?.status;
  const versionStatus = result.active_version?.status;
  return (
    (jobStatus != null && TERMINAL_JOB_STATUSES.includes(jobStatus)) ||
    versionStatus === "ready" ||
    versionStatus === "failed"
  );
}

export function useKnowledgeIngestion() {
  const queryClient = useQueryClient();
  const uploading = ref(false);
  const watchedIds = ref<string[]>([]);

  const statusQueries = useQueries({
    queries: computed(() =>
      watchedIds.value.map((documentId) => ({
        queryKey: knowledgeKeys.documentStatus(documentId),
        queryFn: () => fetchKnowledgeDocumentStatusApi(documentId),
        staleTime: 0,
        refetchInterval: (query: {
          state: { data: KnowledgeDocumentStatusResult | undefined };
        }) => {
          const data = query.state.data;
          if (data && isTerminalStatus(data)) return false;
          return 2500;
        },
      }))
    ),
  });

  const statusMap = computed(() => {
    const map: Record<string, KnowledgeDocumentStatusResult> = {};
    watchedIds.value.forEach((id, index) => {
      const data = statusQueries.value[index]?.data;
      if (data) map[id] = data;
    });
    return map;
  });

  const pollingIds = computed(() => new Set(watchedIds.value));

  async function refreshStatus(documentId: string) {
    const result = await queryClient.fetchQuery({
      queryKey: knowledgeKeys.documentStatus(documentId),
      queryFn: () => fetchKnowledgeDocumentStatusApi(documentId),
      staleTime: 0,
    });
    return result;
  }

  /** 轮询至终态（ready / failed / cancelled），超时抛错 */
  async function waitUntilTerminal(
    documentId: string,
    options?: { timeoutMs?: number; intervalMs?: number }
  ) {
    const timeoutMs = options?.timeoutMs ?? 5 * 60 * 1000;
    const intervalMs = options?.intervalMs ?? 2500;
    const started = Date.now();
    watchDocument(documentId);

    while (Date.now() - started < timeoutMs) {
      const current = statusMap.value[documentId];
      if (current && isTerminalStatus(current)) return current;
      await new Promise((resolve) => setTimeout(resolve, intervalMs));
      try {
        const result = await refreshStatus(documentId);
        if (isTerminalStatus(result)) return result;
      } catch {
        // 短暂失败后继续轮询
      }
    }
    throw new Error("文档处理超时，请稍后在知识库中查看");
  }

  function watchDocument(documentId: string) {
    if (watchedIds.value.includes(documentId)) return;
    watchedIds.value = [...watchedIds.value, documentId];
  }

  function stopWatching(documentId?: string) {
    if (!documentId) {
      watchedIds.value = [];
      return;
    }
    watchedIds.value = watchedIds.value.filter((id) => id !== documentId);
  }

  async function uploadDocument(params: {
    knowledgeBaseId: string;
    file: File;
    folderId?: string | null;
  }): Promise<KnowledgeDocument> {
    assertKnowledgeFileValid(params.file);

    uploading.value = true;
    try {
      const contentType = resolveKnowledgeContentType(params.file);
      const upload = await createKnowledgeUploadUrlApi({
        knowledge_base_id: params.knowledgeBaseId,
        folder_id: params.folderId ?? null,
        original_name: params.file.name,
        content_type: contentType,
        size_bytes: params.file.size,
      });

      await putKnowledgeFileToUploadUrl(
        upload.upload_url,
        params.file,
        upload.headers ?? { "Content-Type": contentType }
      );

      const document = await confirmKnowledgeUploadApi({
        document_id: upload.document.id,
        size_bytes: params.file.size,
        content_type: contentType,
      });

      watchDocument(document.id);
      return document;
    } finally {
      uploading.value = false;
    }
  }

  function dispose() {
    stopWatching();
  }

  return {
    uploading,
    pollingIds,
    statusMap,
    uploadDocument,
    watchDocument,
    waitUntilTerminal,
    refreshStatus,
    stopWatching,
    dispose,
  };
}

export function formatIngestionJobLabel(status?: KnowledgeIngestionJobStatus | null) {
  if (!status) return "未知";
  return JOB_STATUS_LABELS[status] ?? status;
}

export function formatIngestionSummaryLabel(ingestion?: KnowledgeDocumentIngestionSummary | null) {
  if (!ingestion) return "未开始";
  return formatIngestionJobLabel(ingestion.status);
}

export function isIngestionSummaryTerminal(ingestion?: KnowledgeDocumentIngestionSummary | null) {
  if (!ingestion) return false;
  return TERMINAL_JOB_STATUSES.includes(ingestion.status);
}

export function isIngestionSummaryReady(ingestion?: KnowledgeDocumentIngestionSummary | null) {
  return ingestion?.status === "ready";
}

export function isIngestionSummaryFailed(ingestion?: KnowledgeDocumentIngestionSummary | null) {
  return ingestion?.status === "failed";
}

export function formatIngestionLabel(status?: KnowledgeDocumentStatusResult | null) {
  if (!status) return "未知";
  if (status.job) return formatIngestionJobLabel(status.job.status);
  if (status.active_version) {
    const map: Record<string, string> = {
      pending_upload: "待上传",
      uploaded: "已上传",
      parsing: "解析中",
      normalizing: "规范化",
      tree_built: "已建树",
      chunked: "已分块",
      ready: "已就绪",
      failed: "失败",
    };
    return map[status.active_version.status] ?? status.active_version.status;
  }
  return "处理中";
}

export function isIngestionReady(status?: KnowledgeDocumentStatusResult | null) {
  return status?.job?.status === "ready" || status?.active_version?.status === "ready";
}

export function isIngestionFailed(status?: KnowledgeDocumentStatusResult | null) {
  return status?.job?.status === "failed" || status?.active_version?.status === "failed";
}
