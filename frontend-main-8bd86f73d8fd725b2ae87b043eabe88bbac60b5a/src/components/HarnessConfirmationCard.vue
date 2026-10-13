<template>
  <div class="harness-confirmation-card" :class="`harness-confirmation-card--${actionClass}`">
    <div class="harness-confirmation-card__header">
      <el-icon class="harness-confirmation-card__icon"><WarningFilled /></el-icon>
      <div class="harness-confirmation-card__head-text">
        <div class="harness-confirmation-card__title-row">
          <h4 class="harness-confirmation-card__title">{{ title }}</h4>
          <span v-if="statusBadge" class="harness-confirmation-card__badge">{{ statusBadge }}</span>
        </div>
        <p v-if="summaryText" class="harness-confirmation-card__summary">{{ summaryText }}</p>
        <p v-else-if="description" class="harness-confirmation-card__desc">{{ description }}</p>
      </div>
    </div>

    <div v-if="riskMetrics.length" class="harness-confirmation-card__metrics">
      <div
        v-for="metric in riskMetrics"
        :key="metric.label"
        class="harness-confirmation-card__metric"
        :class="`harness-confirmation-card__metric--${metric.theme || 'slate'}`"
      >
        <span class="harness-confirmation-card__metric-label">{{ metric.label }}</span>
        <span class="harness-confirmation-card__metric-value">{{ metric.value }}</span>
        <span v-if="metric.hint" class="harness-confirmation-card__metric-hint">
          {{ metric.hint }}
        </span>
      </div>
    </div>

    <ul v-if="riskNotes.length" class="harness-confirmation-card__notes">
      <li v-for="(note, index) in riskNotes" :key="index">{{ note }}</li>
    </ul>

    <div v-if="payload.status === 'pending'" class="harness-confirmation-card__footer">
      <el-button size="small" :disabled="loading" @click="emit('reject', payload.confirmationId)">
        拒绝
      </el-button>
      <el-button
        type="primary"
        size="small"
        :loading="loading"
        @click="emit('confirm', payload.confirmationId)"
      >
        确认
      </el-button>
    </div>
    <div v-else class="harness-confirmation-card__footer">
      <span
        class="harness-confirmation-card__status"
        :class="`harness-confirmation-card__status--${payload.status}`"
      >
        {{ statusLabel }}
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { WarningFilled } from "@element-plus/icons-vue";
import {
  CONFIRM_ACTION_LABELS,
  CONFIRM_STATUS_LABELS,
  parseRiskItems,
  type ConfirmPayload,
} from "@/types/confirmation";

const props = defineProps<{
  payload: ConfirmPayload;
  loading?: boolean;
  description?: string;
}>();

const emit = defineEmits<{
  confirm: [confirmationId: string];
  reject: [confirmationId: string];
}>();

const title = computed(() => props.payload.title ?? CONFIRM_ACTION_LABELS[props.payload.action]);

const summaryText = computed(() => {
  if (props.payload.summary) return props.payload.summary;
  const paramsSummary = props.payload.params.summary;
  return typeof paramsSummary === "string" ? paramsSummary : "";
});

const statusBadge = computed(() => {
  const label = props.payload.params.status_label;
  return typeof label === "string" ? label : "";
});

const riskData = computed(() => parseRiskItems(props.payload.params.risk_items));
const riskMetrics = computed(() => riskData.value.metrics);
const riskNotes = computed(() => riskData.value.notes);

const actionClass = computed(() => props.payload.action.replace(".", "-"));

const statusLabel = computed(
  () => CONFIRM_STATUS_LABELS[props.payload.status] ?? props.payload.status
);
</script>

<style scoped lang="scss">
.harness-confirmation-card {
  padding: 12px;
  background: var(--color-warning-bg);
  border: 1px solid var(--color-warning-border);
  border-radius: var(--radius-md);
}

.harness-confirmation-card--algorithm-confirm {
  background: linear-gradient(180deg, var(--color-warning-bg) 0%, var(--surface-bg) 100%);
}

.harness-confirmation-card__header {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.harness-confirmation-card__icon {
  flex-shrink: 0;
  margin-top: 2px;
  font-size: 18px;
  color: var(--color-warning);
}

.harness-confirmation-card__head-text {
  flex: 1;
  min-width: 0;
}

.harness-confirmation-card__title-row {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  justify-content: space-between;
}

.harness-confirmation-card__title {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  line-height: 1.45;
  color: var(--text-primary);
}

.harness-confirmation-card__badge {
  flex-shrink: 0;
  padding: 2px 8px;
  font-size: 10px;
  font-weight: 600;
  color: var(--color-warning);
  background: rgb(245 158 11 / 14%);
  border-radius: var(--radius-full);
}

.harness-confirmation-card__summary,
.harness-confirmation-card__desc {
  margin: 6px 0 0;
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-secondary);
}

.harness-confirmation-card__metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-top: 12px;
}

.harness-confirmation-card__metric {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  padding: 8px 10px;
  background: var(--surface-bg);
  border: 1px solid var(--border-muted);
  border-radius: var(--radius-sm);
}

.harness-confirmation-card__metric--green {
  background: var(--color-success-bg);
  border-color: var(--color-success-border);
}

.harness-confirmation-card__metric--blue {
  background: var(--color-primary-bg);
  border-color: var(--color-primary-border);
}

.harness-confirmation-card__metric--orange {
  background: var(--color-warning-bg);
  border-color: var(--color-warning-border);
}

.harness-confirmation-card__metric-label {
  font-size: 11px;
  color: var(--text-tertiary);
}

.harness-confirmation-card__metric-value {
  font-size: 13px;
  font-weight: 600;
  line-height: 1.35;
  color: var(--text-primary);
  overflow-wrap: break-word;
}

.harness-confirmation-card__metric-hint {
  font-size: 10px;
  line-height: 1.4;
  color: var(--text-tertiary);
}

.harness-confirmation-card__notes {
  padding-left: 18px;
  margin: 10px 0 0;
  font-size: 11px;
  line-height: 1.55;
  color: var(--text-secondary);
}

.harness-confirmation-card__footer {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: 12px;
}

.harness-confirmation-card__status {
  display: inline-flex;
  align-items: center;
  padding: 4px 12px;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.4;
  white-space: nowrap;
  border-radius: var(--radius-full);

  &--confirmed {
    color: var(--color-success);
    background: var(--color-success-bg);
    border: 1px solid var(--color-success-border);
  }

  &--rejected {
    color: var(--color-error);
    background: var(--color-error-bg);
    border: 1px solid var(--color-error-border);
  }
}
</style>
