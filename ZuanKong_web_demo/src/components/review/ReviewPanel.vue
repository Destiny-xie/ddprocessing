<template>
  <section class="review-panel">
    <header class="review-panel__header">
      <div class="review-panel__heading">
        <div class="review-panel__title-row">
          <h3 class="review-panel__title">评审与确认</h3>
          <ReviewStatusBadge :status="page.status" />
        </div>
        <p class="review-panel__subtitle">
          演示评审用途：请确认本页各功能形态是否合适，逐项勾选「确认」，或填写修改意见供开发调整。
        </p>
      </div>
      <div class="review-panel__actions">
        <el-button size="small" @click="openFeedback()">
          <el-icon class="review-panel__btn-icon"><ChatDotRound /></el-icon>
          填写修改意见
        </el-button>
        <el-button size="small" @click="handleApprove">
          <el-icon class="review-panel__btn-icon"><CircleCheck /></el-icon>
          确认功能正常
        </el-button>
        <el-button size="small" text @click="handleReset">重置</el-button>
      </div>
    </header>

    <div class="review-panel__features">
      <div
        v-for="feature in features"
        :key="feature.id"
        class="review-panel__feature"
        :class="{ 'review-panel__feature--checked': page.approvedFeatures[feature.id] }"
      >
        <el-checkbox
          :model-value="!!page.approvedFeatures[feature.id]"
          size="large"
          @change="reviewStore.toggleFeatureApproval(pageKey, feature.id)"
        >
          <span class="review-panel__feature-label">{{ feature.label }}</span>
        </el-checkbox>
        <span class="review-panel__feature-desc">{{ feature.desc }}</span>
        <el-button
          size="small"
          text
          type="primary"
          class="review-panel__feature-note"
          @click="openFeedback(feature.id)"
        >
          提意见
        </el-button>
      </div>
    </div>

    <div v-if="page.feedback.length" class="review-panel__feedback">
      <h4 class="review-panel__feedback-title">已提交的修改意见（{{ page.feedback.length }}）</h4>
      <ul class="review-panel__feedback-list">
        <li v-for="item in page.feedback" :key="item.id" class="review-panel__feedback-item">
          <span class="review-panel__feedback-kind" :class="`review-panel__feedback-kind--${item.kind}`">
            {{ KIND_LABEL[item.kind] }}
          </span>
          <span v-if="featureNameOf(item.featureId)" class="review-panel__feedback-feature">
            {{ featureNameOf(item.featureId) }}
          </span>
          <span class="review-panel__feedback-content">{{ item.content }}</span>
          <span class="review-panel__feedback-time">{{ item.createdAt }}</span>
          <el-button
            size="small"
            text
            class="review-panel__feedback-remove"
            @click="reviewStore.removeFeedback(pageKey, item.id)"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </li>
      </ul>
    </div>

    <div v-else class="review-panel__empty">
      <el-icon><ChatLineSquare /></el-icon>
      <span>暂无修改意见。勾选上方功能项即可逐项确认，或点击「填写修改意见」留下评审建议。</span>
    </div>

    <FeedbackDialog v-model="feedbackVisible" :page-key="pageKey" :feature-id="activeFeatureId" />
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { ElMessage } from "element-plus";
import { ChatDotRound, ChatLineSquare, CircleCheck, Delete } from "@element-plus/icons-vue";
import ReviewStatusBadge from "./ReviewStatusBadge.vue";
import FeedbackDialog from "./FeedbackDialog.vue";
import { useReviewStore, type FeedbackKind, type PageKey } from "@/stores/review";

const KIND_LABEL: Record<FeedbackKind, string> = {
  praise: "肯定",
  suggestion: "建议",
  issue: "问题",
};

const props = defineProps<{
  pageKey: PageKey;
}>();

const reviewStore = useReviewStore();
const page = computed(() => reviewStore.state.pages[props.pageKey]);
const features = computed(() => reviewStore.pageMeta(props.pageKey).features);

const feedbackVisible = ref(false);
const activeFeatureId = ref<string | undefined>(undefined);

function featureNameOf(featureId?: string): string {
  if (!featureId) return "";
  return features.value.find((f) => f.id === featureId)?.label ?? "";
}

function openFeedback(featureId?: string) {
  activeFeatureId.value = featureId;
  feedbackVisible.value = true;
}

function handleApprove() {
  reviewStore.setPageStatus(props.pageKey, "approved");
  ElMessage.success(`「${reviewStore.pageMeta(props.pageKey).label}」已确认`);
}

function handleReset() {
  const meta = reviewStore.pageMeta(props.pageKey);
  meta.features.forEach((f) => {
    if (page.value.approvedFeatures[f.id]) reviewStore.toggleFeatureApproval(props.pageKey, f.id);
  });
  reviewStore.setPageStatus(props.pageKey, "pending");
  ElMessage.info("已重置本页评审状态");
}
</script>

<style scoped lang="scss">
.review-panel {
  padding: 16px;
  margin-top: 16px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  box-shadow: var(--surface-shadow-sm);
}

.review-panel__header {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 14px;
}

.review-panel__heading {
  min-width: 0;
}

.review-panel__title-row {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 4px;
}

.review-panel__title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.review-panel__subtitle {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-secondary);
}

.review-panel__actions {
  display: flex;
  flex-shrink: 0;
  gap: 8px;
  align-items: center;
}

.review-panel__btn-icon {
  margin-right: 4px;
}

.review-panel__features {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.review-panel__feature {
  display: flex;
  gap: 12px;
  align-items: center;
  padding: 8px 12px;
  border: 1px solid var(--border-muted);
  border-radius: var(--radius-md);
  transition: background var(--transition-fast);

  &--checked {
    background: var(--color-success-bg);
    border-color: var(--color-success-border);
  }

  .el-checkbox {
    flex-shrink: 0;
    margin-right: 0;
  }
}

.review-panel__feature-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
}

.review-panel__feature-desc {
  flex: 1;
  font-size: 12px;
  color: var(--text-tertiary);
}

.review-panel__feature-note {
  flex-shrink: 0;
}

.review-panel__feedback {
  margin-top: 16px;
}

.review-panel__feedback-title {
  margin: 0 0 8px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.review-panel__feedback-list {
  padding: 0;
  margin: 0;
  list-style: none;
}

.review-panel__feedback-item {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 8px 10px;
  font-size: 12px;
  border-bottom: 1px solid var(--border-muted);

  &:last-child {
    border-bottom: none;
  }
}

.review-panel__feedback-kind {
  flex-shrink: 0;
  padding: 1px 8px;
  font-size: 11px;
  border-radius: var(--radius-full);

  &--praise {
    color: var(--color-success);
    background: var(--color-success-bg);
  }

  &--suggestion {
    color: var(--color-primary);
    background: var(--color-primary-bg);
  }

  &--issue {
    color: var(--color-error);
    background: var(--color-error-bg);
  }
}

.review-panel__feedback-feature {
  flex-shrink: 0;
  color: var(--color-primary);
}

.review-panel__feedback-content {
  flex: 1;
  color: var(--text-primary);
}

.review-panel__feedback-time {
  flex-shrink: 0;
  font-size: 11px;
  color: var(--text-tertiary);
}

.review-panel__feedback-remove {
  flex-shrink: 0;
}

.review-panel__empty {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  padding: 14px;
  margin-top: 12px;
  font-size: 12px;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);

  .el-icon {
    font-size: 16px;
  }
}
</style>
