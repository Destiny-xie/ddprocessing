# 钻孔数据处理 Agent · 前端演示

纯前端 Mock 演示页，用于展示「钻孔数据处理 Agent」的完整功能流程，涵盖数据集成、质量治理、深度分析到勘探线剖面与三维断层重建的全链路。**不依赖任何后端**，全部数据由固定种子生成的 Mock 数据驱动。

> 视觉与组件风格参考同目录下 `frontend-main-8bd86f73...`（Cal.com 白底 + Coinbase 信任蓝 `#2F6BFF`），技术栈与其一致：**Vue 3.5 + TypeScript + Vite 6 + UnoCSS + Element Plus 2.14 + ECharts 6 + vue-echarts**。

## 快速开始

```bash
cd ZuanKong_web_demo
npm install        # 已安装则跳过
npm run dev        # http://localhost:5173
```

- 构建：`npm run build`
- 类型检查：`npm run type-check`

## 演示内容

| 页面 | 路由 | 核心功能 |
|------|------|----------|
| ① 数据集成与结构化 | `/structuring` | 多源上传（扫描图/Word/Excel/PDF）→ OCR 解析动画 → 原始 vs 结构化对照 → 6 个逻辑对象表（钻孔信息/测斜记录/地质分层/采样化验/钻孔结构/地质事件）→ 分页/排序/搜索/单元格编辑/元素列切换 → 术语词典归一 → 地质定名审查 |
| ② 数据质量与异常治理 | `/quality` | 统计看板（钻孔总数/总进尺/样品总数/完整度）→ 11 项质检（fatal/high/medium/low 分级）→ 问题明细高亮定位 → 三条修复路线（自动修复/隔离留存/重新上传）→ 修复前后对比 → 更多统计 |
| ③ 矿化分析与柱状图编绘 | `/analysis` | 三个子页：**矿化段识别**（边界品位/夹石剔除厚度/最低矿段厚度滑块 + 品位-深度曲线 + 疑似矿化段汇总 + 五证据线性评分）/ **钻孔柱状图**（SVG 表头/表体花纹柱/元素品位柱/测斜/表尾，比例尺 1:200，导出 PDF/PNG）/ **辅助参考分析**（富集比/特征强度/围岩 + 钻孔 3D 空间分布） |
| ④ 勘探线剖面与三维重建 | `/section` | 两个子页：**勘探线剖面图**（28 幅地质剖面图浏览与切换，支持下载）/ **三维断层重建**（Three.js 3D 场景，断层面/迹线/岩心柱，F1/F2 断层解释与人工审核确认） |

### 处理流程步骤（8 步）

```
数据集成与结构化 → 质量检查与治理 → 数据统计分析 → 矿化段识别 → 柱状图编绘 → 勘探线剖面 → 三维断层重建 → 成果交付
```

顶栏「成果交付」提供**三层导出**：单项 CSV / 成果包 ZIP（含三表+日志）/ 处理日志（血缘）。

### 合规措辞

矿化段识别一律使用「**疑似矿化段**」「参考圈定」等表述，规避「矿体」「资源储量」等确定性词汇；页面上有合规提示条。

## Mock 数据

- `src/mock/drillData.ts`：60 钻孔，钻孔位置表 60 行、钻孔形态表 ~319 段、采样化验表 ~4180 行；旗舰钻孔 ZK301（柱状图）/ ZK8701（矿化段）为手工构造的品位剖面，其余按固定种子生成，并注入质控异常供 Page2 扫描发现
- `src/mock/qualityData.ts`：11 项质检规则，动态扫描三张表返回真实命中
- `src/mock/mineralData.ts`：疑似矿化段圈定算法（边界品位 + 夹石剔除 + 五证据评分）
- `src/mock/legacyStats.ts`：富集比/特征强度/围岩 + 直方图（基于质控后数据）
- `src/mock/processLog.ts` / `dictionary.ts`：处理血缘日志 / 术语词典

## 静态资源

- `public/images/sections/`：28 幅勘探线地质剖面图（JPG）
- `public/fault_scene_F1.html`：F1 断层面 × 岩心柱三维场景（Three.js）

## 目录结构

```
src/
  layouts/DemoLayout.vue       # 顶栏壳：导航 + 处理日志 + 三层导出
  views/                       # 四个页面
    Page1Structuring.vue       # 数据集成与结构化
    Page2Quality.vue           # 数据质量与异常治理
    Page3Analysis.vue          # 矿化分析与柱状图编绘
    Page4Section.vue           # 勘探线剖面与三维重建
  components/
    workbench/                 # 通用工作台组件（Section/StepBar/MetricGrid 等）
    charts/                    # BarChart / MineralChart / ColumnChart(SVG) / Borehole3DView
    tables/StdDataTable.vue    # 标准表：分页/排序/搜索/行内编辑/高亮
    mineral/                   # 矿化段识别面板
    column/                    # 柱状图面板
    aux/                       # 辅助分析面板
    quality/                   # 质量问题抽屉
    layout/                    # 处理日志抽屉
  stores/review.ts             # 流程进度 store + 页面元数据
  mock/                        # Mock 数据工厂
```
