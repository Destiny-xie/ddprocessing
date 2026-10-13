<template>
  <div
    ref="composerRef"
    class="tiptap-composer"
    :class="{
      'tiptap-composer--focused': isFocused,
      'tiptap-composer--disabled': disabled,
      'tiptap-composer--uploading': uploading,
      'tiptap-composer--dragover': showUpload && isOverDropZone,
    }"
  >
    <div v-if="showUpload && isOverDropZone" class="tiptap-composer__drop-mask" aria-hidden="true">
      <el-icon><Upload /></el-icon>
      <span>松开以上传文件</span>
    </div>
    <ul v-if="attachments.length || uploadingFiles.length" class="tiptap-composer__attachments">
      <li v-for="file in attachments" :key="file.id" class="tiptap-composer__attachment">
        <el-icon class="tiptap-composer__attachment-icon"><Paperclip /></el-icon>
        <span class="tiptap-composer__attachment-name" :title="file.name">{{ file.name }}</span>
        <button
          type="button"
          class="tiptap-composer__attachment-remove"
          :disabled="disabled || uploading"
          aria-label="移除附件"
          @click="emit('remove-attachment', file.id)"
        >
          <el-icon><Close /></el-icon>
        </button>
      </li>
      <li
        v-for="file in uploadingFiles"
        :key="`uploading-${file.id}`"
        class="tiptap-composer__attachment tiptap-composer__attachment--uploading"
      >
        <el-icon class="tiptap-composer__attachment-icon tiptap-composer__attachment-icon--spin">
          <Loading />
        </el-icon>
        <span class="tiptap-composer__attachment-name" :title="file.name">{{ file.name }}</span>
      </li>
    </ul>

    <EditorContent class="tiptap-composer__editor" :editor="editor" />

    <div class="tiptap-composer__actions">
      <button
        v-if="showUpload"
        class="tiptap-composer__upload"
        type="button"
        :disabled="uploading || disabled"
        @click="triggerUpload"
      >
        <el-icon :class="{ 'tiptap-composer__upload-icon--spin': uploading }">
          <Loading v-if="uploading" />
          <Paperclip v-else />
        </el-icon>
        {{ uploading ? "上传中…" : "上传文件" }}
      </button>
      <input
        v-if="showUpload"
        ref="fileInputRef"
        class="tiptap-composer__file-input"
        type="file"
        :accept="accept"
        @change="handleFileChange"
      />

      <button
        v-if="canStop"
        class="tiptap-composer__stop"
        type="button"
        aria-label="停止生成"
        title="停止生成"
        @click="emit('stop')"
      >
        <span class="tiptap-composer__stop-icon" aria-hidden="true" />
      </button>
      <button
        v-else
        class="tiptap-composer__send"
        type="button"
        :disabled="sendDisabled"
        @click="handleSend"
      >
        <el-icon><Top /></el-icon>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, createApp, onBeforeUnmount, ref, useTemplateRef } from "vue";
import { EditorContent, useEditor } from "@tiptap/vue-3";
import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import Mention from "@tiptap/extension-mention";
import { Close, Loading, Paperclip, Top, Upload } from "@element-plus/icons-vue";
import { useDropZone } from "@vueuse/core";
import { ElMessage } from "element-plus";
import TiptapMentionList, { type MentionItem } from "./TiptapMentionList.vue";

export interface ComposerAttachment {
  id: string;
  name: string;
}

const props = withDefaults(
  defineProps<{
    placeholder?: string;
    disabled?: boolean;
    uploading?: boolean;
    showUpload?: boolean;
    accept?: string;
    mentionItems?: MentionItem[];
    /** 输入区暂存附件（上传后待发送） */
    attachments?: ComposerAttachment[];
    /** 上传中的文件，作为 loading 占位渲染在附件区 */
    uploadingFiles?: ComposerAttachment[];
    /** 有暂存附件时允许空文本发送 */
    canSendWithoutText?: boolean;
    /** 生成中：显示停止按钮，替代发送 */
    canStop?: boolean;
  }>(),
  {
    placeholder: "描述地质任务，@ 引用知识库文件",
    showUpload: false,
    accept: ".txt,.csv,.dat,.zip",
    mentionItems: () => [],
    attachments: () => [],
    uploadingFiles: () => [],
    canSendWithoutText: false,
    canStop: false,
  }
);

const emit = defineEmits<{
  send: [text: string];
  upload: [file: File];
  "remove-attachment": [id: string];
  stop: [];
}>();

const isFocused = ref(false);
const fileInputRef = ref<HTMLInputElement | null>(null);
const composerRef = useTemplateRef<HTMLElement>("composerRef");
/** 系统文件框用 Enter 确认后，焦点回到编辑器会误触发发送 */
let suppressEnterSendUntil = 0;

function shouldSuppressEnterSend() {
  return Date.now() < suppressEnterSendUntil;
}

function isAcceptedFile(file: File) {
  const accept = props.accept.trim();
  if (!accept) return true;
  const name = file.name.toLowerCase();
  return accept
    .split(",")
    .map((item) => item.trim().toLowerCase())
    .filter(Boolean)
    .some((ext) => name.endsWith(ext));
}

function emitUploadFiles(files: File[]) {
  const accepted = files.filter(isAcceptedFile);
  if (!accepted.length) {
    ElMessage.warning(`不支持此文件格式`);
    return;
  }
  suppressEnterSendUntil = Date.now() + 800;
  for (const file of accepted) {
    emit("upload", file);
  }
}

function triggerUpload() {
  // 先失焦，避免文件对话框关闭后 Enter 落到编辑器上
  editor.value?.commands.blur();
  suppressEnterSendUntil = Date.now() + 800;
  fileInputRef.value?.click();
}

function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = input.files ? Array.from(input.files) : [];
  input.value = "";
  if (files.length) emitUploadFiles(files);
}

const { isOverDropZone } = useDropZone(composerRef, {
  multiple: true,
  preventDefaultForUnhandled: true,
  onDrop(files) {
    if (!props.showUpload || props.uploading || props.disabled) return;
    if (!files?.length) return;
    emitUploadFiles(files);
  },
});

const allowEmptySend = computed(() => props.canSendWithoutText || props.attachments.length > 0);

const editor = useEditor({
  extensions: [
    StarterKit.configure({
      // 禁用不适合聊天框的块级元素
      blockquote: false,
      horizontalRule: false,
      heading: false,
    }),
    Placeholder.configure({
      placeholder: props.placeholder,
    }),
    Mention.configure({
      HTMLAttributes: { class: "tiptap-mention" },
      suggestion: {
        items: ({ query }: { query: string }) => {
          return props.mentionItems
            .filter((item) => item.label.toLowerCase().includes(query.toLowerCase()))
            .slice(0, 10);
        },
        render: () => {
          let app: ReturnType<typeof createApp> | null = null;
          let container: HTMLDivElement | null = null;
          let component: InstanceType<typeof TiptapMentionList> | null = null;

          return {
            onStart(suggestionProps: any) {
              container = document.createElement("div");
              container.style.cssText = "position:fixed;z-index:9999;pointer-events:auto";
              document.body.appendChild(container);

              app = createApp(TiptapMentionList, {
                items: suggestionProps.items,
                command: suggestionProps.command,
              });
              const instance = app.mount(container);
              component = instance as InstanceType<typeof TiptapMentionList>;

              const rect = suggestionProps.clientRect?.();
              if (rect && container) {
                container.style.left = `${rect.left}px`;
                container.style.top = `${rect.bottom + 4}px`;
              }
            },

            onUpdate(suggestionProps: any) {
              if (!app || !container) return;
              app.unmount();
              app = createApp(TiptapMentionList, {
                items: suggestionProps.items,
                command: suggestionProps.command,
              });
              const instance = app.mount(container);
              component = instance as InstanceType<typeof TiptapMentionList>;

              const rect = suggestionProps.clientRect?.();
              if (rect) {
                container.style.left = `${rect.left}px`;
                container.style.top = `${rect.bottom + 4}px`;
              }
            },

            onKeyDown(keyProps: { event: KeyboardEvent }) {
              return component?.onKeyDown(keyProps.event) ?? false;
            },

            onExit() {
              app?.unmount();
              container?.remove();
              app = null;
              container = null;
              component = null;
            },
          };
        },
      },
    }),
  ],
  editorProps: {
    attributes: {
      class: "tiptap-composer__content",
    },
    handleKeyDown(_view, event) {
      if (event.key === "Enter" && !event.shiftKey) {
        if (shouldSuppressEnterSend() || props.disabled) {
          event.preventDefault();
          return true;
        }
        const text = _view.state.doc.textContent.trim();
        // 仅附件、无文案时禁止 Enter 发送，避免系统文件框确认键误触发；请点发送按钮
        if (!text) return false;
        event.preventDefault();
        handleSend();
        return true;
      }
      return false;
    },
  },
  onFocus: () => {
    isFocused.value = true;
  },
  onBlur: () => {
    isFocused.value = false;
  },
});

const isEmpty = computed(() => {
  if (!editor.value) return true;
  return editor.value.state.doc.textContent.trim() === "";
});

const sendDisabled = computed(() => (isEmpty.value && !allowEmptySend.value) || props.disabled);

function handleSend() {
  if (!editor.value || sendDisabled.value) return;
  const text = editor.value.getText({ blockSeparator: "\n" }).trim();
  emit("send", text);
  editor.value.commands.clearContent(true);
}

function setContent(text: string) {
  editor.value?.commands.setContent(text, { emitUpdate: false });
  editor.value?.commands.focus("end");
}

function focus() {
  editor.value?.commands.focus("end");
}

defineExpose({ setContent, focus });

onBeforeUnmount(() => {
  editor.value?.destroy();
});
</script>

<style scoped lang="scss">
.tiptap-composer {
  position: relative;
  padding: 10px 12px;
  background: var(--input-bg);
  border: 1px solid var(--input-border);
  border-radius: var(--radius-lg);
  transition:
    box-shadow var(--transition-fast),
    border-color var(--transition-fast);

  &--focused {
    border-color: var(--input-border-focus);
    box-shadow: var(--input-shadow-focus);
  }

  &--disabled {
    cursor: not-allowed;
    opacity: 0.6;
  }

  &--uploading {
    border-color: var(--color-primary-border);
    box-shadow: var(--input-shadow-focus);
  }

  &--dragover {
    border-color: var(--color-primary);
    border-style: dashed;
    box-shadow: var(--input-shadow-focus);
  }
}

.tiptap-composer__drop-mask {
  position: absolute;
  inset: 0;
  z-index: 2;
  display: flex;
  flex-direction: column;
  gap: 6px;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 500;
  color: var(--color-primary);
  pointer-events: none;
  background: var(--color-primary-bg);
  border-radius: inherit;

  .el-icon {
    font-size: 22px;
  }
}

.tiptap-composer__editor {
  :deep(.tiptap-composer__content) {
    min-height: 60px;
    max-height: 180px;
    overflow-y: auto;
    font-size: 13px;
    line-height: 1.6;
    color: var(--text-primary);
    overflow-wrap: break-word;
    outline: none;

    p {
      margin: 0;

      & + p {
        margin-top: 4px;
      }
    }

    // Bold
    strong {
      font-weight: 600;
      color: var(--text-primary);
    }

    // Italic
    em {
      font-style: italic;
    }

    // Inline code
    code {
      padding: 1px 5px;
      font-family: var(--font-mono);
      font-size: 12px;
      color: var(--color-primary);
      background: var(--color-primary-bg);
      border-radius: var(--radius-sm);
    }

    // Code block
    pre {
      padding: 8px 12px;
      margin: 6px 0;
      font-family: var(--font-mono);
      font-size: 12px;
      line-height: 1.5;
      background: var(--bg-subtle);
      border-radius: var(--radius-md);

      code {
        padding: 0;
        color: var(--text-primary);
        background: transparent;
      }
    }

    // Strikethrough
    s {
      color: var(--text-tertiary);
    }

    // @mention chip
    .tiptap-mention {
      display: inline-block;
      padding: 1px 6px;
      font-size: 12px;
      font-weight: 500;
      color: var(--color-primary);
      background: var(--color-primary-bg);
      border-radius: var(--radius-full);
    }

    // Placeholder
    p.is-editor-empty:first-child::before {
      float: left;
      height: 0;
      color: var(--text-disabled);
      pointer-events: none;
      content: attr(data-placeholder);
    }
  }
}

.tiptap-composer__attachments {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 0;
  margin: 0 0 8px;
  list-style: none;
}

.tiptap-composer__attachment {
  display: flex;
  gap: 4px;
  align-items: center;
  max-width: 100%;
  padding: 4px 6px 4px 8px;
  font-size: 12px;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-sm);
}

.tiptap-composer__attachment--uploading {
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border: 1px dashed var(--border-default);
}

.tiptap-composer__attachment-icon {
  flex-shrink: 0;
  font-size: 12px;
}

.tiptap-composer__attachment-icon--spin {
  animation: spin 1s linear infinite;
}

.tiptap-composer__attachment-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tiptap-composer__attachment-remove {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  padding: 0;
  color: var(--text-tertiary);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);

  &:hover:not(:disabled) {
    color: var(--text-secondary);
    background: var(--bg-subtle);
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }
}

.tiptap-composer__actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 8px;
}

.tiptap-composer__file-input {
  display: none;
}

.tiptap-composer__upload {
  display: flex;
  flex-shrink: 0;
  gap: 4px;
  align-items: center;
  padding: 4px 8px;
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  transition: background var(--transition-fast);

  &:hover:not(:disabled) {
    background: var(--bg-subtle);
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.6;
  }

  .tiptap-composer--uploading & {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }
}

.tiptap-composer__upload-icon--spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.tiptap-composer__send,
.tiptap-composer__stop {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  margin-left: auto;
  font-size: 16px;
  color: var(--text-inverse);
  cursor: pointer;
  background: var(--color-primary);
  border: none;
  border-radius: var(--radius-full);
  transition:
    opacity var(--transition-fast),
    background var(--transition-fast);

  &:hover:not(:disabled) {
    background: var(--color-primary-hover);
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.45;
  }
}

.tiptap-composer__stop-icon {
  display: block;
  width: 10px;
  height: 10px;
  background: var(--text-inverse);
  border-radius: 2px;
}
</style>
