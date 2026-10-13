<template>
  <div class="demo-step-item">
    <WorkbenchStepItem
      label="日变校正"
      :icon="DataLine"
      status="current"
      show-left-connector
      show-right-connector
      :left-connector-active="true"
      :right-connector-active="false"
    />
  </div>
</template>

<script setup lang="ts">
import { DataLine } from "@element-plus/icons-vue";
import WorkbenchStepItem from "../components/WorkbenchStepItem.vue";
</script>

<style scoped lang="scss">
.demo-step-item {
  width: 200px;
  padding: 16px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
}
</style>
