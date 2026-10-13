<template>
  <section class="kb-library">
    <div class="kb-library__head">
      <div>
        <h2 class="kb-library__title">我的知识库</h2>
        <p class="kb-library__subtitle">管理个人资料并用于问答</p>
      </div>
      <el-button type="primary" size="small" @click="emit('create')">
        <el-icon class="kb-library__btn-icon"><Plus /></el-icon>
        新建
      </el-button>
    </div>

    <div v-if="!bases.length && !loading" class="kb-library__empty">暂无知识库，先创建一个</div>
    <ul v-else v-loading="loading" class="kb-library__list">
      <li
        v-for="item in bases"
        :key="item.id"
        class="kb-library__item"
        :class="{ 'kb-library__item--active': item.id === selectedId }"
      >
        <button type="button" class="kb-library__btn" @click="emit('select', item.id)">
          <span class="kb-library__name">{{ item.name }}</span>
          <span v-if="item.description" class="kb-library__desc">{{ item.description }}</span>
        </button>
        <el-dropdown trigger="click" @command="(cmd: string) => emit('action', cmd, item)">
          <button type="button" class="kb-library__more" @click.stop>
            <el-icon><MoreFilled /></el-icon>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="edit" :icon="EditPen">编辑</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </li>
      <li v-if="hasMore" class="kb-library__load-more">
        <el-button text type="primary" :loading="loadingMore" @click="emit('load-more')">
          加载更多
        </el-button>
      </li>
    </ul>
  </section>
</template>

<script setup lang="ts">
import { EditPen, MoreFilled, Plus } from "@element-plus/icons-vue";
import type { KnowledgeBase } from "@/types/knowledge";

defineProps<{
  bases: KnowledgeBase[];
  selectedId: string;
  loading?: boolean;
  loadingMore?: boolean;
  hasMore?: boolean;
}>();

const emit = defineEmits<{
  create: [];
  select: [id: string];
  action: [command: string, kb: KnowledgeBase];
  "load-more": [];
}>();
</script>

<style scoped lang="scss">
.kb-library {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  min-height: 0;
  background: var(--surface-bg);
  border-right: 1px solid var(--border-default);
}

.kb-library__head {
  display: flex;
  flex-shrink: 0;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 12px 10px;
  border-bottom: 1px solid var(--border-default);
}

.kb-library__title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.kb-library__subtitle {
  display: none;
}

.kb-library__btn-icon {
  margin-right: 4px;
}

.kb-library__list {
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
}

.kb-library__item {
  display: flex;
  flex-shrink: 0;
  gap: 4px;
  align-items: stretch;
  width: 100%;
  border-radius: var(--radius-md);

  &--active {
    background: var(--color-primary-bg);
  }
}

.kb-library__btn {
  display: flex;
  flex: 1 1 0;
  flex-direction: column;
  gap: 2px;
  width: 100%;
  min-width: 0;
  padding: 10px 10px;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);

  &:hover {
    background: var(--bg-subtle);
  }
}

.kb-library__item--active .kb-library__btn:hover {
  background: transparent;
}

.kb-library__name {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
}

.kb-library__desc {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 11px;
  color: var(--text-tertiary);
  white-space: nowrap;
}

.kb-library__more {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 32px;
  margin: 4px 4px 4px 0;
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

.kb-library__empty {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 32px 16px;
  margin: 8px;
  font-size: 13px;
  color: var(--text-tertiary);
  text-align: center;
  background: var(--bg-muted);
  border: 1px dashed var(--border-default);
  border-radius: var(--radius-md);
}

.kb-library__load-more {
  display: flex;
  flex-shrink: 0;
  justify-content: center;
  padding: 8px 0 4px;
}
</style>
