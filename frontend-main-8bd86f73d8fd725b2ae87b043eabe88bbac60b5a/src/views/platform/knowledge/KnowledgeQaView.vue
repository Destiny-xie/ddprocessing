<template>
  <KnowledgeQaPanel
    :bases="bases"
    :has-more="hasMore"
    :loading-more="loadingMore"
    @load-more="loadMore"
  />
</template>

<script setup lang="ts">
import { useKnowledgeBases } from "@/composables/useKnowledgeBases";
import KnowledgeQaPanel from "./components/KnowledgeQaPanel.vue";

const { bases, hasMore, loadingMore, loadMore } = useKnowledgeBases();
</script>
