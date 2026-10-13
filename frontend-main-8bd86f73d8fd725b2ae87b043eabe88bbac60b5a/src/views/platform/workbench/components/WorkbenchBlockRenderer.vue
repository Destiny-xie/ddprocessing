<template>
  <WorkbenchSection :title="block.title" :subtitle="block.subtitle">
    <WorkbenchBlockContent :block="block" @action-click="emit('action-click', $event)" />
  </WorkbenchSection>
</template>

<script setup lang="ts">
import WorkbenchSection from "./WorkbenchSection.vue";
import WorkbenchBlockContent from "./WorkbenchBlockContent.vue";
import type { WorkbenchBlock } from "../types";

defineProps<{
  block: WorkbenchBlock;
}>();

const emit = defineEmits<{
  "action-click": [id: string];
}>();
</script>
