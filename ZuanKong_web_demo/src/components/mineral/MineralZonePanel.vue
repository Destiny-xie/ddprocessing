<template>
  <div class="mineral-panel">
    <div class="mineral-panel__controls">
      <div class="mineral-panel__control">
        <span class="mineral-panel__label">钻孔</span>
        <el-select v-model="holeCode" size="small" style="width: 120px">
          <el-option v-for="h in holeOptions" :key="h" :label="h" :value="h" />
        </el-select>
      </div>
      <div class="mineral-panel__control">
        <span class="mineral-panel__label">边界品位 Au</span>
        <el-slider v-model="boundaryGrade" :min="0.1" :max="2" :step="0.1" style="width: 180px" />
        <span class="mineral-panel__value">{{ boundaryGrade.toFixed(1) }} g/t</span>
      </div>
      <div class="mineral-panel__control">
        <span class="mineral-panel__label">夹石剔除厚度</span>
        <el-slider v-model="maxWaste" :min="0" :max="10" :step="0.5" style="width: 180px" />
        <span class="mineral-panel__value">{{ maxWaste.toFixed(1) }} m</span>
      </div>
      <div class="mineral-panel__control">
        <span class="mineral-panel__label">最低矿段厚度</span>
        <el-slider v-model="minThickness" :min="0" :max="5" :step="0.5" style="width: 160px" />
        <span class="mineral-panel__value">{{ minThickness.toFixed(1) }} m</span>
      </div>
    </div>

    <div class="mineral-panel__result">
      <span class="mineral-panel__result-tag">
        圈定疑似矿化段 <b>{{ result.segments.length }}</b> 段
      </span>
      <span class="mineral-panel__result-hint">深度轴自上而下 · 绿色带为疑似矿化段 · 橙色虚线为边界品位</span>
    </div>

    <MineralChart
      :points="result.points"
      :segments="result.segments"
      :boundary-grade="boundaryGrade"
      :max-depth="maxDepth"
    />

    <div class="mineral-panel__body">
      <!-- 汇总表 -->
      <div class="mineral-panel__table">
        <div class="mineral-panel__table-head">
          <span class="mineral-panel__table-title">疑似矿化段汇总</span>
          <span class="mineral-panel__table-hint">点击行查看五证据评分</span>
        </div>
        <div class="mineral-panel__tr mineral-panel__tr--head">
          <span>段号</span><span>起止 (m)</span><span>厚度</span><span>平均 Au</span><span>峰值 Au</span><span>主要岩性</span><span>强度</span>
        </div>
        <div
          v-for="seg in result.segments"
          :key="seg.id"
          class="mineral-panel__tr"
          :class="{ 'mineral-panel__tr--active': selectedId === seg.id }"
          @click="selectedId = seg.id"
        >
          <span class="mineral-panel__seg-id">S{{ seg.id }}</span>
          <span class="mineral-panel__cell-mono">{{ seg.from.toFixed(0) }}–{{ seg.to.toFixed(0) }}</span>
          <span class="mineral-panel__cell-mono">{{ seg.thickness }} m</span>
          <span class="mineral-panel__cell-mono mineral-panel__au">{{ seg.avgAu }} g/t</span>
          <span class="mineral-panel__cell-mono">{{ seg.peakAu }} g/t</span>
          <span>{{ seg.hostRock }}</span>
          <span class="mineral-panel__strength" :class="`mineral-panel__strength--${seg.strength}`">{{ seg.strength }}</span>
        </div>
        <div v-if="!result.segments.length" class="mineral-panel__empty">
          当前参数下未圈出疑似矿化段，请降低边界品位或调整夹石剔除厚度。
        </div>
      </div>

      <!-- 证据评分 -->
      <div class="mineral-panel__evidence">
        <div class="mineral-panel__evidence-head">
          <span class="mineral-panel__table-title">五证据线性评分</span>
          <el-tag v-if="selected" size="small" effect="light">S{{ selected.id }} · {{ selected.from.toFixed(0) }}–{{ selected.to.toFixed(0) }}m</el-tag>
        </div>
        <template v-if="selected">
          <div v-for="e in selected.evidence" :key="e.key" class="evidence-row">
            <span class="evidence-row__label">{{ e.label }}</span>
            <span class="evidence-row__weight">权重 {{ (e.weight * 100).toFixed(0) }}%</span>
            <div class="evidence-row__bar">
              <div class="evidence-row__fill" :style="{ width: `${e.score * 100}%` }" />
            </div>
            <span class="evidence-row__score">{{ e.score.toFixed(2) }}</span>
            <span class="evidence-row__contrib">+{{ (e.score * e.weight).toFixed(3) }}</span>
          </div>
          <div class="evidence-row evidence-row--total">
            <span class="evidence-row__label">综合评分</span>
            <span class="evidence-row__weight" />
            <div class="evidence-row__bar">
              <div class="evidence-row__fill evidence-row__fill--total" :style="{ width: `${selected.totalScore * 100}%` }" />
            </div>
            <span class="evidence-row__score evidence-row__score--total">{{ selected.totalScore }}</span>
            <span class="evidence-row__contrib evidence-row__contrib--total">{{ selected.strength }}</span>
          </div>
          <p class="mineral-panel__metal">金属量参考估算：<b>{{ selected.metalEstimate.toLocaleString() }}</b>（示意值，仅用于演示评分口径）</p>
        </template>
        <div v-else class="mineral-panel__empty">请点击上方汇总表中的疑似矿化段，查看其五证据评分。</div>
      </div>
    </div>

    <div class="mineral-panel__note">
      <el-icon><InfoFilled /></el-icon>
      合规提示：以上为「疑似矿化段」参考圈定与评分，供勘查决策参考，不构成矿体或资源储量的确定结论；最终应以地质解释与规范计算为准。
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { InfoFilled } from "@element-plus/icons-vue";
import MineralChart from "@/components/charts/MineralChart.vue";
import { computeSegments, type MineralSegment } from "@/mock/mineralData";
import { samplingRows, HOLE_CODES } from "@/mock/drillData";

const holeOptions = HOLE_CODES;

const holeCode = ref("ZK8701");
const boundaryGrade = ref(0.5);
const maxWaste = ref(2);
const minThickness = ref(1);
const selectedId = ref<number | null>(null);

const maxDepth = computed(() => {
  const rows = samplingRows.filter((r) => r.钻孔编号 === holeCode.value);
  return Math.max(...rows.map((r) => r.孔段终止), 60);
});

const result = computed(() =>
  computeSegments(holeCode.value, boundaryGrade.value, maxWaste.value, minThickness.value)
);

const selected = computed<MineralSegment | undefined>(() =>
  result.value.segments.find((s) => s.id === selectedId.value)
);

watch(holeCode, () => {
  selectedId.value = null;
});
watch(boundaryGrade, () => {
  selectedId.value = null;
});
watch(result, () => {
  if (selectedId.value && !result.value.segments.some((s) => s.id === selectedId.value)) {
    selectedId.value = null;
  }
});
</script>

<style scoped lang="scss">
.mineral-panel__controls {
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

.mineral-panel__control {
  display: flex;
  gap: 8px;
  align-items: center;
}

.mineral-panel__label {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
}

.mineral-panel__value {
  font-size: 12px;
  font-family: var(--font-mono);
  color: var(--color-primary);
}

.mineral-panel__result {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 8px;
}

.mineral-panel__result-tag {
  font-size: 13px;
  color: var(--text-primary);

  b {
    color: var(--color-success);
  }
}

.mineral-panel__result-hint {
  font-size: 11px;
  color: var(--text-tertiary);
}

.mineral-panel__body {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 14px;
  margin-top: 14px;

  @media (max-width: 1100px) {
    grid-template-columns: 1fr;
  }
}

.mineral-panel__table,
.mineral-panel__evidence {
  padding: 14px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.mineral-panel__table-head,
.mineral-panel__evidence-head {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.mineral-panel__table-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.mineral-panel__table-hint {
  font-size: 11px;
  color: var(--text-tertiary);
}

.mineral-panel__tr {
  display: grid;
  grid-template-columns: 0.5fr 1fr 0.8fr 1fr 1fr 1.2fr 0.7fr;
  gap: 8px;
  align-items: center;
  padding: 7px 10px;
  font-size: 12px;
  color: var(--text-primary);
  border-bottom: 1px solid var(--border-muted);
  cursor: pointer;
  transition: background var(--transition-fast);

  &:hover {
    background: var(--color-primary-bg);
  }

  &--active {
    background: var(--color-success-bg);
  }

  &--head {
    font-weight: 500;
    color: var(--text-tertiary);
    background: var(--bg-subtle);
    cursor: default;

    &:hover {
      background: var(--bg-subtle);
    }
  }
}

.mineral-panel__seg-id {
  font-weight: 600;
  color: var(--color-success);
}

.mineral-panel__cell-mono {
  font-family: var(--font-mono);
  font-size: 11px;
}

.mineral-panel__au {
  font-weight: 600;
  color: var(--color-warning);
}

.mineral-panel__strength {
  padding: 1px 8px;
  font-size: 11px;
  font-weight: 600;
  text-align: center;
  border-radius: var(--radius-full);

  &--强 {
    color: var(--color-error);
    background: var(--color-error-bg);
  }

  &--中 {
    color: var(--color-warning);
    background: var(--color-warning-bg);
  }

  &--弱 {
    color: var(--text-secondary);
    background: var(--bg-subtle);
  }
}

.evidence-row {
  display: grid;
  grid-template-columns: 0.9fr 0.8fr 1fr 0.5fr 0.6fr;
  gap: 10px;
  align-items: center;
  padding: 6px 0;

  &--total {
    padding-top: 10px;
    margin-top: 6px;
    border-top: 1px dashed var(--border-default);
  }
}

.evidence-row__label {
  font-size: 12px;
  color: var(--text-primary);
}

.evidence-row__weight {
  font-size: 11px;
  color: var(--text-tertiary);
}

.evidence-row__bar {
  height: 8px;
  overflow: hidden;
  background: var(--bg-subtle);
  border-radius: var(--radius-full);
}

.evidence-row__fill {
  height: 100%;
  background: var(--color-primary);
  border-radius: var(--radius-full);
  transition: width var(--transition-base);

  &--total {
    background: linear-gradient(90deg, var(--color-success), var(--color-warning));
  }
}

.evidence-row__score {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--text-primary);

  &--total {
    font-weight: 700;
    color: var(--color-success);
  }
}

.evidence-row__contrib {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-tertiary);

  &--total {
    color: var(--color-success);
  }
}

.mineral-panel__metal {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--text-secondary);

  b {
    color: var(--color-primary);
  }
}

.mineral-panel__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 18px;
  font-size: 12px;
  color: var(--text-tertiary);
  background: var(--bg-subtle);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);
}

.mineral-panel__note {
  display: flex;
  gap: 6px;
  align-items: flex-start;
  padding: 10px 12px;
  margin-top: 14px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--color-warning);
  background: var(--color-warning-bg);
  border: 1px solid var(--color-warning-border);
  border-radius: var(--radius-md);

  .el-icon {
    margin-top: 2px;
  }
}
</style>
