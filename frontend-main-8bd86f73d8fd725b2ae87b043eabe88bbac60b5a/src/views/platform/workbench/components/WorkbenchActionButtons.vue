<template>
  <div class="workbench-action-buttons">
    <el-button
      v-for="action in actions"
      :key="action.id"
      :type="action.type === 'primary' ? 'primary' : 'default'"
      @click="emit('action-click', action.id)"
    >
      <el-icon v-if="action.icon" class="workbench-action-buttons__btn-icon">
        <component :is="resolveWorkbenchIcon(action.icon)" />
      </el-icon>
      {{ action.label }}
    </el-button>
  </div>
</template>

<script setup lang="ts">
import { resolveWorkbenchIcon } from "../utils/icons";
import type { WorkbenchActionButton } from "../types";

defineProps<{
  actions: WorkbenchActionButton[];
}>();

const emit = defineEmits<{
  "action-click": [id: string];
}>();
</script>

<style scoped lang="scss">
.workbench-action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.workbench-action-buttons__btn-icon {
  margin-right: 4px;
}
</style>
