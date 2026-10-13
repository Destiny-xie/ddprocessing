<template>
  <el-drawer
    v-model="visible"
    size="680px"
    destroy-on-close
    :title="check ? `${check.name} · 共 ${check.count} 条` : ''"
  >
    <div v-if="check" class="issue-detail">
      <div class="issue-detail__meta">
        <span class="issue-detail__severity" :class="`issue-detail__severity--${check.severity}`">
          {{ SEVERITY_META[check.severity].label }}
        </span>
        <span class="issue-detail__rule">{{ check.rule }}</span>
        <span class="issue-detail__repair">
          建议路线：
          <b>{{ REPAIR_META[check.repair].label }}</b>
          （{{ REPAIR_META[check.repair].desc }}）
        </span>
      </div>

      <div class="issue-detail__examples">
        <div class="issue-detail__examples-head">
          <h4 class="issue-detail__examples-title">命中明细（前 {{ check.examples.length }} 条）</h4>
          <el-tag size="small" type="warning" effect="light">红色 = 问题值 · 绿色 = 修复建议</el-tag>
        </div>
        <div class="issue-detail__table">
          <div class="issue-detail__tr issue-detail__tr--head">
            <span>表</span><span>行 ID</span><span>钻孔</span><span>位置</span><span>问题字段</span><span>修复前</span><span>修复后</span>
          </div>
          <div v-for="ex in check.examples" :key="ex.rowId" class="issue-detail__tr">
            <span class="issue-detail__cell-muted">{{ ex.table }}</span>
            <span class="issue-detail__cell-mono">{{ ex.rowId }}</span>
            <span>{{ ex.hole }}</span>
            <span class="issue-detail__cell-muted">{{ ex.position }}</span>
            <span>{{ ex.field }}</span>
            <span class="issue-detail__bad issue-detail__cell-mono">{{ ex.before }}</span>
            <span class="issue-detail__good issue-detail__cell-mono">{{ ex.after }}</span>
          </div>
        </div>
      </div>

      <div class="issue-detail__actions">
        <div v-if="repaired" class="issue-detail__done">
          <el-icon><CircleCheckFilled /></el-icon>
          该检查已按所选路线处理完成（{{ appliedRouteLabel }}）。
        </div>
        <template v-else>
          <el-button :type="check.repair === 'auto-fix' ? 'primary' : 'default'" @click="emit('apply-repair', 'auto-fix')">
            <el-icon class="issue-detail__btn-icon"><MagicStick /></el-icon>
            自动修复
          </el-button>
          <el-button :type="check.repair === 'quarantine' ? 'primary' : 'default'" @click="emit('apply-repair', 'quarantine')">
            <el-icon class="issue-detail__btn-icon"><Operation /></el-icon>
            隔离留存
          </el-button>
          <el-button :type="check.repair === 'reupload' ? 'primary' : 'default'" @click="emit('apply-repair', 'reupload')">
            <el-icon class="issue-detail__btn-icon"><Refresh /></el-icon>
            标记需重传
          </el-button>
          <span class="issue-detail__actions-tip">处理将应用到该检查全部 {{ check.count }} 条命中，并写入修复记录。</span>
        </template>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { CircleCheckFilled, MagicStick, Operation, Refresh } from "@element-plus/icons-vue";
import {
  SEVERITY_META,
  REPAIR_META,
  type QcCheck,
  type RepairRoute,
} from "@/mock/qualityData";

const props = defineProps<{
  check: QcCheck | null;
  repaired: boolean;
  appliedRoute?: RepairRoute;
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{
  "apply-repair": [route: RepairRoute];
}>();

const appliedRouteLabel = computed(() =>
  props.appliedRoute ? REPAIR_META[props.appliedRoute].label : ""
);
</script>

<style scoped lang="scss">
.issue-detail__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  padding: 10px 12px;
  margin-bottom: 14px;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.issue-detail__severity {
  padding: 2px 10px;
  font-size: 12px;
  font-weight: 600;
  border-radius: var(--radius-full);

  &--fatal {
    color: var(--color-error);
    background: var(--color-error-bg);
    border: 1px solid var(--color-error-border);
  }

  &--high {
    color: var(--color-warning);
    background: var(--color-warning-bg);
    border: 1px solid var(--color-warning-border);
  }

  &--medium {
    color: var(--color-info);
    background: var(--color-info-bg);
    border: 1px solid var(--color-info-border);
  }

  &--low {
    color: var(--text-secondary);
    background: var(--bg-subtle);
    border: 1px solid var(--border-default);
  }
}

.issue-detail__rule {
  font-size: 12px;
  color: var(--text-secondary);
}

.issue-detail__repair {
  margin-left: auto;
  font-size: 12px;
  color: var(--text-tertiary);

  b {
    color: var(--color-primary);
  }
}

.issue-detail__examples-head {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.issue-detail__examples-title {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.issue-detail__table {
  overflow: hidden;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.issue-detail__tr {
  display: grid;
  grid-template-columns: 1fr 0.5fr 0.8fr 1fr 0.9fr 1.1fr 1.4fr;
  gap: 8px;
  align-items: center;
  padding: 7px 10px;
  font-size: 12px;
  color: var(--text-primary);
  border-bottom: 1px solid var(--border-muted);

  &:last-child {
    border-bottom: none;
  }

  &--head {
    font-weight: 500;
    color: var(--text-tertiary);
    background: var(--bg-subtle);
  }
}

.issue-detail__cell-mono {
  font-family: var(--font-mono);
  font-size: 11px;
}

.issue-detail__cell-muted {
  color: var(--text-secondary);
}

.issue-detail__bad {
  padding: 1px 6px;
  color: var(--color-error);
  background: var(--color-error-bg);
  border-radius: var(--radius-sm);
}

.issue-detail__good {
  padding: 1px 6px;
  color: var(--color-success);
  background: var(--color-success-bg);
  border-radius: var(--radius-sm);
}

.issue-detail__actions {
  padding-top: 14px;
  margin-top: 14px;
  border-top: 1px solid var(--border-default);
}

.issue-detail__actions-tip {
  margin-left: 8px;
  font-size: 11px;
  color: var(--text-tertiary);
}

.issue-detail__btn-icon {
  margin-right: 4px;
}

.issue-detail__done {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--color-success);
  background: var(--color-success-bg);
  border: 1px solid var(--color-success-border);
  border-radius: var(--radius-md);
}
</style>
