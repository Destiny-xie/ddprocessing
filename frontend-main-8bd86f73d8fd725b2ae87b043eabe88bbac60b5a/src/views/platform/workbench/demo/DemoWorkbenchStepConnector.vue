<template>
  <div class="demo-step-connector">
    <div class="demo-step-connector__row">
      <span class="demo-step-connector__label">未激活</span>
      <WorkbenchStepConnector :active="false" />
    </div>
    <div class="demo-step-connector__row">
      <span class="demo-step-connector__label">已激活</span>
      <WorkbenchStepConnector :active="true" />
    </div>
  </div>
</template>

<script setup lang="ts">
import WorkbenchStepConnector from "../components/WorkbenchStepConnector.vue";
</script>

<style scoped lang="scss">
.demo-step-connector {
  display: flex;
  flex-direction: column;
  gap: 16px;
  width: 280px;
  padding: 16px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
}

.demo-step-connector__row {
  display: flex;
  gap: 12px;
  align-items: center;
}

.demo-step-connector__label {
  flex-shrink: 0;
  width: 48px;
  font-size: 12px;
  color: var(--text-tertiary);
}
</style>
