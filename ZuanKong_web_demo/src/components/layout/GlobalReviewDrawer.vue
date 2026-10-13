<template>
  <el-drawer v-model="visible" title="评审汇总" size="560px" destroy-on-close>
    <div class="global-review">
      <div class="global-review__summary">
        <span class="global-review__summary-item">
          共 <b>{{ overall.total }}</b> 页
        </span>
        <span class="global-review__summary-item global-review__summary-item--green">
          <el-icon><CircleCheckFilled /></el-icon> 已确认 {{ overall.approved }}
        </span>
        <span class="global-review__summary-item global-review__summary-item--amber">
          <el-icon><ChatDotRound /></el-icon> 有意见 {{ overall.changes }}
        </span>
        <span class="global-review__summary-item">
          <el-icon><Clock /></el-icon> 待确认 {{ overall.pending }}
        </span>
      </div>

      <div
        v-for="page in PAGES"
        :key="page.key"
        class="global-review__page"
        :class="{ 'global-review__page--approved': state.pages[page.key].status === 'approved' }"
      >
        <div class="global-review__page-head">
          <span class="global-review__page-name">{{ page.label }}</span>
          <ReviewStatusBadge :status="state.pages[page.key].status" />
          <span class="global-review__page-count">
            功能确认 {{ approvedCount(page.key) }}/{{ page.features.length }}
          </span>
        </div>

        <div class="global-review__page-features">
          <span
            v-for="f in page.features"
            :key="f.id"
            class="global-review__page-feature"
            :class="{ 'global-review__page-feature--checked': state.pages[page.key].approvedFeatures[f.id] }"
          >
            <el-icon v-if="state.pages[page.key].approvedFeatures[f.id]"><CircleCheck /></el-icon>
            <el-icon v-else><CircleClose /></el-icon>
            {{ f.label }}
          </span>
        </div>

        <ul v-if="state.pages[page.key].feedback.length" class="global-review__feedback">
          <li v-for="item in state.pages[page.key].feedback" :key="item.id" class="global-review__feedback-item">
            <span class="global-review__feedback-content">{{ item.content }}</span>
            <span class="global-review__feedback-time">{{ item.createdAt }}</span>
          </li>
        </ul>
        <p v-else class="global-review__feedback-empty">暂无修改意见</p>
      </div>

      <div class="global-review__foot">
        <el-button size="small" @click="reviewStore.resetAll()">
          <el-icon class="global-review__btn-icon"><Refresh /></el-icon>
          重置全部评审状态
        </el-button>
        <span class="global-review__foot-tip">本页供评审方确认功能形态；修改意见窗口在每页底部。</span>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { ChatDotRound, CircleCheck, CircleCheckFilled, CircleClose, Clock, Refresh } from "@element-plus/icons-vue";
import ReviewStatusBadge from "@/components/review/ReviewStatusBadge.vue";
import { PAGES, useReviewStore, type PageKey } from "@/stores/review";

const visible = defineModel<boolean>({ required: true });
const reviewStore = useReviewStore();
const state = reviewStore.state;
const overall = reviewStore.overall;

function approvedCount(key: PageKey): number {
  return reviewStore.pageMeta(key).features.filter((f) => state.pages[key].approvedFeatures[f.id]).length;
}
</script>

<style scoped lang="scss">
.global-review__summary {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}

.global-review__summary-item {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  padding: 4px 10px;
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);

  b {
    color: var(--text-primary);
  }

  &--green {
    color: var(--color-success);
    background: var(--color-success-bg);
    border-color: var(--color-success-border);
  }

  &--amber {
    color: var(--color-warning);
    background: var(--color-warning-bg);
    border-color: var(--color-warning-border);
  }
}

.global-review__page {
  padding: 14px;
  margin-bottom: 12px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);

  &--approved {
    border-color: var(--color-success-border);
    background: linear-gradient(180deg, var(--color-success-bg) 0%, transparent 90%);
  }
}

.global-review__page-head {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 10px;
}

.global-review__page-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.global-review__page-count {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
}

.global-review__page-features {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 10px;
}

.global-review__page-feature {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  padding: 2px 8px;
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border-radius: var(--radius-sm);

  &--checked {
    color: var(--color-success);
    background: var(--color-success-bg);
  }
}

.global-review__feedback {
  padding: 0;
  margin: 0;
  list-style: none;
}

.global-review__feedback-item {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 6px 0;
  font-size: 12px;
  border-bottom: 1px dashed var(--border-muted);

  &:last-child {
    border-bottom: none;
  }
}

.global-review__feedback-content {
  flex: 1;
  color: var(--text-primary);
}

.global-review__feedback-time {
  flex-shrink: 0;
  font-size: 11px;
  color: var(--text-tertiary);
}

.global-review__feedback-empty {
  margin: 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.global-review__foot {
  display: flex;
  gap: 12px;
  align-items: center;
  padding-top: 12px;
  margin-top: 8px;
  border-top: 1px solid var(--border-default);
}

.global-review__foot-tip {
  font-size: 11px;
  color: var(--text-tertiary);
}

.global-review__btn-icon {
  margin-right: 4px;
}
</style>
