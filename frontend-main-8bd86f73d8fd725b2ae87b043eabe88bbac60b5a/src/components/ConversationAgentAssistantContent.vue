<template>
  <template v-for="(group, groupIndex) in groups" :key="group.id">
    <AgentProcessingPanel
      v-if="group.type === 'processing'"
      class="task-agent-panel__processing"
      :segments="group.segments"
      :active="isProcessingGroupActive(group, streaming, groupIndex === groups.length - 1)"
    />
    <AgentThinkingCard
      v-else-if="group.type === 'finalThinking'"
      class="task-agent-panel__final-thinking"
      :content="group.text"
      :active="isFinalThinkingGroupActive(group, streaming, groupIndex === groups.length - 1)"
    />
    <AgentMarkdown v-else class="task-agent-panel__text" :content="group.text" />
  </template>
  <AgentMarkdown
    v-if="!groups.length && fallbackContent"
    class="task-agent-panel__text"
    :content="fallbackContent"
  />
</template>

<script setup lang="ts">
import { computed } from "vue";
import AgentMarkdown from "@/components/AgentMarkdown.vue";
import AgentProcessingPanel from "@/components/AgentProcessingPanel.vue";
import AgentThinkingCard from "@/components/AgentThinkingCard.vue";
import type { AgentMessage } from "@/types/conversation";
import {
  groupAgentMessageSegments,
  isFinalThinkingGroupActive,
  isProcessingGroupActive,
} from "@/utils/agentMessageGroups";

const props = defineProps<{
  msg: AgentMessage;
}>();

const groups = computed(() => groupAgentMessageSegments(props.msg.segments ?? []));
const streaming = computed(() => Boolean(props.msg.streaming));
const fallbackContent = computed(() => (props.msg.segments?.length ? "" : props.msg.content));
</script>
