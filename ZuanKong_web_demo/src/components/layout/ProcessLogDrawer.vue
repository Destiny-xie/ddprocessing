<template>
  <el-drawer v-model="visible" title="处理日志（血缘）" size="520px" destroy-on-close>
    <div class="process-log">
      <ul class="process-log__list">
        <li v-for="entry in PROCESS_LOG" :key="entry.id" class="process-log__item">
          <div class="process-log__rail">
            <span class="process-log__dot" :class="`process-log__dot--${entry.level}`" />
            <span v-if="entry !== PROCESS_LOG[PROCESS_LOG.length - 1]" class="process-log__line" />
          </div>
          <div class="process-log__body">
            <div class="process-log__head">
              <span class="process-log__time">{{ entry.time }}</span>
              <span class="process-log__stage">{{ entry.stage }}</span>
              <span class="process-log__action">{{ entry.action }}</span>
            </div>
            <p class="process-log__detail">{{ entry.detail }}</p>
          </div>
        </li>
      </ul>
      <div class="process-log__foot">
        <el-button size="small" type="primary" plain @click="downloadProcessLog()">
          <el-icon class="process-log__btn-icon"><Download /></el-icon>
          导出处理日志
        </el-button>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { Download } from "@element-plus/icons-vue";
import { PROCESS_LOG } from "@/mock/processLog";
import { downloadProcessLog } from "@/composables/useExport";

const visible = defineModel<boolean>({ required: true });
</script>

<style scoped lang="scss">
.process-log__list {
  padding: 0;
  margin: 0;
  list-style: none;
}

.process-log__item {
  display: flex;
  gap: 12px;
}

.process-log__rail {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 12px;
  flex-shrink: 0;
}

.process-log__dot {
  width: 10px;
  height: 10px;
  margin-top: 5px;
  border-radius: var(--radius-full);

  &--success {
    background: var(--color-success);
  }

  &--info {
    background: var(--color-primary);
  }

  &--warning {
    background: var(--color-warning);
  }

  &--error {
    background: var(--color-error);
  }
}

.process-log__line {
  flex: 1;
  width: 2px;
  min-height: 8px;
  background: var(--border-default);
}

.process-log__body {
  flex: 1;
  min-width: 0;
  padding: 0 0 20px;
}

.process-log__head {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 4px;
}

.process-log__time {
  flex-shrink: 0;
  font-size: 11px;
  font-family: var(--font-mono);
  color: var(--text-tertiary);
}

.process-log__stage {
  flex-shrink: 0;
  padding: 1px 8px;
  font-size: 11px;
  font-weight: 500;
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border-radius: var(--radius-full);
}

.process-log__action {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
}

.process-log__detail {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-secondary);
}

.process-log__foot {
  padding-top: 16px;
  margin-top: 8px;
  border-top: 1px solid var(--border-default);
}

.process-log__btn-icon {
  margin-right: 4px;
}
</style>
