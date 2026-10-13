<template>
  <div class="mention-list">
    <button
      v-for="(item, index) in items"
      :key="item.id"
      type="button"
      class="mention-list__item"
      :class="{ 'mention-list__item--selected': index === selectedIndex }"
      @click="selectItem(index)"
    >
      {{ item.label }}
    </button>
    <div v-if="!items.length" class="mention-list__empty">无匹配项</div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";

export interface MentionItem {
  id: string;
  label: string;
}

const props = defineProps<{
  items: MentionItem[];
  command: (_item: MentionItem) => void;
}>();

const selectedIndex = ref(0);

watch(
  () => props.items,
  () => {
    selectedIndex.value = 0;
  }
);

function selectItem(index: number) {
  const item = props.items[index];
  if (item) props.command(item);
}

function onKeyDown(event: KeyboardEvent) {
  if (event.key === "ArrowUp") {
    selectedIndex.value = (selectedIndex.value + props.items.length - 1) % props.items.length;
    return true;
  }
  if (event.key === "ArrowDown") {
    selectedIndex.value = (selectedIndex.value + 1) % props.items.length;
    return true;
  }
  if (event.key === "Enter") {
    selectItem(selectedIndex.value);
    return true;
  }
  return false;
}

defineExpose({ onKeyDown });
</script>

<style scoped lang="scss">
.mention-list {
  min-width: 160px;
  max-height: 240px;
  padding: 4px;
  overflow-y: auto;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  box-shadow: var(--surface-shadow-md);

  &__item {
    display: block;
    width: 100%;
    padding: 6px 10px;
    font-size: 13px;
    color: var(--text-primary);
    text-align: left;
    cursor: pointer;
    background: transparent;
    border: none;
    border-radius: var(--radius-sm);
    transition: background var(--transition-fast);

    &:hover,
    &--selected {
      color: var(--color-primary);
      background: var(--color-primary-bg);
    }
  }

  &__empty {
    padding: 8px 10px;
    font-size: 12px;
    color: var(--text-tertiary);
    text-align: center;
  }
}
</style>
