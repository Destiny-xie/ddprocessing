<template>
  <div class="column-panel">
    <div class="column-panel__controls">
      <div class="column-panel__control">
        <span class="column-panel__label">钻孔</span>
        <el-select v-model="holeCode" size="small" style="width: 120px">
          <el-option v-for="h in holeOptions" :key="h" :label="h" :value="h" />
        </el-select>
      </div>
      <span class="column-panel__hint">钻孔柱状图（原图），可滚轮缩放、拖动查看；下方为孔段元素含量趋势</span>
    </div>

    <!-- 静态柱状图查看器（el-image 预览遮罩支持滚轮缩放 + 按住拖动） -->
    <div class="column-chart-viewer">
      <el-image
        :src="imageSrc"
        :alt="`${holeCode} 钻孔柱状图`"
        :preview-src-list="[imageSrc]"
        :initial-index="0"
        fit="contain"
        preview-teleported
        class="column-chart-viewer__img"
      >
        <template #error>
          <div class="column-chart-viewer__placeholder">
            <el-icon><Picture /></el-icon>
            <span>柱状图加载失败</span>
          </div>
        </template>
      </el-image>
      <div class="column-chart-viewer__toolbar">
        <span class="column-chart-viewer__name">{{ holeCode }} 钻孔柱状图</span>
        <el-button size="small" text type="primary" @click="openFull">
          <el-icon><FullScreen /></el-icon> 点击查看大图
        </el-button>
      </div>
    </div>

    <div class="column-panel__divider" />
    <WorkbenchSection title="孔段元素含量趋势" subtitle="按孔段统计的元素含量折线（真实化验数据），下拉选择元素">
      <ElementTrendChart :hole-code="holeCode" />
    </WorkbenchSection>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { FullScreen, Picture } from "@element-plus/icons-vue";
import ElementTrendChart from "@/components/charts/ElementTrendChart.vue";
import WorkbenchSection from "@/components/workbench/WorkbenchSection.vue";
import { HOLE_CODES } from "@/mock/drillData";

const holeOptions = HOLE_CODES;
const holeCode = ref(HOLE_CODES[0]);

const imageSrc = ref("");
function refreshSrc() {
  imageSrc.value = `/images/borehole-columns/${holeCode.value}.jpg`;
}
refreshSrc();
watch(holeCode, refreshSrc);

function openFull() {
  window.open(imageSrc.value, "_blank");
}
</script>

<style scoped lang="scss">
.column-panel__controls {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  align-items: center;
  padding: 12px 14px;
  margin-bottom: 12px;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.column-panel__control {
  display: flex;
  gap: 8px;
  align-items: center;
}

.column-panel__label {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
}

.column-panel__hint {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
}

// ---- 静态图查看器 ----
.column-chart-viewer {
  background: var(--bg-page);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.column-chart-viewer__img {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 72vh;
  cursor: zoom-in;

  :deep(.el-image__inner) {
    max-width: 100%;
    max-height: 100%;
  }
}

.column-chart-viewer__placeholder {
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  font-size: 13px;

  .el-icon {
    font-size: 32px;
  }
}

.column-chart-viewer__toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  padding: 8px 14px;
  background: var(--bg-subtle);
  border-top: 1px solid var(--border-default);
}

.column-chart-viewer__name {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-primary);
}

.column-panel__divider {
  height: 1px;
  margin: 14px 0;
  background: var(--border-default);
}
</style>