<template>
  <el-dialog
    :model-value="modelValue"
    class="delete-confirm-dialog"
    width="auto"
    align-center
    destroy-on-close
    :show-close="false"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="delete-confirm-dialog__body">
      <h3 class="delete-confirm-dialog__title">{{ title }}</h3>
      <p class="delete-confirm-dialog__desc">
        确定删除「
        <span class="delete-confirm-dialog__name">{{ name }}</span>
        」？
      </p>
      <p v-if="hint" class="delete-confirm-dialog__hint">{{ hint }}</p>
    </div>
    <template #footer>
      <div class="delete-confirm-dialog__footer">
        <el-button @click="handleCancel">{{ cancelText }}</el-button>
        <el-button type="danger" :loading="loading" @click="emit('confirm')">
          {{ confirmText }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    modelValue: boolean;
    title: string;
    name: string;
    hint?: string;
    loading?: boolean;
    confirmText?: string;
    cancelText?: string;
  }>(),
  {
    hint: "",
    loading: false,
    confirmText: "确认删除",
    cancelText: "取消",
  }
);

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  confirm: [];
  cancel: [];
}>();

function handleCancel() {
  emit("update:modelValue", false);
  emit("cancel");
}
</script>

<style scoped lang="scss">
.delete-confirm-dialog__body {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.delete-confirm-dialog__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.delete-confirm-dialog__desc {
  margin: 0;
  font-size: 14px;
  line-height: 1.5;
  color: var(--text-secondary);
}

.delete-confirm-dialog__name {
  font-weight: 600;
  color: var(--text-primary);
}

.delete-confirm-dialog__hint {
  padding: 8px 10px;
  margin: 0;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-tertiary);
  background: var(--bg-muted);
  border-radius: var(--radius-md);
}

.delete-confirm-dialog__footer {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}
</style>

<style lang="scss">
.delete-confirm-dialog {
  --el-dialog-padding-primary: 12px;

  width: auto !important;
  min-width: 260px;
  max-width: min(400px, calc(100vw - 32px));
  border-radius: var(--radius-lg);

  .el-dialog__header {
    display: none;
  }

  .el-dialog__body {
    padding: 12px 14px 0;
  }

  .el-dialog__footer {
    padding: 10px 14px 12px;
    border-top: 0;
  }
}
</style>
