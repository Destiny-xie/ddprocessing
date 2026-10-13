<template>
  <div class="memory-global">
    <div class="memory-global__head">
      <div>
        <h2 class="memory-global__title">个人偏好</h2>
        <p class="memory-global__subtitle">
          跨项目生效的个人偏好与习惯，例如沟通方式、输出格式等。
        </p>
      </div>
    </div>

    <div v-if="disabled" class="memory-global__disabled">
      <el-empty description="记忆功能暂未启用" />
    </div>
    <MemoryEditor
      v-else
      class="memory-global__editor"
      :document="memoryDoc"
      :loading="loading"
      :saving="saving"
      :compacting="compacting"
      :conflict="conflict"
      placeholder="## 沟通偏好&#10;&#10;- 默认使用中文回答。&#10;- 先给结论，再展开说明。"
      @save="handleSave"
      @delete="deleteVisible = true"
      @compact="handleCompact"
      @reload="loadDocument"
      @open-revisions="openRevisions"
    />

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
      title="删除个人偏好"
      name="个人偏好"
      hint="删除后将立即停止注入对话上下文，可重新编写。"
      :loading="deleting"
      @confirm="handleDelete"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useQuery, useQueryClient } from "@tanstack/vue-query";
import { ElMessage } from "element-plus";
import {
  compactGlobalMemoryApi,
  deleteGlobalMemoryApi,
  fetchGlobalMemoryApi,
  fetchGlobalMemoryRevisionsApi,
  restoreGlobalMemoryApi,
  updateGlobalMemoryApi,
} from "@/api/memory";
import DeleteConfirmDialog from "@/components/DeleteConfirmDialog.vue";
import { memoryKeys } from "@/query/keys";
import type { UserMemoryDocument } from "@/types/memory";
import MemoryEditor from "./components/MemoryEditor.vue";
import MemoryRevisionDrawer from "./components/MemoryRevisionDrawer.vue";
import { isMemoryDisabledError, isMemoryVersionConflict, resolveMemoryErrorMessage } from "./utils";

const queryClient = useQueryClient();
const disabled = ref(false);
const conflict = ref(false);
const saving = ref(false);
const compacting = ref(false);
const deleting = ref(false);
const deleteVisible = ref(false);
const revisionVisible = ref(false);
const restoringVersion = ref<number | null>(null);
/** 乐观更新后的本地文档，优先于 query 缓存展示 */
const localDoc = ref<UserMemoryDocument | null>(null);

const documentQuery = useQuery({
  queryKey: memoryKeys.global(),
  queryFn: async () => {
    try {
      const doc = await fetchGlobalMemoryApi();
      disabled.value = false;
      return doc;
    } catch (error) {
      if (isMemoryDisabledError(error)) {
        disabled.value = true;
        return null;
      }
      ElMessage.error(resolveMemoryErrorMessage(error, "加载个人偏好失败"));
      throw error;
    }
  },
});

const revisionsQuery = useQuery({
  queryKey: memoryKeys.globalRevisions(),
  queryFn: async () => {
    try {
      const data = await fetchGlobalMemoryRevisionsApi();
      return data.infoLists;
    } catch (error) {
      ElMessage.error(resolveMemoryErrorMessage(error, "加载历史版本失败"));
      throw error;
    }
  },
  enabled: computed(() => revisionVisible.value),
});

const memoryDoc = computed(() => localDoc.value ?? documentQuery.data.value ?? null);
const loading = computed(() => documentQuery.isFetching.value && !localDoc.value);
const revisions = computed(() => revisionsQuery.data.value ?? []);
const revisionsLoading = computed(() => revisionsQuery.isFetching.value);

watch(
  () => documentQuery.data.value,
  () => {
    localDoc.value = null;
    conflict.value = false;
  }
);

async function loadDocument() {
  localDoc.value = null;
  conflict.value = false;
  await documentQuery.refetch();
}

async function handleSave(content: string) {
  if (!memoryDoc.value) return;
  saving.value = true;
  try {
    const next = await updateGlobalMemoryApi({
      content,
      expected_version: memoryDoc.value.version,
    });
    localDoc.value = next;
    queryClient.setQueryData(memoryKeys.global(), next);
    conflict.value = false;
    ElMessage.success("个人偏好已保存");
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
  if (!memoryDoc.value?.exists) return;
  deleting.value = true;
  try {
    await deleteGlobalMemoryApi({ expected_version: memoryDoc.value.version });
    deleteVisible.value = false;
    ElMessage.success("个人偏好已删除");
    await queryClient.invalidateQueries({ queryKey: memoryKeys.global() });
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
  if (!memoryDoc.value?.exists) return;
  compacting.value = true;
  try {
    const next = await compactGlobalMemoryApi({
      expected_version: memoryDoc.value.version,
    });
    localDoc.value = next;
    queryClient.setQueryData(memoryKeys.global(), next);
    ElMessage.success("已压缩");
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
  if (!memoryDoc.value) return;
  restoringVersion.value = version;
  try {
    const next = await restoreGlobalMemoryApi({
      version,
      expected_version: memoryDoc.value.version,
    });
    localDoc.value = next;
    queryClient.setQueryData(memoryKeys.global(), next);
    conflict.value = false;
    revisionVisible.value = false;
    ElMessage.success(`已恢复到 v${version}`);
    await queryClient.invalidateQueries({ queryKey: memoryKeys.globalRevisions() });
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
</script>

<style scoped lang="scss">
.memory-global {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  background: var(--surface-bg);
}

.memory-global__head {
  flex-shrink: 0;
  padding: 20px 20px 0;
}

.memory-global__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.memory-global__subtitle {
  margin: 6px 0 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--text-secondary);
}

.memory-global__editor {
  flex: 1;
  min-height: 0;
}

.memory-global__disabled {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
}
</style>
