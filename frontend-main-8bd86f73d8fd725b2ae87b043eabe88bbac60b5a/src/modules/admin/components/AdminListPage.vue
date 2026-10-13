<template>
  <div v-loading="loading" class="admin-page admin-page--fill">
    <AdminPageToolbar :title="title" :description="description">
      <template v-if="$slots.actions" #actions>
        <slot name="actions" :refresh="refresh" />
      </template>
    </AdminPageToolbar>

    <section class="admin-page__panel admin-page__panel--flex">
      <div v-if="$slots.filters" class="admin-page__panel-filters">
        <slot name="filters" :search="search" :refresh="refresh" />
      </div>

      <div ref="tableWrapRef" class="admin-page__table admin-page__table--flex">
        <slot :table-height="tableHeight" :data="data" :refresh="refresh" />
      </div>

      <AdminPagePagination
        v-if="paginated"
        v-model:page-number="pageNumber"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="pageSizes"
      />
    </section>
  </div>
</template>

<script setup lang="ts" generic="T">
import { computed, ref, toValue, type MaybeRefOrGetter } from "vue";
import { keepPreviousData, useQuery } from "@tanstack/vue-query";
import { useResizeObserver } from "@vueuse/core";
import AdminPagePagination from "./AdminPagePagination.vue";
import AdminPageToolbar from "./AdminPageToolbar.vue";
import { parseAdminListTotal, type AdminListFetcher } from "../types";

const props = withDefaults(
  defineProps<{
    title: string;
    description?: string;
    /** 列表缓存身份（不含分页，分页由组件内部追加） */
    queryKey: MaybeRefOrGetter<readonly unknown[]>;
    fetcher: AdminListFetcher<T>;
    paginated?: boolean;
    pageSizes?: number[];
    /** false 时需手动 refresh 才开始请求（如先选项目再拉列表） */
    immediate?: boolean;
    defaultPageSize?: number;
  }>(),
  {
    paginated: false,
    pageSizes: () => [20, 50, 100],
    immediate: true,
    defaultPageSize: 20,
  }
);

const pageNumber = ref(1);
const pageSize = ref(props.defaultPageSize);
const activated = ref(props.immediate);
const tableWrapRef = ref<HTMLElement>();
const tableHeight = ref(400);

useResizeObserver(tableWrapRef, (entries) => {
  const height = entries[0]?.contentRect.height;
  if (height) {
    tableHeight.value = Math.floor(height);
  }
});

const listQuery = useQuery({
  queryKey: computed(() => [...toValue(props.queryKey), pageNumber.value, pageSize.value]),
  queryFn: () =>
    props.fetcher({
      pageNumber: pageNumber.value,
      pageSize: pageSize.value,
    }),
  enabled: computed(() => activated.value),
  placeholderData: props.paginated ? keepPreviousData : undefined,
});

const data = computed(() => listQuery.data.value?.infoLists ?? []);
const total = computed(() =>
  listQuery.data.value ? parseAdminListTotal(listQuery.data.value) : 0
);
const loading = computed(() => listQuery.isFetching.value);

async function refresh() {
  activated.value = true;
  await listQuery.refetch();
}

async function search() {
  if (props.paginated && pageNumber.value !== 1) {
    pageNumber.value = 1;
    activated.value = true;
    return;
  }
  return refresh();
}

defineExpose({ refresh, search, data });
</script>

<style scoped lang="scss">
@use "../styles/shared";
</style>
