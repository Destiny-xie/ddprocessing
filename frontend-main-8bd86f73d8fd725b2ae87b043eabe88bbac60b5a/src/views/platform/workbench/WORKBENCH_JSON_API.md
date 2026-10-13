# Workbench 组件 JSON 契约（后端对接文档）

> 前端 Demo 页面：`WorkbenchDemoView.vue`  
> TypeScript 类型定义：`types.ts`  
> 完整 Mock 示例：`demo/mockData.ts`

Workbench 页面由后端返回的 **JSON** 驱动渲染。前端入口组件为 `WorkbenchPageLayout`，接收 `page: WorkbenchPageData`，按 `blocks[]` 逐块渲染 Card + 内容组件。

---

## 1. 架构概览

```
WorkbenchPageData
├── 页面元信息（标题、状态、布局、步骤条）
└── blocks[]                    ← 内容区块数组
    ├── WorkbenchBlockRenderer  ← Card 壳（title / subtitle）
    └── WorkbenchBlockContent   ← 按 type 分发到原子组件
```

**设计原则**

- **Card 与内容分离**：`title` / `subtitle` 由 Block 层统一提供；原子组件（指标卡、图表等）只负责渲染 `data`。
- **纯数据驱动**：后端 JSON 不含 Vue 组件引用；图标使用字符串 `icon` key，前端映射为 Element Plus Icons。
- **布局**：默认 `two-column` 双栏网格；`span: "full"` 的 block 横跨整行。

**前端事件**

| 事件 | 触发场景 | 参数 |
|------|----------|------|
| `action-click` | 用户点击 `action-panel` 中的按钮 | `action.id`（字符串） |

---

## 2. 页面级结构 `WorkbenchPageData`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `pageTitle` | `string` | ✅ | 页面主标题 |
| `pageSubtitle` | `string` | | 页面副标题 |
| `pageTag` | `string` | | 页头场景标签，如「磁干扰补偿」 |
| `pageTagIcon` | `WorkbenchIconKey` | | 标签图标 |
| `status` | `"completed" \| "current" \| "pending" \| "rejected"` | | 页头状态徽章样式（`rejected` 为拒绝/失败态，红色徽章 + 失败图标） |
| `statusLabel` | `string` | | 状态文案，如「已完成」 |
| `layout` | `"single" \| "two-column"` | | 区块布局，默认 `two-column` |
| `steps` | `WorkbenchStep[]` | | 顶部步骤条（可选） |
| `currentStep` | `number` | | 当前步骤索引（0-based） |
| `blocks` | `WorkbenchBlock[]` | ✅ | 内容区块列表 |

### 2.1 步骤条 `steps[]`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | `WorkbenchStepId` | 步骤唯一标识 |
| `label` | `string` | 步骤显示名称 |
| `icon` | `WorkbenchIconKey` | 步骤图标（待前端映射，建议与指标卡 icon 同规范） |

**`WorkbenchStepId` 枚举**

```
upload | health-check | diurnal-correction | aircraft-compensation
line-cleaning | normal-field-correction | leveling | reduction-extension
map-compilation | data-check | preprocess | rtp-calc | continuation-calc
quality-assessment | result-generation
```

---

## 3. 区块结构 `WorkbenchBlock`

每个 block 包含 Card 标题 + 内容类型 + 数据 payload。

### 3.1 公共字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | `string` | ✅ | 区块唯一 ID |
| `type` | `WorkbenchBlockType` | ✅ | 内容组件类型 |
| `title` | `string` | ✅ | Card 标题 |
| `subtitle` | `string` | | Card 副标题 |
| `span` | `"full"` | | 设为 `full` 时横跨整行 |

### 3.2 区块类型一览

| `type` | 组件 | 用途 |
|--------|------|------|
| `metric-grid` | `WorkbenchMetricGrid` | 指标卡片网格 |
| `bullet-list` | `WorkbenchBulletList` | 要点 / 结论文本列表 |
| `line-chart` | `WorkbenchLineChart` | 单系列折线图 + 基线 |
| `comparison-chart` | `WorkbenchLineChart` | 多系列对比折线图 |
| `scatter-chart` | `WorkbenchScatterChart` | 空间散点图（测线等） |
| `stats-table` | `WorkbenchStatsTable` | 统计表格 |
| `action-panel` | `WorkbenchActionButtons` | 操作按钮组 |
| `result-map` | `WorkbenchResultMap` | 结果等值线图（Tab + 缩略图） |
| `composite` | — | 组合多个子内容（无 Card 标题的子块） |

---

## 4. 各类型 `data` 字段说明

### 4.1 `metric-grid` — 指标网格

```json
{
  "columns": 2,
  "items": [
    {
      "label": "总体进度",
      "value": "100%",
      "hint": "已完成",
      "theme": "green",
      "icon": "circleCheckFilled",
      "progress": 100
    }
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `columns` | `2 \| 4` | | 列数，默认 `2` |
| `items` | `WorkbenchMetricItem[]` | ✅ | 指标项列表 |

**`WorkbenchMetricItem`**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `label` | `string` | ✅ | 指标名称 |
| `value` | `string` | ✅ | 指标值（已格式化的展示文本） |
| `theme` | `"green" \| "blue" \| "orange" \| "slate" \| "red"` | ✅ | 主题色 |
| `icon` | `WorkbenchIconKey` | ✅ | 图标 key（与 `progress` 二选一） |
| `hint` | `string` | | 次级说明 |
| `progress` | `number` | | 0–100，展示环形进度（与 `icon` 二选一） |

---

### 4.2 `bullet-list` — 要点列表

```json
{
  "variant": "numbered",
  "items": [
    "已自动识别并裁切测线两端与转弯段。",
    "剩余测线点密度满足网格化要求。"
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `items` | `string[]` | ✅ | 文本条目 |
| `variant` | `"info" \| "primary" \| "numbered"` | | 样式，`info` 为默认 |

---

### 4.3 `line-chart` — 单系列折线图

```json
{
  "legend": "日变基值 49400.4 nT（均值）",
  "baseValue": 49400.4,
  "unit": "nT",
  "yMin": 48000,
  "yMax": 49600,
  "yStep": 400,
  "points": [
    { "time": "00:00", "value": 48980 },
    { "time": "12:00", "value": 49560 }
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `points` | `{ time: string, value: number }[]` | ✅ | 数据点 |
| `baseValue` | `number` | ✅ | Y 轴基线值（虚线标记） |
| `unit` | `string` | ✅ | Y 轴单位 |
| `yMin` / `yMax` / `yStep` | `number` | ✅ | Y 轴范围与刻度间隔 |
| `legend` | `string` | | 右上角图例文案 |

---

### 4.4 `comparison-chart` — 对比折线图

```json
{
  "unit": "nT",
  "yMin": 46900,
  "yMax": 48600,
  "yStep": 200,
  "series": [
    {
      "name": "补偿前 Fluxgate_TF0",
      "style": "dashed",
      "color": "#93c5fd",
      "points": [
        { "time": "00:00", "value": 47280 },
        { "time": "24:00", "value": 47710 }
      ]
    },
    {
      "name": "补偿后 FluxgateTF_cali_filter",
      "style": "solid",
      "color": "#2563eb",
      "points": [
        { "time": "00:00", "value": 47682 },
        { "time": "24:00", "value": 47690 }
      ]
    }
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `series` | `WorkbenchComparisonSeries[]` | ✅ | 对比系列 |
| `unit` | `string` | ✅ | Y 轴单位 |
| `yMin` / `yMax` / `yStep` | `number` | ✅ | Y 轴范围与刻度 |

**`WorkbenchComparisonSeries`**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `name` | `string` | ✅ | 系列名称（图例） |
| `style` | `"solid" \| "dashed"` | ✅ | 线型 |
| `points` | `{ time: string, value: number }[]` | ✅ | 数据点 |
| `color` | `string` | | 线条颜色（CSS 色值） |

---

### 4.5 `scatter-chart` — 空间散点图

```json
{
  "xLabel": "经度 (°E)",
  "yLabel": "纬度 (°N)",
  "xMin": 119.744,
  "xMax": 119.781,
  "yMin": 28.53,
  "yMax": 28.556,
  "series": [
    {
      "name": "原始测线",
      "symbol": "circle",
      "color": "#3b82f6",
      "points": [{ "lng": 119.745, "lat": 28.532 }]
    },
    {
      "name": "修正测线",
      "symbol": "triangle",
      "color": "#f97316",
      "points": [{ "lng": 119.746, "lat": 28.533 }]
    }
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `xLabel` / `yLabel` | `string` | ✅ | 轴标签 |
| `xMin` / `xMax` / `yMin` / `yMax` | `number` | ✅ | 坐标范围 |
| `series` | `WorkbenchScatterSeries[]` | ✅ | 散点系列 |

**`WorkbenchScatterSeries`**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `name` | `string` | ✅ | 系列名称 |
| `points` | `{ lng: number, lat: number }[]` | ✅ | 散点坐标 |
| `symbol` | `"circle" \| "triangle"` | | 点形状 |
| `color` | `string` | | 点颜色 |

---

### 4.6 `stats-table` — 统计表格

```json
{
  "columns": ["指标名称", "数值", "单位 / 备注"],
  "rows": [
    ["最大值", "49,407.62", "nT"],
    ["日变基值", "49,400.4", "nT（均值法）"]
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `columns` | `string[]` | ✅ | 表头 |
| `rows` | `string[][]` | ✅ | 行数据（与 columns 列数对应） |

---

### 4.7 `action-panel` — 操作按钮

```json
{
  "actions": [
    {
      "id": "save-revised",
      "label": "保存修订测线",
      "type": "primary",
      "icon": "folderOpened"
    },
    {
      "id": "restore-original",
      "label": "恢复原始",
      "type": "default",
      "icon": "document"
    }
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `actions` | `WorkbenchActionButton[]` | ✅ | 按钮列表 |

**`WorkbenchActionButton`**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | `string` | ✅ | 按钮唯一 ID，点击后通过 `action-click` 回传 |
| `label` | `string` | ✅ | 按钮文案 |
| `type` | `"primary" \| "default"` | ✅ | 按钮样式 |
| `icon` | `WorkbenchIconKey` | | 按钮图标 |

---

### 4.8 `result-map` — 结果等值线图

```json
{
  "tabs": [
    { "id": "rtp-contour", "label": "化极后等值线图", "recommended": true },
    { "id": "rtp-compare", "label": "化极前后对比" }
  ],
  "activeTabId": "rtp-contour",
  "thumbnails": [
    { "id": "before", "label": "化极前 ΔT（原始）" },
    { "id": "after", "label": "化极后 ΔT", "recommended": true }
  ],
  "activeThumbnailId": "after",
  "footerNote": "高度越大：浅部细节逐渐减少。",
  "unit": "nT",
  "valueMin": -700,
  "valueMax": 780,
  "xMin": 475000,
  "xMax": 478000,
  "yMin": 3152500,
  "yMax": 3154000,
  "theme": "blue",
  "seed": 11
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `tabs` | `{ id, label, recommended? }[]` | ✅ | 顶部 Tab |
| `thumbnails` | `{ id, label, recommended? }[]` | ✅ | 右侧缩略图 |
| `unit` | `string` | ✅ | 色标单位 |
| `valueMin` / `valueMax` | `number` | ✅ | 色标数值范围 |
| `xMin` / `xMax` / `yMin` / `yMax` | `number` | ✅ | 坐标范围 |
| `activeTabId` | `string` | | 默认激活 Tab |
| `activeThumbnailId` | `string` | | 默认激活缩略图 |
| `footerNote` | `string` | | 底部说明文字 |
| `theme` | `"blue" \| "green"` | | 色带主题（化极蓝 / 延拓绿） |
| `seed` | `number` | | 渲染种子（Demo 用于区分形态） |

> **注意**：当前 `result-map` 为前端 Demo 热力图模拟。实际上线时后端可替换为真实栅格数据 URL 或矩阵，需另行约定。

---

### 4.9 `composite` — 组合区块

`composite` 类型不含 `data`，改用 `children[]` 垂直堆叠多个原子内容（子块**无**独立 Card 标题）。

```json
{
  "id": "line-operations",
  "type": "composite",
  "title": "测线操作",
  "subtitle": "原始测线与修正测线 · 空间散点",
  "span": "full",
  "children": [
    {
      "type": "action-panel",
      "data": { "actions": [/* ... */] }
    },
    {
      "type": "scatter-chart",
      "data": { /* ... */ }
    }
  ]
}
```

**`children` 允许的 `type`**：`metric-grid` | `bullet-list` | `line-chart` | `comparison-chart` | `scatter-chart` | `stats-table` | `action-panel` | `result-map`（不含 `composite` 嵌套）。

---

## 5. 图标 Key 枚举 `WorkbenchIconKey`

后端传字符串，前端映射 Element Plus Icons：

| key | 含义 |
|-----|------|
| `medal` | 奖章 |
| `dataLine` | 数据线 |
| `compass` | 指南针 |
| `promotion` | 飞机 / 推广 |
| `trendCharts` | 趋势图 |
| `user` | 用户 |
| `circleCheckFilled` | 完成勾选 |
| `circleCloseFilled` | 失败 / 错误（红叉圆） |
| `magicStick` | 魔法棒 |
| `delete` | 删除 |
| `aim` | 瞄准 |
| `document` | 文档 |
| `refresh` | 刷新 |
| `crop` | 框选 |
| `folderOpened` | 文件夹 |

**主题色建议**：失败 / 错误类指标（如「失败架次」）使用 `theme: "red"` + `icon: "circleCloseFilled"`；成功类用 `green` + `circleCheckFilled`。

---

## 6. 完整页面示例：测线剪裁与清洗

以下为 `demoLineCleaningPage` 的 JSON 契约示例（散点数据已截短，实际上线时传完整坐标数组）。

```json
{
  "pageTitle": "测线剪裁与清洗",
  "pageSubtitle": "航向校正后测线已完成批量清洗，结果满足后续异常图生成要求。",
  "status": "completed",
  "statusLabel": "已完成",
  "layout": "two-column",
  "steps": [
    { "id": "aircraft-compensation", "label": "飞机磁干扰补偿", "icon": "promotion" },
    { "id": "line-cleaning", "label": "测线剪裁与清洗", "icon": "crop" },
    { "id": "map-compilation", "label": "异常图生成", "icon": "document" }
  ],
  "currentStep": 1,
  "blocks": [
    {
      "id": "summary",
      "type": "metric-grid",
      "title": "执行摘要",
      "subtitle": "麻铺地区 14 架次航向校正后测线已完成批量清洗",
      "data": {
        "columns": 2,
        "items": [
          {
            "label": "总体进度",
            "value": "100%",
            "hint": "已完成",
            "theme": "green",
            "icon": "circleCheckFilled",
            "progress": 100
          },
          {
            "label": "删除点数",
            "value": "11,549",
            "hint": "非平稳飞行段数据点",
            "theme": "orange",
            "icon": "delete"
          },
          {
            "label": "清洗率",
            "value": "10.08%",
            "hint": "已满足网格化输入条件",
            "theme": "green",
            "icon": "magicStick"
          },
          {
            "label": "下一步建议",
            "value": "进入异常图生成",
            "hint": "可按流程继续推进",
            "theme": "blue",
            "icon": "aim"
          }
        ]
      }
    },
    {
      "id": "conclusion",
      "type": "bullet-list",
      "title": "执行结论",
      "subtitle": "基于批量清洗统计与质检规则。",
      "data": {
        "variant": "numbered",
        "items": [
          "已自动识别并裁切测线两端与转弯段，删除非平稳飞行数据点 11,549 个。",
          "剩余测线点密度与分布满足网格化与异常图编制要求，离群点已剔除。",
          "14 架次清洗结果一致，建议按当前参数进入异常图生成步骤。",
          "输入输出文件已归档，可追溯至原始航磁批次与架次编号。"
        ]
      }
    },
    {
      "id": "line-operations",
      "type": "composite",
      "title": "测线操作",
      "subtitle": "原始测线与修正测线 · 空间散点",
      "span": "full",
      "children": [
        {
          "type": "action-panel",
          "data": {
            "actions": [
              { "id": "marquee-delete", "label": "框选删除", "type": "default", "icon": "crop" },
              { "id": "clear-selection", "label": "清空选区", "type": "default", "icon": "refresh" },
              { "id": "restore-original", "label": "恢复原始", "type": "default", "icon": "document" },
              { "id": "save-revised", "label": "保存修订测线", "type": "primary", "icon": "folderOpened" }
            ]
          }
        },
        {
          "type": "scatter-chart",
          "data": {
            "xLabel": "经度 (°E)",
            "yLabel": "纬度 (°N)",
            "xMin": 119.744,
            "xMax": 119.781,
            "yMin": 28.53,
            "yMax": 28.556,
            "series": [
              {
                "name": "原始测线",
                "symbol": "circle",
                "color": "#3b82f6",
                "points": [
                  { "lng": 119.745, "lat": 28.532 },
                  { "lng": 119.760, "lat": 28.534 }
                ]
              },
              {
                "name": "修正测线",
                "symbol": "triangle",
                "color": "#f97316",
                "points": [
                  { "lng": 119.746, "lat": 28.533 },
                  { "lng": 119.761, "lat": 28.535 }
                ]
              }
            ]
          }
        }
      ]
    }
  ]
}
```

---

## 7. 组件映射速查

| Block `type` | Vue 组件 | 数据来源 |
|--------------|----------|----------|
| `metric-grid` | `WorkbenchMetricGrid` → `WorkbenchMetricCard` | `data.items`, `data.columns` |
| `bullet-list` | `WorkbenchBulletList` | `data.items`, `data.variant` |
| `line-chart` | `WorkbenchLineChart` | `data.points`, `data.baseValue`, … |
| `comparison-chart` | `WorkbenchLineChart` | `data.series`, … |
| `scatter-chart` | `WorkbenchScatterChart` | `data.series`, 坐标范围 |
| `stats-table` | `WorkbenchStatsTable` | `data.columns`, `data.rows` |
| `action-panel` | `WorkbenchActionButtons` | `data.actions` |
| `result-map` | `WorkbenchResultMap` | 全部 `data` 字段 |
| `composite` | `WorkbenchBlockContent`（stack） | `children[]` |

Card 壳组件：`WorkbenchSection`（由 `WorkbenchBlockRenderer` 自动包裹，后端无需关心）。

---

## 8. 对接建议

1. **接口返回**：建议直接返回 `WorkbenchPageData` 结构，或包在 `{ data: WorkbenchPageData }` 中，与项目 API 规范统一即可。
2. **数值格式**：展示类字段（如 `"11,549"`、`"10.08%"`）由后端格式化后传入 `value`；图表类字段传原始 `number`。
3. **按钮交互**：前端监听 `action-click`，将 `action.id` 回传后端或触发路由跳转；具体语义由业务约定。
4. **步骤条**：可按场景传步骤子集（如测线页 3 步、化极页 5 步），`currentStep` 为 0-based 索引。
5. **扩展新类型**：新增 block 类型需前后端同步更新 `WorkbenchBlockType` 枚举及对应 `data` schema。
