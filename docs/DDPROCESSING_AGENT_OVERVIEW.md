# DDProcessing Agent 功能总览

> 生成日期：2026-09-11
> 以 `ZuanKong_web_demo` 前端演示的完整产品愿景为主线，对照当前 Agent 能力的覆盖情况

---

## 1. 架构总览

DDProcessing 基于 DeerFlow 框架，采用 **Operator → Tool → Skill** 三层架构：

| 层级 | 职责 | 当前数量 |
|---|---|---|
| **Skill** | 业务编排与决策 | **7 个** |
| **Tool** | 完整可执行任务（IO + 编排 + 结果组装） | **17 个** |
| **Operator** | 单一稳定计算能力（纯内存、无 IO） | **27 个** |

---

## 2. 全流程 Pipeline 对比

### ZuanKong_web_demo 目标管线（4 页 8 步）

```
① 数据集成与结构化
       ↓
② 质量检查与治理
       ↓
③ 矿化分析与柱状图编绘
  ├── 矿化段识别
  ├── 钻孔柱状图
  └── 辅助分析
       ↓
④ 勘探线剖面与三维重建
  ├── 勘探线剖面图
  └── 三维断层重建
       ↓
成果交付 + 评审确认
```

### 当前 Agent 覆盖管线（S0~S6，7 步）

```
S0：数据接入 ──────── 对应 ① 的小部分
  ↓
S1：质量检查与修复 ─── 对应 ②（覆盖核心逻辑）
  ↓
S2：特征提取 ──────── 对应 ③ 前置计算
  ↓
S3：品位对比 ──────── 对应 ③ 辅助分析
  ↓
S4：矿化评价 ──────── 对应 ③ 矿化段识别（覆盖核心逻辑）
  ↓
S5：统计图表 ──────── 简单图表
  ↓
S6：成果交付 ──────── 对应 成果交付（基础版）
```

### 覆盖颜色标识

| 颜色 | 含义 |
|---|---|
| 🟢 **已覆盖** | 核心逻辑已实现，与 Demo 规划一致 |
| 🟡 **部分覆盖** | 基础能力有，但缺少交互/可视化 |
| 🔴 **未开发** | 全新功能，当前 Agent 无对应实现 |

---

## 3. ① 数据集成与结构化

**ZuanKong_web_demo 目标**：多源数据上传 → OCR 识别 → 六张逻辑对象表 → 术语词典归一 → 地质定名审查

| 功能点 | Demo 目标 | 当前 Agent |
|---|---|---|
| 多源数据上传 | 手写扫描图 / Word / Excel / PDF 四类源 | 仅支持 CSV 格式（部分覆盖） |
| OCR 识别解析 | 扫描图识别 + 原文 vs 结构化对照 | Mock 清洗报告（部分覆盖） |
| 六张逻辑对象表 | 钻孔信息 / 测斜记录 / 地质分层 / 采样化验 / 钻孔结构 / 地质事件 | 单表宽表，无多表拆分（未开发） |
| 术语词典归一 | 可视化审查 + 地质定名人工确认 | run_lexicon_management 批量替换（已覆盖） |
| 表格操作 | 分页/排序/搜索/单元格编辑/元素列切换 | 无前端交互（未开发） |

---

## 4. ② 质量检查与治理

**ZuanKong_web_demo 目标**：统计看板 + 11 项质检 + 异常高亮定位 + 三条修复路线 + 修复前后对比

| 功能点 | Demo 目标 | 当前 Agent |
|---|---|---|
| 11 项质检规则 | fatal/high/medium/low 分级检测 | run_quality_check 完全实现，规则一致（已覆盖） |
| 三条修复路线 | 自动修复 / 隔离留存 / 重新上传 | run_quality_repair 完全实现，支持预览确认（已覆盖） |
| 修复前后对比 | before/after diff 可视化 | patch 返回 before/after 对比文本（已覆盖） |
| 统计看板 | 钻孔数/进尺/样品数/完整度卡片 | 文本输出，无可视化（未开发） |
| 异常高亮定位 | 表格中高亮问题行/单元格 | 文本列表（未开发） |
| 扩展统计面板 | 直方图联动等 | 无（未开发） |

---

## 5. ③ 矿化分析与柱状图编绘

**ZuanKong_web_demo 目标**：矿化段识别（交互式滑块）+ 五证据评分 + 品位-深度曲线 + 钻孔柱状图（SVG，1:200）+ 辅助分析（富集比/特征强度/围岩）+ 钻孔 3D 分布

| 功能点 | Demo 目标 | 当前 Agent |
|---|---|---|
| 矿化段识别 | 边界品位/夹石厚度滑块 → 品位-深度曲线 → 矿化段列表 | 三步评分流程完整，固定参数（已覆盖） |
| 五证据评分 | 品位厚度/岩性/蚀变/矿物/构造 | score_mineralization_confidence_tool 一致（已覆盖） |
| 交互式参数调节 | 滑块实时调整 | 固定参数调用（未开发） |
| 品位-深度曲线 | 交互式曲线图 | 文本输出（未开发） |
| 钻孔柱状图(SVG) | 表头/花纹柱/品位柱/测斜/表尾，1:200，导出 PDF/PNG | 仅 ECharts 3D 瀑布图（部分覆盖） |
| 富集比 | calc_feature_enrichment_ratio_tool | 已实现（已覆盖） |
| 特征强度 | run_feature_scoring(action="strength") | 已实现（已覆盖） |
| 围岩分析 | run_feature_scoring(action="wallrock") | 已实现（已覆盖） |
| 钻孔 3D 分布 | Borehole3DView | 无（未开发） |

---

## 6. ④ 勘探线剖面与三维重建

**ZuanKong_web_demo 目标**：28 幅勘探线地质剖面图浏览切换 + Three.js 三维断层重建（断层面/迹线/岩心柱）+ 断层解释人工审核

| 功能点 | Demo 目标 | 当前 Agent |
|---|---|---|
| 勘探线剖面图 | 28 幅剖面图展示与切换 | 无（未开发） |
| 三维断层重建 | Three.js 场景 + 断层面/迹线/岩心柱 | 无（未开发） |
| 断层人工审核 | 解释方案确认与修改意见 | 无（未开发） |

---

## 7. 成果交付与评审确认

**ZuanKong_web_demo 目标**：三层导出（单项 CSV / 成果包 ZIP / 处理日志）+ 合规措辞控制 + 逐页评审确认

| 功能点 | Demo 目标 | 当前 Agent |
|---|---|---|
| 成果交付 | 三层导出：CSV / ZIP / 日志 | delivery Tool 基础逻辑完整（已覆盖） |
| 合规控制 | 提示条 + 措辞审查 | 矿化评分禁止确定性词汇（已覆盖） |
| 评审流程 | 逐页确认开关 + 修改意见窗口 + 进度条 | 无（未开发） |
| 处理日志追溯 | 日志抽屉 + 血缘关系 | 无（未开发） |

---

## 8. 功能覆盖汇总

| 模块 | 覆盖情况 |
|---|---|
| ① 数据集成与结构化 | 1/5 功能已覆盖（术语词典归一） |
| ② 质量检查与治理 | 3/6 功能已覆盖（质检规则、修复路线、修复对比） |
| ③ 矿化分析与柱状图 | 5/9 功能已覆盖（矿化段识别、五证据评分、富集比、特征强度、围岩分析） |
| ④ 勘探线与三维重建 | 0/3 功能已覆盖（全部未开发） |
| 成果交付与评审 | 2/4 功能已覆盖（成果交付、合规控制） |
| **总计** | **11/27 功能已覆盖** |

---

## 9. 优先开发建议

| 优先级 | 功能 | 所属模块 | 工作量 | 说明 |
|---|---|---|---|---|
| P0 | 成果交付前端化 | 成果交付 | 小 | delivery Tool 已有后端，对接 UI |
| P1 | 钻孔柱状图 SVG | ③ 矿化分析 | 中 | 专业 1:200 柱状图，ECharts 可扩展 |
| P2 | 多源数据上传 | ① 数据集成 | 中 | 扩展 Word/Excel/PDF 支持 |
| P3 | 统计看板 | ② 质量检查 | 中 | QC 结果对接可视化仪表板 |
| P4 | 勘探线剖面 | ④ 勘探线 | 大 | 全新功能 |
| P5 | 三维断层重建 | ④ 三维重建 | 大 | 全新功能 |

---

## 10. Agent 路由规则

| 用户说的关键词 | 路由到 Skill |
|---|---|
| 上传、导入、清洗数据 | `data-ingestion` |
| 检查质量、QC、修复、隔离 | `quality-check` |
| 特征、词典、评分、岩性、蚀变 | `feature-extraction` |
| 品位对比、富集比、分箱 | `grade-contrast` |
| 矿化、评分、置信 | `mineralization` |
| 统计、图表、直方图、瀑布图 | `statistics` |
| 交付、打包、输出 | `delivery` |

---

## 11. 注册工具清单

| # | 工具名 | 文件 | Skill |
|---|---|---|---|
| 1 | `preview_preprocessing_report` | `data_ingestion.py` | data-ingestion |
| 2 | `confirm_cleaning_strategy` | `data_ingestion.py` | data-ingestion |
| 3 | `fetch_cleaned_dataset` | `data_ingestion.py` | data-ingestion |
| 4 | **`run_quality_check`** | `run_quality_check.py` | quality-check |
| 5 | **`run_single_quality_check`** | `run_single_quality_check.py` | quality-check |
| 6 | **`run_quality_repair`** | `run_quality_repair.py` | quality-check |
| 7 | **`run_lexicon_management`** | `run_lexicon_management.py` | feature-extraction |
| 8 | **`run_feature_scoring`** | `run_feature_scoring.py` | feature-extraction |
| 9 | `split_samples_by_threshold_tool` | `grade_contrast.py` | grade-contrast |
| 10 | `calc_feature_enrichment_ratio_tool` | `grade_contrast.py` | grade-contrast |
| 11 | `merge_adjacent_intervals_tool` | `mineralization.py` | mineralization |
| 12 | `score_mineralization_confidence_tool` | `mineralization.py` | mineralization |
| 13 | `apply_quality_penalty_tool` | `mineralization.py` | mineralization |
| 14 | `aggregate_geological_data_tool` | `statistics.py` | statistics |
| 15 | `render_thickness_histogram_tool` | `statistics.py` | statistics |
| 16 | `render_3d_waterfall_plot` | `statistics.py` | statistics |
| 17 | `validate_delivery_readiness` | `delivery.py` | delivery |
| 18 | `preview_delivery_package` | `delivery.py` | delivery |
| 19 | `build_delivery_package` | `delivery.py` | delivery |

**加粗** = 重构后新建（共 6 个）。

---

## 12. Operator 层清单

| Operator | 类别 | 所属 | 用途 |
|---|---|---|---|
| `standardize_depth_types` | Transform | 共享 | 深度列统一为 float64 |
| `compute_sample_length` | Transform | 共享 | 计算理论样长 |
| `normalize_au_grade` | Transform | 共享 | 品位规范化 |
| `fill_missing_au_grade` | Transform | 共享 | 缺失品位填充 |
| `align_lithology_upward` | Transform | 共享 | 岩性向上对齐 |
| `detect_sample_length_mismatch` | Signal | 质量检查 | 样长偏差 |
| `calc_adjacent_interval_delta` | Transform | 质量检查 | 深度差分计算 |
| `detect_depth_overlap_from_delta` | Signal | 质量检查 | 深度重叠 |
| `detect_depth_gap_from_delta` | Signal | 质量检查 | 深度间隙 |
| `detect_invalid_depth_order` | Signal | 质量检查 | 深度逆序 |
| `detect_core_gt_sample` | Signal | 质量检查 | 岩心超长 |
| `detect_coord_anomaly` | Signal | 质量检查 | 坐标量级异常 |
| `detect_survey_angle_ranges` | Signal | 质量检查 | 测斜角范围 |
| `detect_collar_coordinate_nulls` | Signal | 质量检查 | 坐标缺失 |
| `detect_collar_coordinate_zscore_outliers` | Signal | 质量检查 | 坐标离群 |
| `detect_length_inconsistency` | Signal | 质量检查 | 三表孔长不一致 |
| **`summarize_qc_results`** | Math | 质量检查 | **[NEW]** QC 分级统计 |
| `fix_sample_length` | Transform | 修复 | 样长修正 |
| `fix_depth_overlap` | Transform | 修复 | 重叠等分 |
| `close_depth_gap` | Transform | 修复 | 间隙闭合 |
| `generate_repair_diff` | Text | 修复 | 修复摘要 |
| `patch_dataframe` | Transform | 修复 | 批量修复 |
| **`split_dataframe`** | Transform | 修复 | **[NEW]** 数据隔离 |
| `score_favorable_lithology` | Signal | 特征提取 | 岩性评分 |
| `score_favorable_alteration` | Signal | 特征提取 | 蚀变评分 |
| `calculate_prospectivity_score` | Math | 特征提取 | 成矿有利度 |
| `analyze_feature_strength` | Signal | 特征提取 | 多阈值特征强度 |
| `analyze_wallrock_distribution` | Signal | 特征提取 | 围岩分析 |
| `extract_unique_tokens` | Text | 特征提取 | token 提取 |
| `filter_unmapped_terms` | Text | 特征提取 | 未登记词过滤 |
| `calc_similarity` | Text | 特征提取 | 相似度 |
| `filter_negation_words` | Text | 特征提取 | 否定词过滤 |
| `extract_indicator_keywords` | Text | 特征提取 | 指标关键词 |
| `cut_numeric_bins` | Transform | 品位对比 | Au 分箱 |
| `calc_group_hit_rate` | Math | 品位对比 | 分组命中率 |
| `divide_with_zero_protect` | Math | 品位对比 | 安全除法 |
| `calc_feature_enrichment_ratio` | Math | 品位对比 | 富集比 |
| `identify_by_grade` | Signal | 矿化评价 | 品位筛选 |
| `merge_continuous_intervals` | Transform | 矿化评价 | 夹石合并 |
| `apply_lithology_weight` | Signal | 矿化评价 | 岩性加权 |
| `apply_alteration_weight` | Signal | 矿化评价 | 蚀变加权 |
| `apply_description_weight` | Signal | 矿化评价 | 描述加权 |
| `calc_grade_thickness` | Math | 矿化评价 | 品位厚度 |
| `classify_interval_type` | Signal | 矿化评价 | 类型判定 |
| `linear_weighted_sum` | Math | 矿化评价 | 加权评分 |
| `deduct_score_by_penalty` | Math | 矿化评价 | 质控扣分 |
| `build_score_explanation` | Text | 矿化评价 | 评分解释 |
| `group_by_dimension` | Transform | 统计图表 | 分组 |
| `execute_groupby_aggregation` | Math | 统计图表 | 聚合 |
| `build_thickness_bins` | Transform | 统计图表 | 厚度分箱 |
| `build_depth_lithology_matrix` | Transform | 统计图表 | 频数矩阵 |
| `build_echarts_waterfall_option` | Plot | 统计图表 | ECharts bar3D |
| `build_echarts_html` | Plot | 统计图表 | HTML 渲染 |
| `calculate_count` | Math | 统计图表 | 行数 |
| `calculate_total_thickness` | Math | 统计图表 | 累计厚度 |
| `calculate_average_thickness` | Math | 统计图表 | 平均厚度 |
| `calculate_average_grade` | Math | 统计图表 | 加权品位 |
| `calculate_max_grade` | Math | 统计图表 | 最高品位 |

---

## 附录：重构变更摘要

### 质量检查与修复

| 旧工具 | 新工具 |
|---|---|
| 11 个独立 `check_*` | **`run_quality_check`** + **`run_single_quality_check`** |
| 6 个修复工具 | **`run_quality_repair`** |
| 旧版重叠/间隙检测 | 统一 delta 版 |
| `detect_angle_out_of_range` | → `detect_survey_angle_ranges` |

### 特征提取

| 旧工具 | 新工具 |
|---|---|
| 5 个独立评分 | **`run_feature_scoring`** |
| 3 个词典工具 | **`run_lexicon_management`** |

### 新增 Operator

| Operator | 用途 |
|---|---|
| **`summarize_qc_results`** | QC 结果分级统计 |
| **`split_dataframe`** | 数据隔离拆分 |

---

*文件结束*