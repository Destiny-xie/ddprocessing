/**
 * 会话文件三步上传
 *
 * create-upload-url → PUT 预签名 URL（无 Bearer）→ confirm-upload
 * confirm 只落库；路由 / 确认卡需再调 send-message-v2 并带上 file_ids。
 *
 * 按 conversationId 隔离上传：切会话不中断；UI 只展示当前会话的上传态。
 * 同一会话支持多个文件并行上传。
 */
import { computed, ref } from "vue";
import { confirmUploadApi, createUploadUrlApi, uploadFileToStorage } from "@/api/file";

type UploadSlot = {
  id: string;
  controller: AbortController;
  fileName: string;
};

/** 上传中文件对外展示项：与 PendingAttachment 形状一致，便于在同一附件区渲染 */
export interface UploadingFile {
  id: string;
  name: string;
}

export function useFileUpload() {
  /** conversationId → 进行中的上传集合（支持并行） */
  const uploadSlots = ref(new Map<string, UploadSlot[]>());

  const uploadingConversationId = computed(() => {
    // 取任意一个进行中的（展示层再与当前会话比对）
    const first = uploadSlots.value.keys().next();
    return first.done ? "" : first.value;
  });

  function isUploadingFor(conversationId: string) {
    const slots = uploadSlots.value.get(conversationId);
    return Boolean(slots && slots.length > 0);
  }

  function getUploadingFileName(conversationId: string) {
    const slots = uploadSlots.value.get(conversationId);
    if (!slots || slots.length === 0) return null;
    if (slots.length === 1) return slots[0].fileName;
    return `${slots[0].fileName} 等 ${slots.length} 个文件`;
  }

  function getUploadingFiles(conversationId: string): UploadingFile[] {
    const slots = uploadSlots.value.get(conversationId);
    if (!slots || slots.length === 0) return [];
    return slots.map((slot) => ({ id: slot.id, name: slot.fileName }));
  }

  function addSlot(conversationId: string, slot: UploadSlot) {
    const prev = uploadSlots.value.get(conversationId) ?? [];
    const next = new Map(uploadSlots.value);
    next.set(conversationId, [...prev, slot]);
    uploadSlots.value = next;
  }

  function removeSlot(conversationId: string, slotId: string) {
    const prev = uploadSlots.value.get(conversationId);
    if (!prev) return;
    const next = new Map(uploadSlots.value);
    const filtered = prev.filter((item) => item.id !== slotId);
    if (filtered.length === 0) {
      next.delete(conversationId);
    } else {
      next.set(conversationId, filtered);
    }
    uploadSlots.value = next;
  }

  async function uploadConversationFile(params: {
    file: File;
    /** slot key：用于隔离上传态，落地页可用占位 key（如 __draft__） */
    conversationId: string;
    /** 实际传给后端的 conversation_id；省略则不绑定会话（落地页场景） */
    backendConversationId?: string;
    projectId?: string | null;
  }) {
    const ownerId = params.conversationId;
    const slotId = `slot-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    const controller = new AbortController();
    const slot: UploadSlot = { id: slotId, controller, fileName: params.file.name };
    addSlot(ownerId, slot);

    try {
      const urlResult = await createUploadUrlApi(
        {
          conversation_id: params.backendConversationId || undefined,
          project_id: params.projectId || undefined,
          original_name: params.file.name,
          content_type: params.file.type || "application/octet-stream",
          file_scope: "conversation_upload",
        },
        controller.signal
      );

      await uploadFileToStorage({
        uploadUrl: urlResult.upload_url,
        method: urlResult.method,
        headers: urlResult.headers,
        file: params.file,
        signal: controller.signal,
      });

      return await confirmUploadApi({ file_id: urlResult.file.id }, controller.signal);
    } finally {
      removeSlot(ownerId, slotId);
    }
  }

  return {
    uploadSlots,
    uploadingConversationId,
    isUploadingFor,
    getUploadingFileName,
    getUploadingFiles,
    uploadConversationFile,
  };
}
