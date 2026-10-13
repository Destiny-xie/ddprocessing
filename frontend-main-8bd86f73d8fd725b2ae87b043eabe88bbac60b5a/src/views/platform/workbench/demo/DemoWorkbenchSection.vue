<template>
  <WorkbenchSection title="区块标题示例" subtitle="副标题说明文字">
    <p class="demo-section-placeholder">这是 WorkbenchSection 的默认插槽内容区域。</p>
  </WorkbenchSection>
</template>

<script setup lang="ts">
import WorkbenchSection from "../components/WorkbenchSection.vue";
</script>

<style scoped lang="scss">
.demo-section-placeholder {
  margin: 0;
  font-size: 13px;
  color: var(--text-secondary);
}
</style>
