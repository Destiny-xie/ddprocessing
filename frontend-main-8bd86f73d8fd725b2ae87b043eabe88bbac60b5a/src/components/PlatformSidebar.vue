<template>
  <aside class="platform-sidebar" :class="{ 'platform-sidebar--collapsed': collapsed }">
    <div class="platform-sidebar__brand">
      <img :src="`${baseUrl}logo.png`" alt="" class="platform-sidebar__logo" />
      <span v-show="!collapsed" class="platform-sidebar__brand-text">北斗天枢 · 数智地质人</span>
    </div>

    <nav class="platform-sidebar__nav">
      <a
        href="javascript:void(0)"
        class="platform-sidebar__nav-item"
        @click.prevent="handleNewConversationClick"
      >
        <el-icon><Plus /></el-icon>
        <span v-show="!collapsed">新会话</span>
      </a>
      <a
        href="javascript:void(0)"
        class="platform-sidebar__nav-item"
        :class="{ 'platform-sidebar__nav-item--active': route.name === 'ArtifactCenter' }"
        @click.prevent="goArtifacts"
      >
        <el-icon><Box /></el-icon>
        <span v-show="!collapsed">成果中心</span>
      </a>
      <a
        href="javascript:void(0)"
        class="platform-sidebar__nav-item"
        :class="{ 'platform-sidebar__nav-item--active': isKnowledgeRoute }"
        @click.prevent="goKnowledge"
      >
        <el-icon><Collection /></el-icon>
        <span v-show="!collapsed">知识库</span>
      </a>
      <a
        href="javascript:void(0)"
        class="platform-sidebar__nav-item"
        :class="{ 'platform-sidebar__nav-item--active': isMemoryRoute }"
        @click.prevent="goMemory"
      >
        <el-icon><Memo /></el-icon>
        <span v-show="!collapsed">记忆中心</span>
      </a>
    </nav>

    <div
      v-show="!collapsed"
      v-loading="projectStore.projectsLoading || projectStore.conversationsLoading"
      class="platform-sidebar__section"
    >
      <!-- 项目：真实项目铺开，会话挂在项目下 -->
      <div class="platform-sidebar__section-head">
        <h3 class="platform-sidebar__section-title">项目</h3>
        <button type="button" class="platform-sidebar__section-action" @click="openCreateProject">
          <el-icon><Plus /></el-icon>
          新建
        </button>
      </div>

      <div class="platform-sidebar__tree">
        <div
          v-for="project in sortedProjects"
          :key="project.id"
          class="platform-sidebar__group"
          :class="{
            'platform-sidebar__group--active': project.id === projectStore.currentProjectId,
          }"
        >
          <div class="platform-sidebar__group-head">
            <button
              type="button"
              class="platform-sidebar__group-toggle"
              :aria-expanded="isExpanded(project.id)"
              @click="toggleExpanded(project.id)"
            >
              <el-icon>
                <component :is="isExpanded(project.id) ? ArrowDown : ArrowRight" />
              </el-icon>
            </button>
            <button
              type="button"
              class="platform-sidebar__group-main"
              @click="handleSelectProject(project.id)"
            >
              <el-icon class="platform-sidebar__group-icon"><Folder /></el-icon>
              <span class="platform-sidebar__group-name">{{ project.name }}</span>
              <span class="platform-sidebar__group-count">
                {{ projectStore.conversationCountOf(project.id) }}
              </span>
            </button>
            <el-dropdown trigger="click" @click.stop>
              <button type="button" class="platform-sidebar__group-more" @click.stop>
                <el-icon><MoreFilled /></el-icon>
              </button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item :icon="Plus" @click="handleNewUnderProject(project.id)">
                    新会话
                  </el-dropdown-item>
                  <el-dropdown-item :icon="EditPen" @click="openEditProject(project)">
                    编辑项目
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>

          <ul v-show="isExpanded(project.id)" class="platform-sidebar__thread-list">
            <li
              v-if="!projectStore.conversationsOf(project.id).length"
              class="platform-sidebar__thread-empty"
            >
              暂无会话
            </li>
            <li
              v-for="conversation in projectStore.conversationsOf(project.id)"
              :key="conversation.id"
              class="platform-sidebar__thread-item"
              :class="{
                'platform-sidebar__thread-item--active': isConversationActive(conversation.id),
              }"
            >
              <button
                type="button"
                class="platform-sidebar__thread-main"
                @click="handleSelectConversation(conversation)"
              >
                <span class="platform-sidebar__thread-name">
                  {{ conversation.title || "未命名会话" }}
                </span>
                <span class="platform-sidebar__thread-meta">
                  <span
                    v-if="conversation.bound_professional_agent"
                    class="platform-sidebar__thread-bound"
                    :title="`已绑定：${conversation.bound_professional_agent.name}`"
                  >
                    {{ conversation.bound_professional_agent.name }}
                  </span>
                  <span class="platform-sidebar__thread-time">
                    {{ formatRelativeTime(conversation.updated_at) }}
                  </span>
                </span>
              </button>
              <el-dropdown trigger="click" popper-class="platform-sidebar-dropdown" @click.stop>
                <button type="button" class="platform-sidebar__thread-more" @click.stop>
                  <el-icon><MoreFilled /></el-icon>
                </button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item :icon="EditPen" @click="openEditConversation(conversation)">
                      重命名
                    </el-dropdown-item>
                    <el-dropdown-item
                      divided
                      class="is-danger"
                      :icon="Delete"
                      @click="openDeleteConfirm(conversation)"
                    >
                      删除
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </li>
          </ul>
        </div>

        <div
          v-if="!sortedProjects.length && !projectStore.projectsLoading"
          class="platform-sidebar__empty"
        >
          <p>还没有项目</p>
          <button type="button" class="platform-sidebar__empty-action" @click="openCreateProject">
            创建项目
          </button>
        </div>
      </div>

      <!-- 独立会话：扁平列表，不造「无项目」分组 -->
      <div class="platform-sidebar__section-head platform-sidebar__section-head--spaced">
        <h3 class="platform-sidebar__section-title">会话</h3>
      </div>

      <ul class="platform-sidebar__flat-list">
        <li
          v-if="!projectStore.independentConversations.length && !projectStore.conversationsLoading"
          class="platform-sidebar__thread-empty"
        >
          暂无独立会话
        </li>
        <li
          v-for="conversation in projectStore.independentConversations"
          :key="conversation.id"
          class="platform-sidebar__thread-item"
          :class="{
            'platform-sidebar__thread-item--active': isConversationActive(conversation.id),
          }"
        >
          <button
            type="button"
            class="platform-sidebar__thread-main"
            @click="handleSelectConversation(conversation)"
          >
            <span class="platform-sidebar__thread-name">
              {{ conversation.title || "未命名会话" }}
            </span>
            <span class="platform-sidebar__thread-meta">
              <span
                v-if="conversation.bound_professional_agent"
                class="platform-sidebar__thread-bound"
                :title="`已绑定：${conversation.bound_professional_agent.name}`"
              >
                {{ conversation.bound_professional_agent.name }}
              </span>
              <span class="platform-sidebar__thread-time">
                {{ formatRelativeTime(conversation.updated_at) }}
              </span>
            </span>
          </button>
          <el-dropdown trigger="click" popper-class="platform-sidebar-dropdown" @click.stop>
            <button type="button" class="platform-sidebar__thread-more" @click.stop>
              <el-icon><MoreFilled /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item :icon="EditPen" @click="openEditConversation(conversation)">
                  重命名
                </el-dropdown-item>
                <el-dropdown-item
                  :icon="Folder"
                  :disabled="!sortedProjects.length"
                  @click="openAssignProject(conversation)"
                >
                  归属项目
                </el-dropdown-item>
                <el-dropdown-item
                  divided
                  class="is-danger"
                  :icon="Delete"
                  @click="openDeleteConfirm(conversation)"
                >
                  删除
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </li>
      </ul>
    </div>

    <button
      class="platform-sidebar__collapse"
      type="button"
      :aria-label="collapsed ? '展开侧栏' : '收起侧栏'"
      @click="toggleCollapsed"
    >
      <span class="platform-sidebar__collapse-icon">
        <el-icon>
          <component :is="collapsed ? DArrowRight : DArrowLeft" />
        </el-icon>
      </span>
      <span v-show="!collapsed" class="platform-sidebar__collapse-label">收起侧栏</span>
    </button>

    <ProjectCreateDialog v-model="createProjectVisible" @success="handleCreateProjectSuccess" />

    <el-dialog
      v-model="editConversationVisible"
      title="重命名会话"
      width="400px"
      align-center
      destroy-on-close
    >
      <el-form label-position="top" hide-required-asterisk>
        <el-form-item label="会话名称">
          <el-input
            v-model="editConversationForm.title"
            placeholder="会话名称"
            clearable
            @keyup.enter="handleRenameConversation"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editConversationVisible = false">取消</el-button>
        <el-button type="primary" :loading="actionLoading" @click="handleRenameConversation">
          保存
        </el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="assignProjectVisible"
      title="归属项目"
      width="400px"
      align-center
      destroy-on-close
    >
      <el-form label-position="top" hide-required-asterisk>
        <el-form-item label="选择项目">
          <el-select
            v-model="assignProjectForm.projectId"
            placeholder="选择项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in sortedProjects"
              :key="project.id"
              :label="project.name"
              :value="project.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assignProjectVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="actionLoading"
          :disabled="!assignProjectForm.projectId"
          @click="handleAssignProject"
        >
          确认
        </el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="editProjectVisible"
      title="编辑项目"
      width="400px"
      align-center
      destroy-on-close
    >
      <el-form label-position="top" hide-required-asterisk>
        <el-form-item label="名称">
          <el-input v-model="editProjectForm.name" />
        </el-form-item>
        <el-form-item label="编码">
          <el-input :model-value="editProjectForm.code" disabled />
        </el-form-item>
        <el-form-item>
          <template #label>
            <span>
              描述
              <span class="form-label-optional">选填</span>
            </span>
          </template>
          <el-input v-model="editProjectForm.description" type="textarea" :rows="2" resize="none" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editProjectVisible = false">取消</el-button>
        <el-button type="primary" :loading="actionLoading" @click="handleUpdateProject">
          保存
        </el-button>
      </template>
    </el-dialog>

    <DeleteConfirmDialog
      v-if="deleteTarget"
      v-model="deleteConfirmVisible"
      title="删除会话"
      :name="deleteTarget.title ?? ''"
      hint="删除后聊天记录将无法恢复，此操作不可撤销。"
      :loading="actionLoading"
      @confirm="handleConfirmDelete"
    />
  </aside>
</template>

<script setup lang="ts">
/**
 * 平台侧栏（Codex 风格）：项目铺开，项目下挂会话；输入区上方另有项目选择器。
 */
import { computed, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  ArrowDown,
  ArrowRight,
  Box,
  Collection,
  DArrowLeft,
  DArrowRight,
  Delete,
  EditPen,
  Folder,
  Memo,
  MoreFilled,
  Plus,
} from "@element-plus/icons-vue";
import DeleteConfirmDialog from "@/components/DeleteConfirmDialog.vue";
import ProjectCreateDialog from "@/views/platform/components/ProjectCreateDialog.vue";
import { ElMessage } from "element-plus";
import { useLocalStorage } from "@vueuse/core";
import {
  assignConversationProjectApi,
  deleteConversationApi,
  renameConversationApi,
} from "@/api/conversation";
import { updateProjectApi } from "@/api/project";
import { useProjectStore } from "@/stores/project";
import type { Project } from "@/types/project";
import type { Conversation } from "@/types/conversation";
import { formatRelativeTime } from "@/utils/formatTime";

const baseUrl = import.meta.env.BASE_URL;
const route = useRoute();
const router = useRouter();
const projectStore = useProjectStore();
const collapsed = useLocalStorage("platform-sidebar-collapsed", false);
/** 展开的项目 id */
const expandedProjectIds = useLocalStorage<string[]>("platform-sidebar-expanded-projects", []);

const createProjectVisible = ref(false);
const editConversationVisible = ref(false);
const assignProjectVisible = ref(false);
const editProjectVisible = ref(false);
const deleteConfirmVisible = ref(false);
const actionLoading = ref(false);
const deleteTarget = ref<Conversation | null>(null);

const editConversationForm = reactive({ id: "", title: "" });
const assignProjectForm = reactive({ conversationId: "", projectId: "" });
const editProjectForm = reactive({ id: "", name: "", code: "", description: "" });

const emit = defineEmits<{
  "draft-new-conversation": [];
  "select-conversation": [conversationId: string];
}>();

const selectedConversationId = computed(() => route.query.conversationId as string | undefined);
const isDraftMode = computed(() => route.query.draft === "1");
const isKnowledgeRoute = computed(() => route.path.startsWith("/knowledge"));
const isMemoryRoute = computed(() => route.path.startsWith("/memory"));

const sortedProjects = computed(() =>
  [...projectStore.projects].sort((a, b) => a.sort_order - b.sort_order)
);

function isExpanded(projectId: string) {
  return expandedProjectIds.value.includes(projectId);
}

function toggleExpanded(projectId: string) {
  const set = new Set(expandedProjectIds.value);
  if (set.has(projectId)) set.delete(projectId);
  else set.add(projectId);
  expandedProjectIds.value = [...set];
}

function ensureExpanded(projectId: string) {
  if (!isExpanded(projectId)) {
    expandedProjectIds.value = [...expandedProjectIds.value, projectId];
  }
}

function isConversationActive(conversationId: string) {
  if (isDraftMode.value) return false;
  return selectedConversationId.value === conversationId;
}

function toggleCollapsed() {
  collapsed.value = !collapsed.value;
}

function handleNewConversationClick() {
  emit("draft-new-conversation");
}

async function handleNewUnderProject(projectId: string) {
  await projectStore.setCurrentProject(projectId);
  ensureExpanded(projectId);
  emit("draft-new-conversation");
}

async function handleSelectProject(projectId: string) {
  await projectStore.setCurrentProject(projectId);
  ensureExpanded(projectId);
  emit("draft-new-conversation");
}

async function handleSelectConversation(conversation: Conversation) {
  await projectStore.setCurrentProject(conversation.project_id ?? "");
  ensureExpanded(conversation.project_id ?? "");
  emit("select-conversation", conversation.id);
}

function goArtifacts() {
  if (route.name === "ArtifactCenter") return;

  // 从会话工作台进入时带入当前会话作预选；切换会话在产物中心页内完成
  const query: Record<string, string> = {};
  if (selectedConversationId.value) {
    query.conversationId = selectedConversationId.value;
  }
  router.push({ name: "ArtifactCenter", query });
}

function goKnowledge() {
  if (route.path.startsWith("/knowledge")) return;
  router.push({ name: "KnowledgeManage" });
}

function goMemory() {
  if (route.path.startsWith("/memory")) return;
  router.push({ name: "MemoryGlobal" });
}

function openCreateProject() {
  createProjectVisible.value = true;
}

async function handleCreateProjectSuccess(project: Project) {
  await projectStore.fetchProjects();
  await projectStore.setCurrentProject(project.id);
  ensureExpanded(project.id);
  ElMessage.success("项目已创建");
}

function openEditConversation(conversation: Conversation) {
  editConversationForm.id = conversation.id;
  editConversationForm.title = conversation.title ?? "";
  editConversationVisible.value = true;
}

async function handleRenameConversation() {
  const title = editConversationForm.title.trim();
  if (!title) return;
  actionLoading.value = true;
  try {
    await renameConversationApi({ id: editConversationForm.id, title });
    ElMessage.success("会话已重命名");
    editConversationVisible.value = false;
    await projectStore.fetchConversations();
  } finally {
    actionLoading.value = false;
  }
}

function openAssignProject(conversation: Conversation) {
  if (!sortedProjects.value.length) {
    ElMessage.warning("请先创建项目后再创建会话");
    return;
  }
  assignProjectForm.conversationId = conversation.id;
  assignProjectForm.projectId = projectStore.currentProjectId || sortedProjects.value[0]?.id || "";
  assignProjectVisible.value = true;
}

async function handleAssignProject() {
  const projectId = assignProjectForm.projectId;
  if (!projectId) return;
  actionLoading.value = true;
  try {
    await assignConversationProjectApi({
      id: assignProjectForm.conversationId,
      project_id: projectId,
    });
    ElMessage.success("会话已归属项目");
    assignProjectVisible.value = false;
    await projectStore.fetchConversations();
    ensureExpanded(projectId);
    if (selectedConversationId.value === assignProjectForm.conversationId) {
      await projectStore.setCurrentProject(projectId);
    }
  } finally {
    actionLoading.value = false;
  }
}

function openDeleteConfirm(conversation: Conversation) {
  deleteTarget.value = conversation;
  deleteConfirmVisible.value = true;
}

async function handleConfirmDelete() {
  if (!deleteTarget.value) return;

  actionLoading.value = true;
  try {
    await deleteConversationApi({ id: deleteTarget.value.id });
    ElMessage.success("会话已删除");

    if (selectedConversationId.value === deleteTarget.value.id) {
      router.push({ name: "ConversationHome" });
    }

    await projectStore.fetchConversations();
    deleteConfirmVisible.value = false;
    deleteTarget.value = null;
  } finally {
    actionLoading.value = false;
  }
}

function openEditProject(project: Project) {
  editProjectForm.id = project.id;
  editProjectForm.name = project.name;
  editProjectForm.code = project.code;
  editProjectForm.description = project.description ?? "";
  editProjectVisible.value = true;
}

async function handleUpdateProject() {
  const name = editProjectForm.name.trim();
  if (!name) return;
  actionLoading.value = true;
  try {
    await updateProjectApi({
      id: editProjectForm.id,
      name,
      description: editProjectForm.description.trim() || undefined,
    });
    ElMessage.success("项目已更新");
    editProjectVisible.value = false;
    await projectStore.fetchProjects();
  } finally {
    actionLoading.value = false;
  }
}
</script>

<style scoped lang="scss">
.platform-sidebar {
  position: relative;
  display: flex;
  flex-shrink: 0;
  flex-direction: column;
  width: var(--sidebar-width);
  height: 100%;
  padding: 16px 12px 12px;
  background: var(--surface-bg);
  border-right: 1px solid var(--border-default);
  transition: width var(--transition-base);

  &--collapsed {
    width: var(--sidebar-width-collapsed);
    padding-inline: 10px;

    .platform-sidebar__nav-item {
      justify-content: center;
      padding-inline: 0;
    }

    .platform-sidebar__collapse {
      justify-content: center;
      width: 36px;
      height: 36px;
      padding: 0;
      margin-inline: auto;

      .platform-sidebar__collapse-icon {
        width: 100%;
        height: 100%;
        background: transparent;
        border-radius: inherit;
      }
    }
  }
}

.platform-sidebar__brand {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 4px 8px 16px;
}

.platform-sidebar__logo {
  flex-shrink: 0;
  width: 28px;
  height: 28px;
}

.platform-sidebar__brand-text {
  font-size: 13px;
  font-weight: 600;
  line-height: 1.3;
  color: var(--text-primary);
  white-space: nowrap;
}

.platform-sidebar__nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-bottom: 12px;
}

.platform-sidebar__nav-item {
  display: flex;
  gap: 10px;
  align-items: center;
  width: 100%;
  padding: 9px 10px;
  font-size: 13px;
  color: var(--text-secondary);
  text-decoration: none;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  transition: background var(--transition-fast);

  &:hover {
    color: var(--text-primary);
    background: var(--bg-subtle);
  }

  &--active {
    font-weight: 500;
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }
}

.platform-sidebar__section {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  overflow-y: auto;
}

.platform-sidebar__section-head {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  padding: 0 6px;
  margin-bottom: 6px;

  &--spaced {
    padding-top: 12px;
    margin-top: 16px;
    border-top: 1px solid var(--border-default);
  }
}

.platform-sidebar__section-title {
  margin: 0;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-tertiary);
}

.platform-sidebar__section-action {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  padding: 2px 6px;
  font-size: 11px;
  color: var(--text-secondary);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  transition:
    color var(--transition-fast),
    background var(--transition-fast);

  &:hover,
  &:focus-visible {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }

  // 父级 overflow 会裁切全局 :focus-visible outline
  &:focus-visible {
    outline: none;
  }
}

.platform-sidebar__tree {
  flex-shrink: 0;
}

.platform-sidebar__flat-list {
  flex-shrink: 0;
  padding: 0 0 8px;
  margin: 0;
  list-style: none;
}

.platform-sidebar__group {
  margin-bottom: 2px;

  &--active {
    .platform-sidebar__group-name {
      color: var(--color-primary);
    }

    .platform-sidebar__group-icon {
      color: var(--color-primary);
    }
  }
}

.platform-sidebar__group-head {
  display: flex;
  gap: 2px;
  align-items: center;
  border-radius: var(--radius-md);

  &:hover {
    background: var(--bg-subtle);

    .platform-sidebar__group-new,
    .platform-sidebar__group-more {
      opacity: 1;
    }
  }
}

.platform-sidebar__group-toggle {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 28px;
  color: var(--text-quaternary);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);

  &:hover {
    color: var(--text-secondary);
  }
}

.platform-sidebar__group-main {
  display: flex;
  flex: 1;
  gap: 6px;
  align-items: center;
  min-width: 0;
  height: 28px;
  padding: 0 4px 0 0;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
}

.platform-sidebar__group-icon {
  flex-shrink: 0;
  font-size: 14px;
  color: var(--text-tertiary);
}

.platform-sidebar__group-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
}

.platform-sidebar__group-count {
  flex-shrink: 0;
  font-size: 11px;
  color: var(--text-quaternary);
}

.platform-sidebar__group-new,
.platform-sidebar__group-more {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  color: var(--text-tertiary);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  opacity: 0;
  transition: opacity var(--transition-fast);

  &:hover {
    color: var(--text-secondary);
    background: var(--bg-muted);
  }
}

.platform-sidebar__thread-list {
  padding: 0 0 4px 22px;
  margin: 0;
  list-style: none;
}

.platform-sidebar__flat-list .platform-sidebar__thread-item {
  margin-inline: 2px;
}

.platform-sidebar__thread-empty {
  padding: 4px 8px;
  font-size: 11px;
  color: var(--text-quaternary);
}

.platform-sidebar__thread-item {
  display: flex;
  gap: 2px;
  align-items: center;
  border-radius: var(--radius-md);

  &:hover {
    background: var(--bg-subtle);

    .platform-sidebar__thread-more {
      opacity: 1;
    }
  }

  &--active {
    background: var(--color-primary-bg);

    .platform-sidebar__thread-name {
      font-weight: 500;
      color: var(--color-primary);
    }
  }
}

.platform-sidebar__thread-main {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
  padding: 6px 8px;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
}

.platform-sidebar__thread-name {
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.platform-sidebar__thread-meta {
  display: flex;
  gap: 6px;
  align-items: center;
  min-width: 0;
}

.platform-sidebar__thread-bound {
  flex-shrink: 1;
  min-width: 0;
  max-width: 100%;
  padding: 0 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 10px;
  font-weight: 500;
  line-height: 1.6;
  color: var(--color-primary);
  white-space: nowrap;
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-full);
}

.platform-sidebar__thread-time {
  flex-shrink: 0;
  margin-left: auto;
  font-size: 10px;
  color: var(--text-quaternary);

  &:only-child {
    margin-left: 0;
  }
}

.platform-sidebar__thread-more {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  margin-right: 4px;
  color: var(--text-tertiary);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  opacity: 0;

  &:hover {
    color: var(--text-secondary);
    background: var(--bg-muted);
  }
}

.platform-sidebar__empty {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: flex-start;
  padding: 12px 8px;
  font-size: 12px;
  color: var(--text-tertiary);

  p {
    margin: 0;
  }
}

.platform-sidebar__empty-action {
  padding: 4px 10px;
  font-size: 12px;
  font-weight: 500;
  color: var(--color-primary);
  cursor: pointer;
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-md);

  &:hover {
    background: var(--color-primary-light);
  }
}

.platform-sidebar__collapse {
  position: relative;
  display: flex;
  gap: 8px;
  align-items: center;
  width: 100%;
  height: 36px;
  padding: 0 8px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-tertiary);
  cursor: pointer;
  background: var(--bg-muted);
  border: 1px solid var(--border-muted);
  border-radius: var(--radius-md);
  transition:
    color var(--transition-base),
    background var(--transition-base),
    border-color var(--transition-base);

  &::before {
    position: absolute;
    top: 0;
    right: 8px;
    left: 8px;
    height: 1px;
    content: "";
    background: linear-gradient(
      90deg,
      transparent,
      var(--border-default) 16%,
      var(--border-default) 84%,
      transparent
    );
  }

  &:hover {
    color: var(--color-primary);
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);

    .platform-sidebar__collapse-icon {
      color: var(--color-primary);
      background: var(--color-primary-light);
    }
  }
}

.platform-sidebar__collapse-icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  font-size: 13px;
  color: var(--text-tertiary);
  background: var(--surface-bg);
  border-radius: var(--radius-sm);
}

.platform-sidebar__collapse-label {
  flex: 1;
  text-align: left;
  white-space: nowrap;
}
</style>
