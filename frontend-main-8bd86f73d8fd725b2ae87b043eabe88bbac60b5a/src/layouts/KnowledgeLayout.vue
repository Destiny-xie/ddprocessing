<template>
  <PortalModuleShell title="知识库" subtitle="个人资料与智能问答" :nav-items="navItems">
    <router-view />
  </PortalModuleShell>
</template>

<script setup lang="ts">
import PortalModuleShell from "@/components/PortalModuleShell.vue";

const navItems = [
  { name: "KnowledgeManage", label: "我的知识库" },
  { name: "KnowledgeGlobal", label: "全局资料" },
  { name: "KnowledgeQa", label: "问答" },
] as const;
</script>
