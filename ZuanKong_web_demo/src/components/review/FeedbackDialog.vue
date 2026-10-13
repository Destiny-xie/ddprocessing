<template>
  <el-dialog
    v-model="visible"
    :title="featureId ? `对功能「${featureLabel}」填写修改意见` : '填写修改意见'"
    width="520px"
    align-center
    destroy-on-close
  >
    <div class="feedback-dialog__hint">
      该窗口用于评审演示：你填写的内容会记录在当前页面下方，用于确认功能形态是否合适、需要如何修改。
    </div>
    <el-form label-position="top" hide-required-asterisk>
      <el-form-item label="意见类型">
        <el-radio-group v-model="form.kind">
          <el-radio-button value="praise">肯定</el-radio-button>
          <el-radio-button value="suggestion">建议</el-radio-button>
          <el-radio-button value="issue">问题</el-radio-button>
        </el-radio-group>
      </el-form-item>
      <el-form-item v-if="!featureId" label="关联功能">
        <el-select v-model="form.featureId" clearable placeholder="整页（不指定具体功能）" style="width: 100%">
          <el-option
            v-for="f in features"
            :key="f.id"
            :label="f.label"
            :value="f.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="意见内容">
        <el-input
          v-model="form.content"
          type="textarea"
          :rows="4"
          resize="none"
          maxlength="500"
          show-word-limit
          placeholder="请描述：该功能形态是否合适？希望如何调整？哪些细节需要修改？"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :disabled="!form.content.trim()" @click="handleSubmit">
        提交意见
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import { useReviewStore, type PageKey, type FeedbackKind } from "@/stores/review";

const props = defineProps<{
  pageKey: PageKey;
  featureId?: string;
}>();

const reviewStore = useReviewStore();
const features = computed(() => reviewStore.pageMeta(props.pageKey).features);

const visible = defineModel<boolean>({ required: true });

const form = reactive<{ kind: FeedbackKind; featureId?: string; content: string }>({
  kind: "suggestion",
  featureId: props.featureId,
  content: "",
});

const featureLabel = computed(() => {
  if (!props.featureId) return "";
  return reviewStore.pageMeta(props.pageKey).features.find((f) => f.id === props.featureId)?.label ?? "";
});

function handleSubmit() {
  reviewStore.addFeedback({
    pageKey: props.pageKey,
    featureId: form.featureId,
    kind: form.kind,
    content: form.content.trim(),
  });
  ElMessage.success("修改意见已提交");
  visible.value = false;
  form.content = "";
}
</script>

<style scoped lang="scss">
.feedback-dialog__hint {
  padding: 10px 12px;
  margin-bottom: 16px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-secondary);
  background: var(--color-primary-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-md);
}
</style>
