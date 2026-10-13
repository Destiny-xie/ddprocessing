<template>
  <div class="aux-panel">
    <!-- 模块切换：标签 + 左右箭头 -->
    <div class="aux-tabs">
      <button
        type="button"
        class="aux-tabs__arrow"
        :disabled="activeIndex === 0"
        aria-label="上一个模块"
        @click="step(-1)"
      >
        <el-icon><ArrowLeft /></el-icon>
      </button>

      <div class="aux-tabs__list">
        <button
          v-for="(m, i) in modules"
          :key="m.key"
          type="button"
          class="aux-tab"
          :class="{ 'aux-tab--active': i === activeIndex }"
          @click="activeIndex = i"
        >
          <el-icon v-if="m.icon" class="aux-tab__icon"><component :is="m.icon" /></el-icon>
          <span>{{ m.label }}</span>
        </button>
      </div>

      <button
        type="button"
        class="aux-tabs__arrow"
        :disabled="activeIndex === modules.length - 1"
        aria-label="下一个模块"
        @click="step(1)"
      >
        <el-icon><ArrowRight /></el-icon>
      </button>
    </div>

    <!-- 模块内容区 -->
    <div class="aux-panel__content">
      <!-- ① 钻孔空间分布（三维） -->
      <div v-if="activeKey === 'spatial'">
        <div class="aux-module">
          <p class="aux-module__desc">X/Y = 经纬度 · Z = 深度，柱体按岩性着色，倾角/方位角已计入轨迹；左键旋转、滚轮缩放、右键平移。</p>
          <Borehole3DView />
        </div>
      </div>

      <!-- ② 元素富集比 / 特征强度 -->
      <div v-else-if="activeKey === 'enrichment'">
        <div class="aux-module">
          <p class="aux-module__desc">富集比 = 样品均值 ÷ 区域背景值，特征强度反映元素偏离背景的显著性。</p>
          <div class="aux-metrics">
            <div
              v-for="s in elementStats"
              :key="s.key"
              class="aux-metric"
              :class="`aux-metric--${s.enrichment >= 1.5 ? 'hot' : s.enrichment >= 1 ? 'warm' : 'cool'}`"
            >
              <span class="aux-metric__name">{{ ELEMENTS.find((e) => e.key === s.key)?.label }}</span>
              <span class="aux-metric__enrich">富集比 <b>{{ s.enrichment }}</b></span>
              <span class="aux-metric__intensity">特征强度 <b>{{ s.intensity }}</b></span>
            </div>
          </div>
          <BarChart
            :labels="elementStats.map((s) => ELEMENTS.find((e) => e.key === s.key)!.label)"
            :values="elementStats.map((s) => s.enrichment)"
            unit="富集比"
            color="#d97706"
            :height="240"
          />
        </div>
      </div>

      <!-- ③ 围岩岩性构成 -->
      <div v-else-if="activeKey === 'wallrock'">
        <div class="aux-module">
          <p class="aux-module__desc">矿化相关岩性 vs 围岩样品占比，辅助判断矿化段围岩环境。</p>
          <WorkbenchMetricGrid
            :columns="2"
            :items="[
              { label: '围岩（非矿化）', value: wallRockShare.wallRock.toLocaleString(), theme: 'blue', icon: 'document', hint: `占比 ${wallRockShare.wallRockPct}%` },
              { label: '矿化相关岩性', value: wallRockShare.ore.toLocaleString(), theme: 'orange', icon: 'magicStick', hint: `占比 ${wallRockShare.orePct}%` },
            ]"
          />
          <div class="aux-litho">
            <div v-for="l in topLitho" :key="l.name" class="aux-litho__row">
              <span class="aux-litho__name">{{ l.name }}</span>
              <div class="aux-litho__bar">
                <div class="aux-litho__fill" :style="{ width: `${(l.count / maxLitho) * 100}%` }" />
              </div>
              <span class="aux-litho__count">{{ l.count }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- ④ 元素品位统计明细 -->
      <div v-else-if="activeKey === 'stats'">
        <div class="aux-module">
          <p class="aux-module__desc">各元素均值 / 标准差 / 背景值 / 富集比 / 特征强度与高于背景样品数。</p>
          <WorkbenchStatsTable
            :columns="['元素', '均值', '标准差', '背景值', '富集比', '特征强度', '>背景样品']"
            :rows="elementRows"
          />
        </div>
      </div>

      <!-- ⑤ 样品长度分布 -->
      <div v-else>
        <div class="aux-module">
          <p class="aux-module__desc">采样间距质量参考，样品长度集中区间说明采样规整度。</p>
          <BarChart
            :labels="lengthHistogram.labels"
            :values="lengthHistogram.counts"
            unit="件"
            color="#2563eb"
            :height="260"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { ArrowLeft, ArrowRight, Aim, DataLine, Grid, Histogram, Odometer } from "@element-plus/icons-vue";
import type { Component } from "vue";
import WorkbenchMetricGrid from "@/components/workbench/WorkbenchMetricGrid.vue";
import WorkbenchStatsTable from "@/components/workbench/WorkbenchStatsTable.vue";
import BarChart from "@/components/charts/BarChart.vue";
import Borehole3DView from "@/components/charts/Borehole3DView.vue";
import {
  elementStats,
  lengthHistogram,
  lithologyDistribution,
  wallRockShare,
} from "@/mock/legacyStats";
import { ELEMENTS } from "@/mock/drillData";

// ---- 5 个模块定义 ----
interface AuxModule {
  key: string;
  label: string;
  icon: Component;
}

const modules: AuxModule[] = [
  { key: "spatial", label: "钻孔空间分布", icon: Aim },
  { key: "enrichment", label: "元素富集比 / 特征强度", icon: DataLine },
  { key: "wallrock", label: "围岩岩性构成", icon: Grid },
  { key: "stats", label: "元素品位统计明细", icon: Histogram },
  { key: "length", label: "样品长度分布", icon: Odometer },
];

const activeIndex = ref(0);
const activeKey = computed(() => modules[activeIndex.value].key);

function step(dir: 1 | -1) {
  activeIndex.value = Math.min(
    modules.length - 1,
    Math.max(0, activeIndex.value + dir)
  );
}

// ---- 派生数据 ----
const topLitho = computed(() => lithologyDistribution.slice(0, 8));
const maxLitho = computed(() => Math.max(...topLitho.value.map((l) => l.count), 1));

const elementRows = computed(() =>
  elementStats.map((s) => {
    const meta = ELEMENTS.find((e) => e.key === s.key)!;
    return [
      meta.label,
      s.mean.toFixed(3),
      s.variance.toFixed(2),
      s.background.toString(),
      s.enrichment.toFixed(2),
      s.intensity.toFixed(2),
      s.samplesAbove.toLocaleString(),
    ];
  })
);
</script>

<style scoped lang="scss">
.aux-panel {
  width: 100%;
}

// ---- 模块切换条 ----
.aux-tabs {
  display: flex;
  gap: 6px;
  align-items: center;
  padding: 10px 14px;
  margin-bottom: 14px;
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.aux-tabs__arrow {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  padding: 0;
  font-size: 14px;
  color: var(--text-secondary);
  cursor: pointer;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);
  transition:
    color var(--transition-fast),
    background var(--transition-fast),
    border-color var(--transition-fast);

  &:hover:not(:disabled) {
    color: var(--color-primary);
    border-color: var(--color-primary-border);
  }

  &:disabled {
    opacity: 0.35;
    cursor: not-allowed;
  }
}

.aux-tabs__list {
  display: flex;
  flex: 1;
  flex-wrap: wrap;
  gap: 4px;
  justify-content: center;
  min-width: 0;
}

.aux-tab {
  display: inline-flex;
  gap: 5px;
  align-items: center;
  padding: 5px 12px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-secondary);
  cursor: pointer;
  white-space: nowrap;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-full);
  transition:
    color var(--transition-fast),
    background var(--transition-fast),
    border-color var(--transition-fast);

  &:hover {
    color: var(--text-primary);
    background: var(--bg-page);
  }

  &--active {
    color: var(--color-primary);
    background: var(--surface-bg);
    border-color: var(--color-primary-border);
    box-shadow: var(--surface-shadow-sm);
  }
}

.aux-tab__icon {
  font-size: 14px;
}

// ---- 模块内容 ----
.aux-module {
  padding: 16px 18px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
}

.aux-module__desc {
  margin: 0 0 14px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-secondary);
}

// 富集比指标卡（紧凑单行）
.aux-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 8px;
  margin-bottom: 14px;
}

.aux-metric {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px 10px;
  border-radius: var(--radius-md);

  &--hot {
    color: var(--color-error);
    background: var(--color-error-bg);
    border: 1px solid var(--color-error-border);
  }

  &--warm {
    color: var(--color-warning);
    background: var(--color-warning-bg);
    border: 1px solid var(--color-warning-border);
  }

  &--cool {
    color: var(--text-secondary);
    background: var(--bg-subtle);
    border: 1px solid var(--border-default);
  }
}

.aux-metric__name {
  font-size: 11px;
  font-weight: 600;
}

.aux-metric__enrich {
  font-size: 12px;
  line-height: 1.4;

  b {
    font-size: 14px;
    font-weight: 700;
  }
}

.aux-metric__intensity {
  font-size: 11px;
  line-height: 1.4;

  b {
    font-size: 12px;
    font-weight: 700;
  }
}

// 围岩岩性条形
.aux-litho {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin-top: 16px;
}

.aux-litho__row {
  display: grid;
  grid-template-columns: 150px 1fr 52px;
  gap: 10px;
  align-items: center;
}

.aux-litho__name {
  font-size: 12px;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.aux-litho__bar {
  height: 8px;
  overflow: hidden;
  background: var(--bg-subtle);
  border-radius: var(--radius-full);
}

.aux-litho__fill {
  height: 100%;
  background: var(--color-info);
  border-radius: var(--radius-full);
}

.aux-litho__count {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-secondary);
  text-align: right;
}
</style>