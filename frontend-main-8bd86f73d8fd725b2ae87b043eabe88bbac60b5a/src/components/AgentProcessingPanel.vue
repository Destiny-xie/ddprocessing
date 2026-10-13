<template>
  <div
    v-if="visibleSegments.length"
    class="agent-processing-panel"
    :class="{ 'agent-processing-panel--active': active }"
  >
    <button type="button" class="agent-processing-panel__head" @click="expanded = !expanded">
      <el-icon
        class="agent-processing-panel__icon"
        :class="{ 'agent-processing-panel__icon--spin': active }"
      >
        <Loading v-if="active" />
        <Operation v-else />
      </el-icon>
      <span class="agent-processing-panel__label">{{ active ? "执行中…" : "执行过程" }}</span>
      <span v-if="stepCount" class="agent-processing-panel__count">{{ stepCount }} 步</span>
      <el-icon
        class="agent-processing-panel__chevron"
        :class="{ 'agent-processing-panel__chevron--open': expanded }"
      >
        <ArrowDown />
      </el-icon>
    </button>

    <div v-if="expanded" class="agent-processing-panel__body">
      <template v-if="layout.plainSteps">
        <AgentProcessingStep
          v-for="(item, index) in layout.plainSteps"
          :key="getSegmentKey(item.segment, item.index)"
          :segment="item.segment"
          :active="active"
          :is-last="index === layout.plainSteps.length - 1"
          :show-connector="index < layout.plainSteps.length - 1"
        />
      </template>

      <template v-else>
        <button
          v-if="layout.aboveLastTool.length"
          type="button"
          class="agent-processing-panel__toggle"
          @click="showAbove = !showAbove"
        >
          <el-icon>
            <ArrowUp v-if="showAbove" />
            <ArrowDown v-else />
          </el-icon>
          {{ showAbove ? "收起步骤" : `更多步骤（${layout.aboveLastTool.length}）` }}
        </button>

        <template v-if="showAbove">
          <AgentProcessingStep
            v-for="(item, index) in layout.aboveLastTool"
            :key="getSegmentKey(item.segment, item.index)"
            :segment="item.segment"
            :active="false"
            :is-last="false"
            :show-connector="index < layout.aboveLastTool.length - 1 || Boolean(layout.lastTool)"
          />
        </template>

        <AgentProcessingStep
          v-if="layout.lastTool"
          :key="getSegmentKey(layout.lastTool.segment, layout.lastTool.index)"
          :segment="layout.lastTool.segment"
          :active="active"
          :is-last="!layout.afterLastTool.length || !showLastThinking"
          :show-connector="false"
        />

        <template v-if="layout.afterLastTool.length">
          <button
            type="button"
            class="agent-processing-panel__toggle agent-processing-panel__toggle--thinking"
            @click="showLastThinking = !showLastThinking"
          >
            <el-icon><Cpu /></el-icon>
            {{ showLastThinking ? "收起思考" : "思考过程" }}
            <el-icon class="agent-processing-panel__toggle-chevron">
              <ArrowUp v-if="showLastThinking" />
              <ArrowDown v-else />
            </el-icon>
          </button>

          <template v-if="showLastThinking">
            <AgentProcessingStep
              v-for="(item, index) in layout.afterLastTool"
              :key="getSegmentKey(item.segment, item.index)"
              :segment="item.segment"
              :active="active"
              :is-last="index === layout.afterLastTool.length - 1"
              :show-connector="index < layout.afterLastTool.length - 1"
            />
          </template>
        </template>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { ArrowDown, ArrowUp, Cpu, Loading, Operation } from "@element-plus/icons-vue";
import AgentProcessingStep from "@/components/AgentProcessingStep.vue";
import type { AgentMessageSegment } from "@/types/conversation";
import { isDisplayableToolPayload } from "@/utils/agentToolDisplay";
import { layoutProcessingSegments } from "@/utils/agentProcessingLayout";

const props = defineProps<{
  segments: Extract<AgentMessageSegment, { kind: "thinking" | "tool" }>[];
  active?: boolean;
}>();

const expanded = ref(Boolean(props.active));
const showAbove = ref(false);
const showLastThinking = ref(Boolean(props.active));

watch(
  () => props.active,
  (isActive) => {
    if (isActive) {
      expanded.value = true;
      showLastThinking.value = true;
      return;
    }
    // 回答结束后自动收起执行过程 / 末段思考
    expanded.value = false;
    showLastThinking.value = false;
    showAbove.value = false;
  }
);

/** 无有效名称的工具、空思考不展示 */
const visibleSegments = computed(() =>
  props.segments.filter((segment) => {
    if (segment.kind === "thinking") return Boolean(segment.text.trim());
    return isDisplayableToolPayload(segment.tool);
  })
);

const layout = computed(() => layoutProcessingSegments(visibleSegments.value));
const stepCount = computed(() => {
  const stepIds = new Set(visibleSegments.value.map((segment) => segment.stepId).filter(Boolean));
  return stepIds.size || visibleSegments.value.length;
});

function getSegmentKey(
  segment: Extract<AgentMessageSegment, { kind: "thinking" | "tool" }>,
  index: number
) {
  if (segment.kind === "tool") {
    return segment.tool.toolCallId || `tool-${segment.stepId}-${segment.tool.name}-${index}`;
  }
  return `thinking-${segment.stepId}-${index}`;
}
</script>

<style scoped lang="scss">
.agent-processing-panel {
  width: 100%;
  margin: 4px 0;
  overflow: hidden;
  background: var(--bg-subtle);
  border: 1px solid var(--border-muted);
  border-radius: var(--radius-md);
  transition: border-color var(--transition-fast);

  &--active {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
  }
}

.agent-processing-panel__head {
  display: flex;
  gap: 8px;
  align-items: center;
  width: 100%;
  padding: 8px 10px;
  font: inherit;
  color: var(--text-secondary);
  cursor: pointer;
  background: transparent;
  border: none;
}

.agent-processing-panel__icon {
  flex-shrink: 0;
  font-size: 14px;
  color: var(--text-tertiary);

  &--spin {
    color: var(--color-primary);
    animation: spin 1s linear infinite;
  }
}

.agent-processing-panel--active .agent-processing-panel__icon {
  color: var(--color-primary);
}

.agent-processing-panel__label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 12px;
  font-weight: 500;
  text-align: left;
  white-space: nowrap;
}

.agent-processing-panel--active .agent-processing-panel__label {
  color: var(--color-primary);
}

.agent-processing-panel__count {
  flex-shrink: 0;
  font-size: 11px;
  color: var(--text-tertiary);
}

.agent-processing-panel__chevron {
  flex-shrink: 0;
  font-size: 12px;
  color: var(--text-tertiary);
  transition: transform var(--transition-fast);

  &--open {
    transform: rotate(180deg);
  }
}

.agent-processing-panel__body {
  min-width: 0;
  padding: 4px 10px 8px;
  border-top: 1px solid var(--border-muted);
}

.agent-processing-panel__toggle {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  padding: 0;
  margin: 2px 0 8px 32px;
  font-size: 11px;
  color: var(--text-tertiary);
  cursor: pointer;
  background: transparent;
  border: none;

  &:hover {
    color: var(--text-secondary);
  }

  &--thinking {
    margin-left: 0;
  }
}

.agent-processing-panel__toggle-chevron {
  font-size: 12px;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
