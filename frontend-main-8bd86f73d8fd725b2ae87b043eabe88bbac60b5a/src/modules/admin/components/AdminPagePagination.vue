<template>
  <div v-if="showPagination" class="admin-page__pagination">
    <el-pagination
      v-model:current-page="localPageNumber"
      v-model:page-size="localPageSize"
      :total="total"
      :page-sizes="pageSizes"
      layout="total, sizes, prev, pager, next"
      background
      @size-change="handleSizeChange"
    />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    pageNumber: number;
    pageSize: number;
    total: number;
    pageSizes?: number[];
  }>(),
  {
    pageSizes: () => [20, 50, 100],
  }
);

const emit = defineEmits<{
  "update:pageNumber": [value: number];
  "update:pageSize": [value: number];
}>();

const localPageNumber = computed({
  get: () => props.pageNumber,
  set: (page: number) => emit("update:pageNumber", page),
});

const localPageSize = computed({
  get: () => props.pageSize,
  set: (size: number) => emit("update:pageSize", size),
});

const showPagination = computed(
  () => props.total > 0 || props.pageNumber > 1 || props.pageSize !== props.pageSizes[0]
);

function handleSizeChange(size: number) {
  emit("update:pageSize", size);
  emit("update:pageNumber", 1);
}
</script>
