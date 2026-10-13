<template>
  <div class="memory-project">
    <section class="memory-project__list-panel">
      <div class="memory-project__list-head">
        <h2 class="memory-project__title">项目记忆</h2>
        <p class="memory-project__subtitle">按项目维护个人上下文，不对其他成员共享</p>
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索项目名称/代号"
          class="memory-project__search"
          @keyup.enter="reloadList"
        >
          <template #append>
            <el-button :icon="Search" @click="reloadList" />
          </template>
        </el-input>
      </div>

      <div v-if="disabled" class="memory-project__empty">记忆功能暂未启用</div>
      <div v-else-if="!projects.length && !listLoading" class="memory-project__empty">
        暂无可用项目
      </div>
      <ul v-else v-loading="listLoading" class="memory-project__list">
        <li
          v-for="item in projects"
          :key="item.project_id"
          class="memory-project__item"
          :class="{ 'memory-project__item--active': item.project_id === selectedProjectId }"
        >
          <button
            type="button"
            class="memory-project__item-btn"
            @click="selectProject(item.project_id)"
          >
            <span class="memory-project__item-top">
              <span class="memory-project__item-name">{{ item.project_name }}</span>
              <span
                class="memory-project__badge"
                :class="
                  item.has_memory ? 'memory-project__badge--on' : 'memory-project__badge--off'
                "
              >
                {{ item.has_memory ? "已有记忆" : "未设置" }}
              </span>
            </span>
            <span class="memory-project__item-code">{{ item.project_code }}</span>
            <span v-if="item.memory_preview" class="memory-project__item-preview">
              {{ item.memory_preview }}
            </span>
            <span v-if="item.memory_updated_at" class="memory-project__item-time">
              {{ formatTime(item.memory_updated_at) }}
            </span>
          </button>
        </li>
      </ul>

      <div v-if="hasMore && !disabled" class="memory-project__more">
        <el-button text :loading="listLoadingMore" @click="loadMore">加载更多</el-button>
      </div>
    </section>

    <section class="memory-project__detail">
      <template v-if="!selectedProjectId">
        <div class="memory-project__empty">选择左侧项目以编辑记忆</div>
      </template>
      <template v-else>
        <div class="memory-project__detail-head">
          <div>
            <h3 class="memory-project__detail-title">
              {{ selectedProject?.project_name ?? "项目记忆" }}
            </h3>
            <p class="memory-project__detail-sub">
              {{ selectedProject?.project_code }}
            </p>
          </div>
        </div>

        <MemoryEditor
          class="memory-project__editor"
          :document="memoryDoc"
          :loading="detailLoading"
          :saving="saving"
          :compacting="compacting"
          :conflict="conflict"
          placeholder="## 项目背景&#10;&#10;- 当前项目使用的坐标系、数据约定等。"
          @save="handleSave"
          @delete="deleteVisible = true"
          @compact="handleCompact"
          @reload="loadDetail"
          @open-revisions="openRevisions"
        />
      </template>
    </section>

    <MemoryRevisionDrawer
      v-model="revisionVisible"
      :revisions="revisions"
      :loading="revisionsLoading"
      :restoring-version="restoringVersion"
      :current-version="memoryDoc?.version ?? 0"
      @restore="handleRestore"
    />

    <DeleteConfirmDialog
      v-model="deleteVisible"
      title="删除项目记忆"
      :name="selectedProject?.project_name ?? '项目记忆'"
      hint="删除后将立即停止注入该项目的对话上下文。"
      :loading="deleting"
      @confirm="handleDelete"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/vue-query";
import { Search } from "@element-plus/icons-vue";
import { useDebounceFn } from "@vueuse/core";
import { ElMessage } from "element-plus";
import dayjs from "dayjs";
import {
  compactProjectMemoryApi,
  deleteProjectMemoryApi,
  fetchProjectMemoryDetailApi,
  fetchProjectMemoryListApi,
  fetchProjectMemoryRevisionsApi,
  restoreProjectMemoryApi,
  updateProjectMemoryApi,
} from "@/api/memory";
import DeleteConfirmDialog from "@/components/DeleteConfirmDialog.vue";
import { memoryKeys } from "@/query/keys";
import type { UserMemoryDocument } from "@/types/memory";
import MemoryEditor from "./components/MemoryEditor.vue";
import MemoryRevisionDrawer from "./components/MemoryRevisionDrawer.vue";
import { isMemoryDisabledError, isMemoryVersionConflict, resolveMemoryErrorMessage } from "./utils";

const PAGE_SIZE = 20;

const route = useRoute();
const router = useRouter();
const queryClient = useQueryClient();

const keyword = ref("");
const searchKeyword = ref("");
const disabled = ref(false);
const conflict = ref(false);
const saving = ref(false);
const compacting = ref(false);
const deleting = ref(false);
const deleteVisible = ref(false);
const revisionVisible = ref(false);
const restoringVersion = ref<number | null>(null);
const localDoc = ref<UserMemoryDocument | null>(null);

const selectedProjectId = computed({
  get: () => (typeof route.query.projectId === "string" ? route.query.projectId : ""),
  set: (projectId: string) => {
    router.replace({
      name: "MemoryProject",
      query: projectId ? { projectId } : {},
    });
  },
});

const listQuery = useInfiniteQuery({
  queryKey: computed(() => memoryKeys.projects(searchKeyword.value)),
  queryFn: async ({ pageParam }) => {
    try {
      const data = await fetchProjectMemoryListApi({
        pageNumber: pageParam,
        pageSize: PAGE_SIZE,
        keyword: searchKeyword.value.trim() || undefined,
      });
      disabled.value = false;
      return data;
    } catch (error) {
      if (isMemoryDisabledError(error)) {
        disabled.value = true;
        return { infoLists: [], totalNumber: "0", pageNumber: pageParam };
      }
      ElMessage.error(resolveMemoryErrorMessage(error, "项目列表加载失败"));
      throw error;
    }
  },
  initialPageParam: 1,
  getNextPageParam: (lastPage, allPages) => {
    const loaded = allPages.reduce((sum, page) => sum + page.infoLists.length, 0);
    if (loaded < Number(lastPage.totalNumber)) return lastPage.pageNumber + 1;
    return undefined;
  },
});

const detailQuery = useQuery({
  queryKey: computed(() => memoryKeys.project(selectedProjectId.value)),
  queryFn: async () => {
    try {
      const doc = await fetchProjectMemoryDetailApi(selectedProjectId.value);
      disabled.value = false;
      return doc;
    } catch (error) {
      if (isMemoryDisabledError(error)) {
        disabled.value = true;
        return null;
      }
      ElMessage.error(resolveMemoryErrorMessage(error, "加载项目记忆失败"));
      throw error;
    }
  },
  enabled: computed(() => Boolean(selectedProjectId.value)),
});

const revisionsQuery = useQuery({
  queryKey: computed(() => memoryKeys.projectRevisions(selectedProjectId.value)),
  queryFn: async () => {
    try {
      const data = await fetchProjectMemoryRevisionsApi(selectedProjectId.value);
      return data.infoLists;
    } catch (error) {
      ElMessage.error(resolveMemoryErrorMessage(error, "加载历史版本失败"));
      throw error;
    }
  },
  enabled: computed(() => revisionVisible.value && Boolean(selectedProjectId.value)),
});

const projects = computed(
  () => listQuery.data.value?.pages.flatMap((page) => page.infoLists) ?? []
);
const listLoading = computed(
  () => listQuery.isFetching.value && !listQuery.isFetchingNextPage.value
);
const listLoadingMore = computed(() => listQuery.isFetchingNextPage.value);
const hasMore = computed(() => Boolean(listQuery.hasNextPage.value));
const selectedProject = computed(() =>
  projects.value.find((item) => item.project_id === selectedProjectId.value)
);
const memoryDoc = computed(() => localDoc.value ?? detailQuery.data.value ?? null);
const detailLoading = computed(
  () => detailQuery.isFetching.value && !localDoc.value && Boolean(selectedProjectId.value)
);
const revisions = computed(() => revisionsQuery.data.value ?? []);
const revisionsLoading = computed(() => revisionsQuery.isFetching.value);

watch(
  () => detailQuery.dataUpdatedAt.value,
  () => {
    localDoc.value = null;
    conflict.value = false;
  }
);

watch(selectedProjectId, () => {
  localDoc.value = null;
  conflict.value = false;
  revisionVisible.value = false;
});

function formatTime(value: string) {
  return dayjs(value).format("MM-DD HH:mm");
}

function selectProject(projectId: string) {
  selectedProjectId.value = projectId;
}

async function reloadList() {
  const next = keyword.value.trim();
  if (searchKeyword.value === next) {
    await listQuery.refetch();
    return;
  }
  searchKeyword.value = next;
}

async function loadMore() {
  if (!hasMore.value || listLoadingMore.value) return;
  await listQuery.fetchNextPage();
}

async function loadDetail() {
  localDoc.value = null;
  conflict.value = false;
  await detailQuery.refetch();
}

async function invalidateProjectList() {
  await queryClient.invalidateQueries({ queryKey: [...memoryKeys.all, "projects"] });
}

async function handleSave(content: string) {
  const projectId = selectedProjectId.value;
  if (!projectId || !memoryDoc.value) return;

  saving.value = true;
  try {
    const next = await updateProjectMemoryApi({
      project_id: projectId,
      content,
      expected_version: memoryDoc.value.version,
    });
    localDoc.value = next;
    queryClient.setQueryData(memoryKeys.project(projectId), next);
    conflict.value = false;
    ElMessage.success("项目记忆已保存");
    await invalidateProjectList();
  } catch (error) {
    if (isMemoryVersionConflict(error)) {
      conflict.value = true;
    }
    ElMessage.error(resolveMemoryErrorMessage(error, "保存失败"));
  } finally {
    saving.value = false;
  }
}

async function handleDelete() {
  const projectId = selectedProjectId.value;
  if (!projectId || !memoryDoc.value?.exists) return;

  deleting.value = true;
  try {
    await deleteProjectMemoryApi({
      project_id: projectId,
      expected_version: memoryDoc.value.version,
    });
    deleteVisible.value = false;
    ElMessage.success("项目记忆已删除");
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: memoryKeys.project(projectId) }),
      invalidateProjectList(),
    ]);
  } catch (error) {
    if (isMemoryVersionConflict(error)) {
      conflict.value = true;
      deleteVisible.value = false;
    }
    ElMessage.error(resolveMemoryErrorMessage(error, "删除失败"));
  } finally {
    deleting.value = false;
  }
}

async function handleCompact() {
  const projectId = selectedProjectId.value;
  if (!projectId || !memoryDoc.value?.exists) return;

  compacting.value = true;
  try {
    const next = await compactProjectMemoryApi({
      project_id: projectId,
      expected_version: memoryDoc.value.version,
    });
    localDoc.value = next;
    queryClient.setQueryData(memoryKeys.project(projectId), next);
    ElMessage.success("已压缩");
    await invalidateProjectList();
  } catch (error) {
    if (isMemoryVersionConflict(error)) {
      conflict.value = true;
    }
    ElMessage.error(resolveMemoryErrorMessage(error, "压缩失败"));
  } finally {
    compacting.value = false;
  }
}

function openRevisions() {
  revisionVisible.value = true;
}

async function handleRestore(version: number) {
  const projectId = selectedProjectId.value;
  if (!projectId || !memoryDoc.value) return;

  restoringVersion.value = version;
  try {
    const next = await restoreProjectMemoryApi({
      project_id: projectId,
      version,
      expected_version: memoryDoc.value.version,
    });
    localDoc.value = next;
    queryClient.setQueryData(memoryKeys.project(projectId), next);
    conflict.value = false;
    revisionVisible.value = false;
    ElMessage.success(`已恢复到 v${version}`);
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: memoryKeys.projectRevisions(projectId) }),
      invalidateProjectList(),
    ]);
  } catch (error) {
    if (isMemoryVersionConflict(error)) {
      conflict.value = true;
      revisionVisible.value = false;
    }
    ElMessage.error(resolveMemoryErrorMessage(error, "恢复失败"));
  } finally {
    restoringVersion.value = null;
  }
}

const debouncedSearch = useDebounceFn(() => {
  searchKeyword.value = keyword.value.trim();
}, 300);

watch(keyword, () => {
  debouncedSearch();
});
</script>

<style scoped lang="scss">
.memory-project {
  display: grid;
  grid-template-columns: minmax(280px, 360px) minmax(0, 1fr);
  height: 100%;
  overflow: hidden;
  background: var(--bg-page);
}

.memory-project__list-panel,
.memory-project__detail {
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: var(--surface-bg);
}

.memory-project__list-panel {
  border-right: 1px solid var(--border-default);
}

.memory-project__list-head,
.memory-project__detail-head {
  flex-shrink: 0;
  padding: 20px 20px 14px;
  border-bottom: 1px solid var(--border-default);
}

.memory-project__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.memory-project__subtitle {
  margin: 6px 0 12px;
  font-size: 13px;
  color: var(--text-secondary);
}

.memory-project__search {
  width: 100%;
}

.memory-project__list {
  flex: 1;
  min-height: 0;
  padding: 8px 12px;
  margin: 0;
  overflow: auto;
  list-style: none;
}

.memory-project__item-btn {
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  padding: 10px 12px;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  transition: background var(--transition-fast);

  &:hover {
    background: var(--bg-subtle);
  }
}

.memory-project__item--active .memory-project__item-btn {
  background: var(--color-primary-bg);
}

.memory-project__item-top {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
}

.memory-project__item-name {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
}

.memory-project__badge {
  flex-shrink: 0;
  padding: 1px 8px;
  font-size: 11px;
  border-radius: 999px;

  &--on {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }

  &--off {
    color: var(--text-tertiary);
    background: var(--bg-muted);
  }
}

.memory-project__item-code {
  font-size: 12px;
  color: var(--text-tertiary);
}

.memory-project__item-preview {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-secondary);
}

.memory-project__item-time {
  font-size: 11px;
  color: var(--text-quaternary);
}

.memory-project__more {
  flex-shrink: 0;
  padding: 8px;
  text-align: center;
  border-top: 1px solid var(--border-default);
}

.memory-project__detail-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.memory-project__detail-sub {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.memory-project__editor {
  flex: 1;
  min-height: 0;
}

.memory-project__empty {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 32px 20px;
  margin: 12px;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}
</style>
