<template>
  <span class="review-badge" :class="`review-badge--${tone}`" :title="tip">
    <el-icon class="review-badge__icon">
      <CircleCheckFilled v-if="status === 'approved'" />
      <ChatDotRound v-else-if="status === 'changes'" />
      <Clock v-else />
    </el-icon>
    {{ label }}
  </span>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { ChatDotRound, CircleCheckFilled, Clock } from "@element-plus/icons-vue";
import { STATUS_META, type ReviewStatus } from "@/stores/review";

const props = defineProps<{
  status: ReviewStatus;
}>();

const label = computed(() => STATUS_META[props.status].label);
const tone = computed(() => STATUS_META[props.status].tone);
const tip = computed(() =>
  props.status === "approved"
    ? "该页已由评审方确认"
    : props.status === "changes"
      ? "该页已有评审修改意见"
      : "该页等待评审确认"
);
</script>

<style scoped lang="scss">
.review-badge {
  display: inline-flex;
  gap: 5px;
  align-items: center;
  padding: 4px 12px;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.4;
  white-space: nowrap;
  border-radius: var(--radius-full);

  &__icon {
    font-size: 14px;
  }

  &--green {
    color: var(--color-success);
    background: var(--color-success-bg);
    border: 1px solid var(--color-success-border);
  }

  &--amber {
    color: var(--color-warning);
    background: var(--color-warning-bg);
    border: 1px solid var(--color-warning-border);
  }

  &--slate {
    color: var(--text-secondary);
    background: var(--bg-subtle);
    border: 1px solid var(--border-default);
  }
}
</style>
