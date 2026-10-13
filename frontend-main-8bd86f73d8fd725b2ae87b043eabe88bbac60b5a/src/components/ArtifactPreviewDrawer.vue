<template>
  <el-drawer
    :model-value="visible"
    :title="fileName || '文件预览'"
    size="520px"
    append-to-body
    @close="emit('close')"
  >
    <div v-loading="loading" class="artifact-preview-drawer">
      <el-alert
        v-if="unsafe"
        type="warning"
        :closable="false"
        show-icon
        title="该文件请下载后查看，不支持内嵌预览。"
        class="artifact-preview-drawer__alert"
      />
      <pre v-else class="artifact-preview-drawer__content">{{ content }}</pre>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
defineProps<{
  visible: boolean;
  loading?: boolean;
  fileName?: string;
  content?: string;
  unsafe?: boolean;
}>();

const emit = defineEmits<{
  close: [];
}>();
</script>

<style scoped lang="scss">
.artifact-preview-drawer {
  min-height: 200px;
}

.artifact-preview-drawer__alert {
  margin-bottom: 12px;
}

.artifact-preview-drawer__content {
  padding: 12px;
  margin: 0;
  overflow: auto;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-primary);
  overflow-wrap: break-word;
  white-space: pre-wrap;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}
</style>
