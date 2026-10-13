<template>
  <div class="agent-thinking-card" :class="{ 'agent-thinking-card--active': active }">
    <button type="button" class="agent-thinking-card__head" @click="expanded = !expanded">
      <el-icon
        class="agent-thinking-card__icon"
        :class="{ 'agent-thinking-card__icon--spin': active }"
      >
        <Loading v-if="active" />
        <Cpu v-else />
      </el-icon>
      <span class="agent-thinking-card__label">{{ active ? "思考中…" : "思考过程" }}</span>
      <el-icon
        class="agent-thinking-card__chevron"
        :class="{ 'agent-thinking-card__chevron--open': expanded }"
      >
        <ArrowDown />
      </el-icon>
    </button>
    <div v-if="expanded" class="agent-thinking-card__body">
      <AgentMarkdown :content="content" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { ArrowDown, Cpu, Loading } from "@element-plus/icons-vue";
import AgentMarkdown from "@/components/AgentMarkdown.vue";

const props = defineProps<{
  content: string;
  /** 当前正在接收该段 thinking */
  active?: boolean;
}>();

const expanded = ref(Boolean(props.active));

watch(
  () => props.active,
  (isActive) => {
    // 流式思考中展开，结束后自动收起
    expanded.value = Boolean(isActive);
  }
);
</script>

<style scoped lang="scss">
.agent-thinking-card {
  margin: 4px 0;
  overflow: hidden;
  background: var(--bg-subtle);
  border: 1px dashed var(--border-muted);
  border-radius: var(--radius-md);
  transition: border-color var(--transition-fast);

  &--active {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
  }
}

.agent-thinking-card__head {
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

.agent-thinking-card__icon {
  flex-shrink: 0;
  font-size: 14px;
  color: var(--text-tertiary);

  &--spin {
    color: var(--color-primary);
    animation: spin 1s linear infinite;
  }
}

.agent-thinking-card--active .agent-thinking-card__icon {
  color: var(--color-primary);
}

.agent-thinking-card__label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 12px;
  font-weight: 500;
  text-align: left;
  white-space: nowrap;
}

.agent-thinking-card--active .agent-thinking-card__label {
  color: var(--color-primary);
}

.agent-thinking-card__chevron {
  flex-shrink: 0;
  font-size: 12px;
  color: var(--text-tertiary);
  transition: transform var(--transition-fast);

  &--open {
    transform: rotate(180deg);
  }
}

.agent-thinking-card__body {
  max-height: 200px;
  padding: 0 10px 10px;
  overflow-y: auto;
  font-size: 12px;
  line-height: 1.65;
  color: var(--text-tertiary);
  border-top: 1px dashed var(--border-muted);

  :deep(.agent-markdown) {
    font-size: inherit;
    line-height: inherit;
    color: inherit;
  }
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
