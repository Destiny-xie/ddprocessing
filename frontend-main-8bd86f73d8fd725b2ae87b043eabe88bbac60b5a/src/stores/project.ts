import { computed, ref } from "vue";
import { defineStore } from "pinia";
import { useLocalStorage } from "@vueuse/core";
import { fetchConversationProjectTreeApi } from "@/api/conversation";
import type { Project } from "@/types/project";
import type { Conversation } from "@/types/conversation";

function sortByUpdatedAt(list: Conversation[]) {
  return [...list].sort(
    (a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
  );
}

/** 空字符串表示「无项目」独立会话态（类似 Codex General） */
export const useProjectStore = defineStore("project", () => {
  const currentProjectId = useLocalStorage("current-project-id", "");
  const projects = ref<Project[]>([]);
  /** 全部会话（侧栏按项目分组展示） */
  const conversations = ref<Conversation[]>([]);
  /** 各项目会话数量（来自 project-tree.conversation_count） */
  const conversationCountByProjectId = ref<Record<string, number>>({});
  const projectsLoading = ref(false);
  const conversationsLoading = ref(false);
  const initialized = ref(false);

  const currentProject = computed(
    () => projects.value.find((p) => p.id === currentProjectId.value) ?? null
  );

  const hasProject = computed(() => Boolean(currentProjectId.value));

  /** 当前作用域下的会话（某项目 / 无项目） */
  const scopedConversations = computed(() => {
    const list = currentProjectId.value
      ? conversations.value.filter((item) => item.project_id === currentProjectId.value)
      : conversations.value.filter((item) => !item.project_id);
    return sortByUpdatedAt(list);
  });

  /** 独立会话（无项目） */
  const independentConversations = computed(() =>
    sortByUpdatedAt(conversations.value.filter((item) => !item.project_id))
  );

  function conversationsOf(projectId: string) {
    return sortByUpdatedAt(conversations.value.filter((item) => item.project_id === projectId));
  }

  function conversationCountOf(projectId: string) {
    return conversationCountByProjectId.value[projectId] ?? 0;
  }

  async function fetchProjectTree() {
    projectsLoading.value = true;
    conversationsLoading.value = true;
    try {
      const tree = await fetchConversationProjectTreeApi();
      projects.value = tree.projects.map((node) => node.project);

      const counts: Record<string, number> = {};
      const allConversations: Conversation[] = [];
      for (const node of tree.projects) {
        counts[node.project.id] = node.conversation_count;
        allConversations.push(...node.conversations);
      }
      allConversations.push(...tree.unassigned_conversations);

      conversationCountByProjectId.value = counts;
      conversations.value = sortByUpdatedAt(allConversations);

      if (currentProjectId.value && !projects.value.some((p) => p.id === currentProjectId.value)) {
        currentProjectId.value = "";
      }
    } finally {
      projectsLoading.value = false;
      conversationsLoading.value = false;
    }
  }

  /** 刷新项目树（项目 + 会话） */
  async function fetchProjects() {
    await fetchProjectTree();
  }

  /** 刷新会话列表（与 fetchProjects 同源，走 project-tree） */
  async function fetchConversations() {
    await fetchProjectTree();
  }

  /** 传空字符串可切回「无项目」；仅切换作用域，不重新拉取会话 */
  async function setCurrentProject(projectId: string) {
    if (currentProjectId.value === projectId) return;
    currentProjectId.value = projectId;
  }

  async function init() {
    await fetchProjectTree();
    initialized.value = true;
  }

  function reset() {
    currentProjectId.value = "";
    projects.value = [];
    conversations.value = [];
    conversationCountByProjectId.value = {};
    initialized.value = false;
  }

  return {
    currentProjectId,
    projects,
    conversations,
    conversationCountByProjectId,
    projectsLoading,
    conversationsLoading,
    initialized,
    currentProject,
    hasProject,
    scopedConversations,
    independentConversations,
    conversationsOf,
    conversationCountOf,
    fetchProjects,
    fetchConversations,
    fetchProjectTree,
    setCurrentProject,
    init,
    reset,
  };
});
