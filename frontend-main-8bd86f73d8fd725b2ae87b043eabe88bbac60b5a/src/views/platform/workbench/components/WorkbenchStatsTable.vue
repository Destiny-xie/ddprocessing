<template>
  <div class="workbench-stats-table">
    <div class="workbench-stats-table__scroll">
      <div class="workbench-stats-table__table">
        <div class="workbench-stats-table__head" :style="gridStyle">
          <span
            v-for="(column, index) in columns"
            :key="index"
            class="workbench-stats-table__col workbench-stats-table__col--head"
          >
            {{ column }}
          </span>
        </div>
        <ul class="workbench-stats-table__body">
          <li
            v-for="(row, rowIndex) in rows"
            :key="rowIndex"
            class="workbench-stats-table__row"
            :style="gridStyle"
          >
            <span
              v-for="(cell, cellIndex) in row"
              :key="cellIndex"
              class="workbench-stats-table__col"
            >
              {{ cell }}
            </span>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { WorkbenchStatsTablePayload } from "../types";

const props = defineProps<WorkbenchStatsTablePayload>();

const gridStyle = computed(() => ({
  gridTemplateColumns: `repeat(${props.columns.length}, minmax(100px, 1fr))`,
}));
</script>

<style scoped lang="scss">
.workbench-stats-table {
  overflow: hidden;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.workbench-stats-table__scroll {
  overflow-x: auto;
}

.workbench-stats-table__table {
  width: max-content;
  min-width: 100%;
}

.workbench-stats-table__head,
.workbench-stats-table__row {
  box-sizing: border-box;
  display: grid;
  gap: 12px;
  align-items: center;
  width: 100%;
  padding-right: 16px;
  padding-left: 16px;
}

.workbench-stats-table__head {
  padding-top: 9px;
  padding-bottom: 9px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border-bottom: 1px solid var(--border-default);
}

.workbench-stats-table__body {
  padding: 0;
  margin: 0;
  list-style: none;
}

.workbench-stats-table__row {
  padding-top: 12px;
  padding-bottom: 12px;
  font-size: 13px;
  color: var(--text-primary);
  transition: background-color 0.15s ease;

  &:not(:last-child) {
    border-bottom: 1px solid var(--border-muted);
  }

  &:hover {
    background: var(--table-row-current-bg);
  }
}

.workbench-stats-table__col {
  line-height: 1.5;
  text-align: left;
  white-space: pre-line;
}
</style>
