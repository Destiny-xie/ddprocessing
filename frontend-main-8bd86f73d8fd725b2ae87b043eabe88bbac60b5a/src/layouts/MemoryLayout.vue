<template>
  <PortalModuleShell title="记忆中心" subtitle="个人长期记忆，跨会话生效" :nav-items="navItems">
    <router-view />
  </PortalModuleShell>
</template>

<script setup lang="ts">
import PortalModuleShell from "@/components/PortalModuleShell.vue";

const navItems = [
  { name: "MemoryGlobal", label: "个人偏好" },
  { name: "MemoryProject", label: "项目记忆" },
] as const;
</script>
