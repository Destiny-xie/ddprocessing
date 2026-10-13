<template>
  <div v-if="block.type === 'composite'" class="workbench-block-content__stack">
    <WorkbenchBlockContentItem
      v-for="(child, index) in block.children"
      :key="index"
      :item="child"
      @action-click="emit('action-click', $event)"
    />
  </div>

  <WorkbenchBlockContentItem v-else :item="block" @action-click="emit('action-click', $event)" />
</template>

<script setup lang="ts">
import WorkbenchBlockContentItem from "./WorkbenchBlockContentItem.vue";
import type { WorkbenchBlock } from "../types";

defineProps<{
  block: WorkbenchBlock;
}>();

const emit = defineEmits<{
  "action-click": [id: string];
}>();
</script>

<style scoped lang="scss">
.workbench-block-content__stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
</style>
