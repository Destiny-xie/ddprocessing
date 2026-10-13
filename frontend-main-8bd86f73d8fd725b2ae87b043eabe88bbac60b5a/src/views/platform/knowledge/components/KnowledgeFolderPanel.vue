<template>
  <section class="kb-folder">
    <div class="kb-folder__head">
      <h3 class="kb-folder__title">目录</h3>
      <el-button text type="primary" :disabled="!knowledgeBaseId" @click="emit('create')">
        新建
      </el-button>
    </div>

    <div v-if="!knowledgeBaseId" class="kb-folder__empty">请先选择知识库</div>
    <ul v-else v-loading="loading" class="kb-folder__list">
      <li>
        <button
          type="button"
          class="kb-folder__item"
          :class="{ 'kb-folder__item--active': !selectedFolderId }"
          @click="emit('select', null)"
        >
          <el-icon><Folder /></el-icon>
          <span>全部文档</span>
        </button>
      </li>
      <li>
        <button
          type="button"
          class="kb-folder__item"
          :class="{ 'kb-folder__item--active': selectedFolderId === ROOT_ID }"
          @click="emit('select', ROOT_ID)"
        >
          <el-icon><FolderOpened /></el-icon>
          <span>根目录</span>
        </button>
      </li>
      <li v-for="item in flatFolders" :key="item.folder.id">
        <button
          type="button"
          class="kb-folder__item"
          :class="{ 'kb-folder__item--active': selectedFolderId === item.folder.id }"
          :style="{ paddingLeft: `${10 + item.depth * 14}px` }"
          @click="emit('select', item.folder.id)"
        >
          <el-icon><Folder /></el-icon>
          <span class="kb-folder__name">{{ item.folder.name }}</span>
        </button>
        <el-dropdown trigger="click" @command="onAction($event, item.folder)">
          <button type="button" class="kb-folder__more" @click.stop>
            <el-icon><MoreFilled /></el-icon>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="rename" :icon="EditPen">重命名</el-dropdown-item>
              <el-dropdown-item command="move" :icon="Rank">移动</el-dropdown-item>
              <el-dropdown-item command="delete" class="is-danger" :icon="Delete" divided>
                删除
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { Delete, EditPen, Folder, FolderOpened, MoreFilled, Rank } from "@element-plus/icons-vue";
import type { KnowledgeFolder } from "@/types/knowledge";
import { KNOWLEDGE_FOLDER_ROOT_ID } from "../constants";

const props = defineProps<{
  knowledgeBaseId: string;
  folders: KnowledgeFolder[];
  selectedFolderId: string | null;
  loading?: boolean;
}>();

const emit = defineEmits<{
  create: [];
  select: [folderId: string | null];
  action: [command: string, folder: KnowledgeFolder];
}>();

const ROOT_ID = KNOWLEDGE_FOLDER_ROOT_ID;

function onAction(command: string | number | object, folder: KnowledgeFolder) {
  emit("action", String(command), folder);
}

const flatFolders = computed(() => {
  const byParent = new Map<string | null, KnowledgeFolder[]>();
  const idSet = new Set(props.folders.map((item) => item.id));

  for (const folder of props.folders) {
    const parentId =
      folder.parent_folder_id && idSet.has(folder.parent_folder_id)
        ? folder.parent_folder_id
        : null;
    const list = byParent.get(parentId) ?? [];
    list.push(folder);
    byParent.set(parentId, list);
  }

  for (const list of byParent.values()) {
    list.sort((a, b) => a.sort_order - b.sort_order || a.name.localeCompare(b.name, "zh-CN"));
  }

  const result: { folder: KnowledgeFolder; depth: number }[] = [];
  function walk(parentId: string | null, depth: number) {
    for (const folder of byParent.get(parentId) ?? []) {
      result.push({ folder, depth });
      walk(folder.id, depth + 1);
    }
  }
  walk(null, 0);
  return result;
});
</script>

<style scoped lang="scss">
.kb-folder {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  min-height: 0;
  background: var(--surface-bg);
  border-right: 1px solid var(--border-default);
}

.kb-folder__head {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  border-bottom: 1px solid var(--border-default);
}

.kb-folder__title {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-folder__list {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  min-height: 0;
  padding: 8px;
  margin: 0;
  overflow: auto;
  list-style: none;

  > li {
    display: flex;
    flex-shrink: 0;
    gap: 2px;
    align-items: stretch;
    width: 100%;
  }
}

.kb-folder__item {
  display: flex;
  flex: 1 1 0;
  gap: 8px;
  align-items: center;
  width: 100%;
  min-width: 0;
  padding: 8px 10px;
  font-size: 13px;
  color: var(--text-secondary);
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);

  &:hover {
    background: var(--bg-subtle);
  }

  &--active {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }
}

.kb-folder__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kb-folder__more {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 28px;
  margin: 2px 0;
  color: var(--text-tertiary);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);

  &:hover {
    color: var(--text-secondary);
    background: var(--bg-subtle);
  }
}

.kb-folder__empty {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  margin: 8px;
  font-size: 12px;
  color: var(--text-tertiary);
  text-align: center;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}
</style>
