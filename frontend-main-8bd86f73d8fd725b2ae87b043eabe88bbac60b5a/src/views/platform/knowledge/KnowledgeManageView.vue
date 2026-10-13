<template>
  <div class="kb-manage">
    <KnowledgeLibraryPanel
      class="kb-manage__library"
      :bases="bases"
      :selected-id="selectedBaseId"
      :loading="basesLoading"
      :loading-more="basesLoadingMore"
      :has-more="basesHasMore"
      @create="openCreate"
      @select="selectBase"
      @action="handleBaseAction"
      @load-more="loadMoreBases"
    />
    <KnowledgeFolderPanel
      class="kb-manage__folder"
      :knowledge-base-id="selectedBaseId"
      :folders="folders"
      :selected-folder-id="selectedFolderId"
      :loading="foldersLoading"
      @create="handleCreateFolder"
      @select="selectFolder"
      @action="handleFolderAction"
    />
    <KnowledgeDocumentPanel
      class="kb-manage__docs"
      :title="docsTitle"
      :knowledge-base-id="selectedBaseId"
      :documents="documents"
      :selected-id="selectedDocument?.id"
      :total="docsTotal"
      :loading="docsLoading"
      :loading-more="docsLoadingMore"
      :has-more="docsHasMore"
      :uploading="uploading"
      @upload="handleUpload"
      @select="selectDocument"
      @reprocess="handleReprocess"
      @delete="handleDelete"
      @load-more="loadMoreDocuments"
    />
    <KnowledgeDetailPanel
      class="kb-manage__detail"
      :document="selectedDocument"
      :status="selectedStatus"
      :ingestion="selectedDocument?.ingestion"
      :active-version="selectedVersion"
      :tree-nodes="treeNodes"
      :tree-loading="treeLoading"
      @load-tree="loadTree"
    />

    <KnowledgeCreateDialog
      v-model="dialogVisible"
      :editing="editingBase"
      @success="handleDialogSuccess"
    />

    <el-dialog
      v-model="folderNameDialogVisible"
      :title="folderNameDialogMode === 'create' ? '新建目录' : '重命名目录'"
      width="400px"
      align-center
      destroy-on-close
    >
      <el-form
        label-position="top"
        hide-required-asterisk
        @submit.prevent="confirmFolderNameDialog"
      >
        <el-form-item :label="folderNameDialogLabel">
          <el-input
            v-model="folderNameInput"
            placeholder="请输入目录名称"
            clearable
            maxlength="64"
            @keyup.enter="confirmFolderNameDialog"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="folderNameDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="folderNameSubmitting" @click="confirmFolderNameDialog">
          {{ folderNameDialogMode === "create" ? "创建" : "保存" }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="moveDialogVisible"
      title="移动目录"
      width="400px"
      align-center
      destroy-on-close
    >
      <el-form label-position="top" hide-required-asterisk>
        <el-form-item :label="`将「${movingFolder?.name ?? ''}」移动到`">
          <el-select v-model="moveTargetParentId" filterable placeholder="选择目标父目录">
            <el-option label="根目录" :value="KNOWLEDGE_FOLDER_ROOT_ID" />
            <el-option
              v-for="item in moveParentOptions"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="moveDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="moving" @click="confirmMoveFolder">移动</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/vue-query";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  createKnowledgeFolderApi,
  deleteKnowledgeDocumentApi,
  deleteKnowledgeFolderApi,
  fetchKnowledgeBaseDetailApi,
  fetchKnowledgeDocumentDetailApi,
  fetchKnowledgeDocumentListApi,
  fetchKnowledgeDocumentTreeApi,
  fetchKnowledgeFolderListApi,
  reprocessKnowledgeDocumentApi,
  updateKnowledgeFolderApi,
} from "@/api/knowledge";
import { useKnowledgeBases } from "@/composables/useKnowledgeBases";
import {
  isIngestionReady,
  isIngestionSummaryReady,
  isIngestionSummaryTerminal,
  useKnowledgeIngestion,
} from "@/composables/useKnowledgeIngestion";
import { knowledgeKeys } from "@/query/keys";
import type {
  KnowledgeBase,
  KnowledgeDocumentListItem,
  KnowledgeDocumentVersion,
  KnowledgeFolder,
} from "@/types/knowledge";
import KnowledgeCreateDialog from "./components/KnowledgeCreateDialog.vue";
import KnowledgeDetailPanel from "./components/KnowledgeDetailPanel.vue";
import KnowledgeDocumentPanel from "./components/KnowledgeDocumentPanel.vue";
import KnowledgeFolderPanel from "./components/KnowledgeFolderPanel.vue";
import KnowledgeLibraryPanel from "./components/KnowledgeLibraryPanel.vue";
import { KNOWLEDGE_FOLDER_ROOT_ID, KNOWLEDGE_PAGE_SIZE } from "./constants";

const queryClient = useQueryClient();

const {
  bases,
  loading: basesLoading,
  loadingMore: basesLoadingMore,
  hasMore: basesHasMore,
  loadBases,
  loadMore: loadMoreBases,
} = useKnowledgeBases();

const selectedBaseId = ref("");
/** null=全部；ROOT_ID=根目录；其它=folder id */
const selectedFolderId = ref<string | null>(null);
const selectedDocument = ref<KnowledgeDocumentListItem | null>(null);
const selectedVersion = ref<KnowledgeDocumentVersion | null>(null);
const dialogVisible = ref(false);
const editingBase = ref<KnowledgeBase | null>(null);
const folderNameDialogVisible = ref(false);
const folderNameDialogMode = ref<"create" | "rename">("create");
const folderNameInput = ref("");
const folderNameSubmitting = ref(false);
const renamingFolder = ref<KnowledgeFolder | null>(null);
const moveDialogVisible = ref(false);
const movingFolder = ref<KnowledgeFolder | null>(null);
const moveTargetParentId = ref(KNOWLEDGE_FOLDER_ROOT_ID);
const moving = ref(false);

const { uploading, statusMap, uploadDocument, watchDocument, stopWatching, dispose } =
  useKnowledgeIngestion();

const docsFolderKey = computed(() => {
  if (selectedFolderId.value === null) return "all";
  if (selectedFolderId.value === KNOWLEDGE_FOLDER_ROOT_ID) return "root";
  return selectedFolderId.value;
});

const uploadFolderId = computed(() => {
  if (!selectedFolderId.value || selectedFolderId.value === KNOWLEDGE_FOLDER_ROOT_ID) return null;
  return selectedFolderId.value;
});

/** 新建目录的父级：在某子目录下时挂到该目录，否则挂到根 */
const createFolderParentId = computed(() => uploadFolderId.value);

const foldersQuery = useQuery({
  queryKey: computed(() => knowledgeKeys.folders(selectedBaseId.value)),
  queryFn: async () => {
    try {
      return await fetchKnowledgeFolderListApi({
        knowledge_base_id: selectedBaseId.value,
        recursive: true,
      });
    } catch (error) {
      ElMessage.error(error instanceof Error ? error.message : "加载目录失败");
      throw error;
    }
  },
  enabled: computed(() => Boolean(selectedBaseId.value)),
});

const documentsQuery = useInfiniteQuery({
  queryKey: computed(() => knowledgeKeys.documents(selectedBaseId.value, docsFolderKey.value)),
  queryFn: async ({ pageParam }) => {
    const isAll = selectedFolderId.value === null;
    try {
      return await fetchKnowledgeDocumentListApi({
        knowledge_base_id: selectedBaseId.value,
        ...(isAll ? { recursive: true } : { folder_id: uploadFolderId.value, recursive: false }),
        pageNumber: pageParam,
        pageSize: KNOWLEDGE_PAGE_SIZE,
      });
    } catch (error) {
      ElMessage.error(error instanceof Error ? error.message : "加载文档失败");
      throw error;
    }
  },
  initialPageParam: 1,
  getNextPageParam: (lastPage, allPages) => {
    const loaded = allPages.reduce((sum, page) => sum + page.infoLists.length, 0);
    if (loaded < Number(lastPage.totalNumber)) return lastPage.pageNumber + 1;
    return undefined;
  },
  enabled: computed(() => Boolean(selectedBaseId.value)),
  refetchInterval: (query) => {
    const pages = query.state.data?.pages;
    if (!pages?.length) return false;
    const hasPending = pages.some((page) =>
      page.infoLists.some((doc) => doc.ingestion && !isIngestionSummaryTerminal(doc.ingestion))
    );
    return hasPending ? 2500 : false;
  },
});

const detailQuery = useQuery({
  queryKey: computed(() => knowledgeKeys.documentDetail(selectedDocument.value?.id ?? "")),
  queryFn: async () => {
    try {
      return await fetchKnowledgeDocumentDetailApi(selectedDocument.value!.id);
    } catch (error) {
      ElMessage.error(error instanceof Error ? error.message : "加载文档详情失败");
      throw error;
    }
  },
  enabled: computed(() => Boolean(selectedDocument.value?.id)),
});

const selectedStatus = computed(() =>
  selectedDocument.value ? (statusMap.value[selectedDocument.value.id] ?? null) : null
);

const treeQuery = useQuery({
  queryKey: computed(() => knowledgeKeys.documentTree(selectedDocument.value?.id ?? "")),
  queryFn: async () => {
    try {
      return await fetchKnowledgeDocumentTreeApi(selectedDocument.value!.id);
    } catch (error) {
      ElMessage.error(error instanceof Error ? error.message : "加载文档结构失败");
      throw error;
    }
  },
  enabled: computed(() => {
    if (!selectedDocument.value?.id) return false;
    if (isIngestionSummaryReady(selectedDocument.value.ingestion)) return true;
    return isIngestionReady(selectedStatus.value);
  }),
});

const folders = computed(() => foldersQuery.data.value ?? []);
const foldersLoading = computed(() => foldersQuery.isFetching.value);
const documents = computed(
  () => documentsQuery.data.value?.pages.flatMap((page) => page.infoLists) ?? []
);
const docsTotal = computed(() => Number(documentsQuery.data.value?.pages.at(-1)?.totalNumber ?? 0));
const docsLoading = computed(() => documentsQuery.isLoading.value);
const docsLoadingMore = computed(() => documentsQuery.isFetchingNextPage.value);
const docsHasMore = computed(() => Boolean(documentsQuery.hasNextPage.value));
const treeNodes = computed(() => treeQuery.data.value?.nodes ?? []);
const treeLoading = computed(() => treeQuery.isFetching.value);

const selectedBase = computed(() => bases.value.find((item) => item.id === selectedBaseId.value));

const docsTitle = computed(() => {
  if (!selectedBase.value) return "文档";
  if (!selectedFolderId.value) return `${selectedBase.value.name} · 全部`;
  if (selectedFolderId.value === KNOWLEDGE_FOLDER_ROOT_ID)
    return `${selectedBase.value.name} · 根目录`;
  const folder = folders.value.find((item) => item.id === selectedFolderId.value);
  return `${selectedBase.value.name} · ${folder?.name ?? "目录"}`;
});

const folderNameDialogLabel = computed(() => {
  if (folderNameDialogMode.value === "rename") return "目录名称";
  const parentName = createFolderParentId.value
    ? folders.value.find((item) => item.id === createFolderParentId.value)?.name
    : null;
  return parentName ? `将在「${parentName}」下创建` : "目录名称";
});

const moveParentOptions = computed(() => {
  if (!movingFolder.value) return folders.value;
  const blocked = collectDescendantIds(movingFolder.value.id, folders.value);
  blocked.add(movingFolder.value.id);
  return folders.value.filter((item) => !blocked.has(item.id));
});

function collectDescendantIds(folderId: string, all: KnowledgeFolder[]) {
  const ids = new Set<string>();
  const queue = [folderId];
  while (queue.length) {
    const current = queue.shift()!;
    for (const item of all) {
      if (item.parent_folder_id === current && !ids.has(item.id)) {
        ids.add(item.id);
        queue.push(item.id);
      }
    }
  }
  return ids;
}

async function invalidateFolders() {
  if (!selectedBaseId.value) return;
  await queryClient.invalidateQueries({
    queryKey: knowledgeKeys.folders(selectedBaseId.value),
  });
}

async function invalidateDocuments() {
  if (!selectedBaseId.value) return;
  await queryClient.invalidateQueries({
    queryKey: knowledgeKeys.documentsPrefix(selectedBaseId.value),
  });
}

watch(
  bases,
  (list) => {
    if (!list.length) {
      selectedBaseId.value = "";
      return;
    }
    if (!list.some((item) => item.id === selectedBaseId.value)) {
      selectedBaseId.value = list[0].id;
    }
  },
  { immediate: true }
);

watch(documents, (list) => {
  if (selectedDocument.value) {
    const latest = list.find((item) => item.id === selectedDocument.value?.id);
    if (!latest) {
      selectedDocument.value = null;
      selectedVersion.value = null;
    } else {
      selectedDocument.value = latest;
    }
  }
});

watch(
  () => selectedDocument.value?.id,
  (id, prevId) => {
    if (prevId) stopWatching(prevId);
    if (id) watchDocument(id);
  }
);

watch(
  () => detailQuery.data.value,
  (detail) => {
    if (!detail || selectedDocument.value?.id !== detail.document.id) return;
    selectedDocument.value = {
      ...selectedDocument.value,
      ...detail.document,
    };
    selectedVersion.value = detail.active_version;
  }
);

watch(selectedBaseId, () => {
  selectedDocument.value = null;
  selectedVersion.value = null;
});

async function loadMoreDocuments() {
  if (!selectedBaseId.value || !docsHasMore.value || docsLoading.value || docsLoadingMore.value) {
    return;
  }
  await documentsQuery.fetchNextPage();
}

function selectBase(id: string) {
  selectedBaseId.value = id;
  selectedFolderId.value = null;
}

function selectFolder(folderId: string | null) {
  selectedFolderId.value = folderId;
}

function selectDocument(doc: KnowledgeDocumentListItem | null) {
  selectedDocument.value = doc;
  selectedVersion.value = null;
}

function loadTree() {
  if (!selectedDocument.value) return;
  return treeQuery.refetch();
}

async function handleUpload(file: File) {
  if (!selectedBaseId.value) return;
  try {
    const doc = await uploadDocument({
      knowledgeBaseId: selectedBaseId.value,
      file,
      folderId: uploadFolderId.value,
    });
    ElMessage.success(`已上传：${doc.name}`);
    await invalidateDocuments();
    const next = documents.value.find((item) => item.id === doc.id);
    selectDocument(next ?? { ...doc, ingestion: null });
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "上传失败");
  }
}

async function handleReprocess(doc: KnowledgeDocumentListItem) {
  try {
    await reprocessKnowledgeDocumentApi(doc.id);
    await Promise.all([
      invalidateDocuments(),
      queryClient.invalidateQueries({
        queryKey: knowledgeKeys.documentStatus(doc.id),
      }),
    ]);
    if (selectedDocument.value?.id === doc.id) {
      watchDocument(doc.id);
    }
    ElMessage.success("已重新提交处理");
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "重处理失败");
  }
}

async function handleDelete(doc: KnowledgeDocumentListItem) {
  try {
    await ElMessageBox.confirm(`确认删除「${doc.name}」？删除后不可恢复。`, "删除文档", {
      type: "warning",
      confirmButtonText: "删除",
      cancelButtonText: "取消",
    });
    await deleteKnowledgeDocumentApi(doc.id);
    ElMessage.success("已删除");
    if (selectedDocument.value?.id === doc.id) {
      selectedDocument.value = null;
      selectedVersion.value = null;
    }
    await invalidateDocuments();
  } catch (error) {
    if (error === "cancel" || error === "close") return;
    ElMessage.error(error instanceof Error ? error.message : "删除失败");
  }
}

function handleCreateFolder() {
  if (!selectedBaseId.value) return;
  folderNameDialogMode.value = "create";
  renamingFolder.value = null;
  folderNameInput.value = "";
  folderNameDialogVisible.value = true;
}

async function confirmFolderNameDialog() {
  const name = folderNameInput.value.trim();
  if (!name) {
    ElMessage.warning("名称不能为空");
    return;
  }

  folderNameSubmitting.value = true;
  try {
    if (folderNameDialogMode.value === "create") {
      if (!selectedBaseId.value) return;
      await createKnowledgeFolderApi({
        knowledge_base_id: selectedBaseId.value,
        name,
        parent_folder_id: createFolderParentId.value,
      });
      ElMessage.success("目录已创建");
    } else if (renamingFolder.value) {
      await updateKnowledgeFolderApi({ folder_id: renamingFolder.value.id, name });
      ElMessage.success("已重命名");
    }
    folderNameDialogVisible.value = false;
    await invalidateFolders();
  } catch (error) {
    ElMessage.error(
      error instanceof Error
        ? error.message
        : folderNameDialogMode.value === "create"
          ? "创建目录失败"
          : "重命名失败"
    );
  } finally {
    folderNameSubmitting.value = false;
  }
}

async function handleFolderAction(command: string, folder: KnowledgeFolder) {
  if (command === "rename") {
    folderNameDialogMode.value = "rename";
    renamingFolder.value = folder;
    folderNameInput.value = folder.name;
    folderNameDialogVisible.value = true;
    return;
  }

  if (command === "move") {
    movingFolder.value = folder;
    moveTargetParentId.value = folder.parent_folder_id ?? KNOWLEDGE_FOLDER_ROOT_ID;
    moveDialogVisible.value = true;
    return;
  }

  if (command === "delete") {
    try {
      await ElMessageBox.confirm(`确认删除目录「${folder.name}」？`, "删除目录", {
        type: "warning",
        confirmButtonText: "删除",
        cancelButtonText: "取消",
      });
      await deleteKnowledgeFolderApi(folder.id);
      ElMessage.success("已删除");
      if (selectedFolderId.value === folder.id) {
        selectedFolderId.value = null;
      }
      await Promise.all([invalidateFolders(), invalidateDocuments()]);
    } catch (error) {
      if (error === "cancel" || error === "close") return;
      ElMessage.error(error instanceof Error ? error.message : "删除目录失败");
    }
  }
}

async function confirmMoveFolder() {
  if (!movingFolder.value) return;
  moving.value = true;
  try {
    await updateKnowledgeFolderApi({
      folder_id: movingFolder.value.id,
      parent_folder_id:
        moveTargetParentId.value === KNOWLEDGE_FOLDER_ROOT_ID ? null : moveTargetParentId.value,
    });
    ElMessage.success("目录已移动");
    moveDialogVisible.value = false;
    movingFolder.value = null;
    await invalidateFolders();
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "移动失败");
  } finally {
    moving.value = false;
  }
}

function openCreate() {
  editingBase.value = null;
  dialogVisible.value = true;
}

async function handleBaseAction(command: string, kb: KnowledgeBase) {
  if (command !== "edit") return;
  try {
    editingBase.value = await fetchKnowledgeBaseDetailApi(kb.id);
  } catch {
    editingBase.value = kb;
  }
  dialogVisible.value = true;
}

async function handleDialogSuccess(kb: KnowledgeBase) {
  await loadBases();
  selectedBaseId.value = kb.id;
  selectedFolderId.value = null;
  editingBase.value = null;
}

watch(selectedStatus, (status) => {
  if (status?.active_version) {
    selectedVersion.value = status.active_version;
  }
});

onBeforeUnmount(() => {
  dispose();
});
</script>

<style scoped lang="scss">
.kb-manage {
  display: grid;
  grid-template-columns: 200px 168px minmax(0, 1.5fr) minmax(260px, 300px);
  height: 100%;
  overflow: hidden;
  background: var(--bg-page);
}

.kb-manage__library,
.kb-manage__folder,
.kb-manage__docs,
.kb-manage__detail {
  min-height: 0;
}

@media (max-width: 1280px) {
  .kb-manage {
    grid-template-columns: 180px 148px minmax(0, 1fr) minmax(240px, 280px);
  }
}

@media (max-width: 1024px) {
  .kb-manage {
    grid-template-columns: 168px minmax(0, 1fr) minmax(220px, 260px);
  }

  .kb-manage__folder {
    display: none;
  }
}
</style>
