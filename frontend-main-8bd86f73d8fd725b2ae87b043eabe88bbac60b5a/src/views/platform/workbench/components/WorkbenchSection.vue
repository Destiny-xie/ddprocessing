<template>
  <section class="workbench-section" :class="{ 'workbench-section--collapsed': !expanded }">
    <header v-if="title || $slots.header" class="workbench-section__header">
      <button
        v-if="!$slots.header"
        type="button"
        class="workbench-section__toggle"
        :aria-expanded="expanded"
        @click="expanded = !expanded"
      >
        <div class="workbench-section__heading">
          <h3 class="workbench-section__title">{{ title }}</h3>
          <p v-if="subtitle" class="workbench-section__subtitle">{{ subtitle }}</p>
        </div>
        <el-icon
          class="workbench-section__chevron"
          :class="{ 'workbench-section__chevron--open': expanded }"
        >
          <ArrowDown />
        </el-icon>
      </button>
      <slot v-else name="header" />
    </header>
    <div v-show="expanded" class="workbench-section__body">
      <slot />
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { ArrowDown } from "@element-plus/icons-vue";

defineProps<{
  title?: string;
  subtitle?: string;
}>();

const expanded = ref(true);
</script>

<style scoped lang="scss">
.workbench-section {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 16px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  box-shadow: var(--surface-shadow-sm);

  &--collapsed {
    height: auto;

    .workbench-section__header {
      margin-bottom: 0;
    }
  }
}

.workbench-section__header {
  margin-bottom: 12px;
}

.workbench-section__toggle {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  width: 100%;
  padding: 0;
  font: inherit;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  transition: opacity var(--transition-fast);

  &:hover {
    .workbench-section__chevron {
      color: var(--text-secondary);
    }
  }
}

.workbench-section__heading {
  flex: 1;
  min-width: 0;
}

.workbench-section__title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.workbench-section__subtitle {
  margin: 4px 0 0;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-secondary);
}

.workbench-section__chevron {
  flex-shrink: 0;
  margin-top: 2px;
  font-size: 14px;
  color: var(--text-tertiary);
  transition:
    transform var(--transition-fast),
    color var(--transition-fast);

  &--open {
    transform: rotate(180deg);
  }
}

.workbench-section__body {
  flex: 1;
  min-width: 0;
}
</style>
