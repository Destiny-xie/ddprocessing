<template>
  <AgentChainOfThoughtStep
    :icon="view.icon"
    :label="view.label"
    :description="view.description"
    :status="view.stepStatus"
    :show-connector="showConnector"
    :compact="isCompact"
  >
    <div v-if="view.links?.length" class="agent-tool-card__links">
      <a
        v-for="(item, index) in view.links"
        :key="`${item.title}-${index}`"
        class="agent-tool-card__link"
        :href="item.url"
        target="_blank"
        rel="noopener noreferrer"
        @click.stop
      >
        {{ item.title }}
      </a>
    </div>

    <pre v-else-if="view.detailKind === 'code' && view.detail" class="agent-tool-card__code">{{
      view.detail
    }}</pre>

    <AgentMarkdown
      v-else-if="view.detailKind === 'markdown' && view.detail"
      class="agent-tool-card__detail"
      :content="view.detail"
    />
  </AgentChainOfThoughtStep>
</template>

<script setup lang="ts">
import { computed } from "vue";
import AgentChainOfThoughtStep from "@/components/AgentChainOfThoughtStep.vue";
import AgentMarkdown from "@/components/AgentMarkdown.vue";
import type { ToolPayload } from "@/types/tool";
import { resolveToolDisplay } from "@/utils/agentToolDisplay";

const props = withDefaults(
  defineProps<{
    payload: ToolPayload;
    isLast?: boolean;
    /** 所属 processing 组是否仍在流式中；结束后即使 tool 仍为 running 也不旋转 */
    active?: boolean;
    showConnector?: boolean;
  }>(),
  {
    isLast: false,
    active: false,
    showConnector: true,
  }
);

const view = computed(() => resolveToolDisplay(props.payload, props.isLast, props.active));

const isCompact = computed(() => {
  const v = view.value;
  return !v.description && !v.detail && !v.links?.length;
});
</script>

<style scoped lang="scss">
.agent-tool-card__links {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}

.agent-tool-card__link {
  max-width: 100%;
  padding: 2px 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 11px;
  color: var(--color-primary);
  white-space: nowrap;
  text-decoration: none;
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: 999px;

  &:hover {
    text-decoration: underline;
  }
}

.agent-tool-card__code {
  padding: 8px 10px;
  margin: 6px 0 0;
  overflow-x: auto;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 11px;
  line-height: 1.55;
  color: var(--text-secondary);
  white-space: pre-wrap;
  background: var(--bg-subtle);
  border: 1px solid var(--border-muted);
  border-radius: var(--radius-md);
}

.agent-tool-card__detail {
  margin-top: 6px;
  font-size: 11px;
  line-height: 1.55;
  color: var(--text-secondary);

  :deep(p) {
    margin: 0 0 0.5em;

    &:last-child {
      margin-bottom: 0;
    }
  }
}
</style>
