<template>
  <div
    class="workbench-step-connector"
    :class="{
      'workbench-step-connector--active': active,
      'workbench-step-connector--hidden': hidden,
    }"
    aria-hidden="true"
  />
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    active: boolean;
    hidden?: boolean;
  }>(),
  {
    hidden: false,
  }
);
</script>

<style scoped lang="scss">
.workbench-step-connector {
  flex: 1;
  height: 2px;
  background: var(--border-default);
  transition: background var(--transition-base);

  &--active {
    background: var(--color-success);
  }

  &--hidden {
    visibility: hidden;
  }
}
</style>
