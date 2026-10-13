<template>
  <div class="platform-layout">
    <PlatformSidebar
      @draft-new-conversation="handleDraftNewConversation"
      @select-conversation="handleSelectConversation"
    />
    <div class="platform-layout__main">
      <PlatformHeader />
      <main class="platform-layout__content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from "vue";
import { useRouter } from "vue-router";
import PlatformHeader from "@/components/PlatformHeader.vue";
import PlatformSidebar from "@/components/PlatformSidebar.vue";
import { useProjectStore } from "@/stores/project";
import { useUserStore } from "@/stores/user";

const router = useRouter();
const userStore = useUserStore();
const projectStore = useProjectStore();

onMounted(async () => {
  if (userStore.isLoggedIn) {
    await projectStore.init();
  }
});

function handleDraftNewConversation() {
  router.push({ name: "ConversationHome", query: { draft: "1" } });
}

function handleSelectConversation(conversationId: string) {
  // 侧栏点历史会话始终进入会话工作台（勿停留在成果中心仅改 query）
  router.push({ name: "ConversationHome", query: { conversationId } });
}
</script>

<style scoped lang="scss">
.platform-layout {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--bg-page);
}

.platform-layout__main {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.platform-layout__content {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}
</style>
