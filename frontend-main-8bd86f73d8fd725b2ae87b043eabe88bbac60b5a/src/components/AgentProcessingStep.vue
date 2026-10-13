<template>
  <AgentToolCard
    v-if="segment.kind === 'tool'"
    :payload="segment.tool"
    :is-last="isLast"
    :active="active"
    :show-connector="showConnector"
  />
  <AgentChainOfThoughtStep
    v-else
    :icon="Cpu"
    :label="active && isLast ? '思考中…' : '思考过程'"
    :status="active && isLast ? 'active' : 'complete'"
    :show-connector="showConnector"
  >
    <AgentMarkdown class="agent-processing-step__thinking" :content="segment.text" />
  </AgentChainOfThoughtStep>
</template>

<script setup lang="ts">
import { Cpu } from "@element-plus/icons-vue";
import AgentChainOfThoughtStep from "@/components/AgentChainOfThoughtStep.vue";
import AgentMarkdown from "@/components/AgentMarkdown.vue";
import AgentToolCard from "@/components/AgentToolCard.vue";
import type { AgentMessageSegment } from "@/types/conversation";

defineProps<{
  segment: Extract<AgentMessageSegment, { kind: "thinking" | "tool" }>;
  active?: boolean;
  isLast?: boolean;
  showConnector?: boolean;
}>();
</script>

<style scoped lang="scss">
.agent-processing-step__thinking {
  margin-top: 6px;
  font-size: 11px;
  line-height: 1.6;
  color: var(--text-secondary);
}
</style>
