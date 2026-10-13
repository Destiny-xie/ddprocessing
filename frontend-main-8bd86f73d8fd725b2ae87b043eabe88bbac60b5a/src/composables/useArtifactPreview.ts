/**
 * 会话 Artifact 预览 / 下载
 *
 * 走 GET /portal/conversation/artifact/content（不走 envelope）。
 * 需传入 getConversationId 以便在预览时读取当前会话。
 */
import { ref } from "vue";
import { ElMessage } from "element-plus";
import {
  downloadArtifactBlob,
  fetchArtifactContentRaw,
  filenameFromArtifactPath,
  isSafeInlinePreview,
} from "@/api/artifact";
import { ApiError } from "@/types/api";

export function useArtifactPreview(getConversationId: () => string) {
  const visible = ref(false);
  const loading = ref(false);
  const fileName = ref("");
  const content = ref("");
  const unsafe = ref(false);

  function close() {
    visible.value = false;
    content.value = "";
    fileName.value = "";
    unsafe.value = false;
  }

  async function preview(path: string) {
    const conversationId = getConversationId();
    if (!conversationId) {
      ElMessage.warning("请先选择任务会话");
      return;
    }

    loading.value = true;
    visible.value = true;
    fileName.value = filenameFromArtifactPath(path);
    content.value = "";
    unsafe.value = false;

    try {
      const response = await fetchArtifactContentRaw(conversationId, path, false);
      const contentType = response.headers.get("content-type") ?? "text/plain";

      if (!isSafeInlinePreview(path, contentType)) {
        unsafe.value = true;
        content.value = "该文件类型不支持内嵌预览，请下载后查看。";
        return;
      }

      content.value = await response.text();
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "预览失败";
      ElMessage.error(message);
      close();
    } finally {
      loading.value = false;
    }
  }

  async function download(path: string) {
    const conversationId = getConversationId();
    if (!conversationId) {
      ElMessage.warning("请先选择任务会话");
      return;
    }

    try {
      await downloadArtifactBlob(conversationId, path);
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "下载失败";
      ElMessage.error(message);
    }
  }

  return {
    visible,
    loading,
    fileName,
    content,
    unsafe,
    preview,
    download,
    close,
  };
}
