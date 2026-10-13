<template>
  <el-drawer v-model="visible" title="更多统计" size="640px" destroy-on-close>
    <div class="more-stats">
      <div class="more-stats__grid">
        <div class="more-stats__block">
          <h4 class="more-stats__title">孔深分布</h4>
          <BarChart :labels="depthHistogram.labels" :values="depthHistogram.counts" :height="200" />
        </div>
        <div class="more-stats__block">
          <h4 class="more-stats__title">样品长度分布</h4>
          <BarChart :labels="lengthHistogram.labels" :values="lengthHistogram.counts" :height="200" />
        </div>
      </div>

      <div class="more-stats__block">
        <h4 class="more-stats__title">元素品位统计 · 富集比 / 特征强度</h4>
        <WorkbenchStatsTable :columns="['元素', '均值', '标准差', '背景值', '富集比', '特征强度', '>背景样品']" :rows="elementRows" />
      </div>

      <div class="more-stats__block">
        <h4 class="more-stats__title">岩性样品分布（围岩占比 {{ wallRockShare.wallRockPct }}%）</h4>
        <BarChart
          :labels="topLitho.map((l) => l.name)"
          :values="topLitho.map((l) => l.count)"
          color="#8f9bb3"
          :height="220"
        />
        <p class="more-stats__note">
          围岩（非矿化岩性）{{ wallRockShare.wallRock.toLocaleString() }} 件 · 矿化相关岩性 {{ wallRockShare.ore.toLocaleString() }} 件（{{ wallRockShare.orePct }}%）
        </p>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { computed } from "vue";
import BarChart from "@/components/charts/BarChart.vue";
import WorkbenchStatsTable from "@/components/workbench/WorkbenchStatsTable.vue";
import {
  elementStats,
  depthHistogram,
  lengthHistogram,
  lithologyDistribution,
  wallRockShare,
} from "@/mock/legacyStats";
import { ELEMENTS } from "@/mock/drillData";

const visible = defineModel<boolean>({ required: true });

const topLitho = computed(() => lithologyDistribution.slice(0, 8));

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
.more-stats__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.more-stats__block {
  padding: 14px;
  margin-bottom: 14px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
}

.more-stats__title {
  margin: 0 0 10px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.more-stats__note {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--text-secondary);
}
</style>
