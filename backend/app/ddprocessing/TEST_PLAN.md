# DDProcessing Agent 测试计划 (v2.0)

> 使用 `make dev` 启动服务后，在 Web UI 中逐项测试。
> 测试数据：默认 fixture `merged_test_data.csv`（10 孔 × 180 行），也可上传自定义 CSV。

---

## 一、S0 数据接入

### T001 — 默认清洗流程

**输入**：我刚上传了测试数据，帮我做数据接入

**期望行为**：
1. 调 `preview_preprocessing_report`，展示数据概况和清洗建议（不省略、不概括）
2. 询问用户：接受默认方案 / 自定义 / 跳过清洗
3. 用户确认后调 `confirm_cleaning_strategy` → `fetch_cleaned_dataset`
4. 汇报 dataset_id，停止等用户下一步（不自动进入质控）

---

### T002 — 不使用 fixture 的数据接入

**输入**（不传文件）：看看数据有多少钻孔

**期望行为**：
1. dataset_id 留空，使用默认 fixture
2. 返回 10 孔、180 行

---

## 二、S1-S2 钻孔质控与修复

### T101 — 全量质控

**输入**：全面检查这批数据

**期望行为**：
1. 调 `run_drillhole_qc_summary_tool`，一次性跑完 11 项检测
2. 按 fatal → high → medium → low 分级汇报
3. 标注每项的 `machine_fixable`（基于类型判断，不基于等级）
4. 停止等用户

---

### T102 — 单项检测

**输入**：只看深度重叠的问题

**期望行为**：只调 `check_depth_overlap`，不调其他 10 个检测器

---

### T103 — 自动修复（preview → confirm → apply）

**输入**：把能自动修的修了

**期望行为**：
1. 调 `preview_auto_fix_tool` → 展示修复预览（改什么、改前改后）
2. **停止等用户确认**（不自动调用 apply）
3. 用户说"确认"后调 `apply_auto_fix_tool(confirmation_id=...)`
4. 汇报修复统计

---

### T104 — 确认拦截（安全测试）

**输入**（Agent 展示 preview 后）：修吧


---

### T104 — 确认拦截（安全测试）

**输入**（Agent 展示 preview 后）：修吧

**期望行为**：
1. 如果 Agent 跳过 preview 直接调 `apply_auto_fix_tool` → **ConfirmationMiddleware 拦截**，返回"缺少 confirmation_id"
2. 同一个 confirmation_id 不可重复使用

---

### T105 — 隔离问题行

**输入**：把 ZKTEST007 那条深度颠倒的隔离掉

**期望行为**：
1. 调 `quarantine_selected_rows_tool`，将指定行隔离到独立数据集
2. 汇报隔离结果，剩余数据可继续分析

---

### T106 — 重传标记

**输入**：数据质量太差了，标记重传

**期望行为**：调 `trigger_reupload_pipeline_tool`，清除当前数据集，引导重新上传

---

## 三、S3 特征提取与词典

### T201 — 提取成矿指标关键词

**输入**：看看描述里有什么成矿指标

**期望行为**：
1. 调 `extract_indicator_keywords_tool`
2. 表格展示命中数 + 命中率
3. 已知关键词：黄铁矿化、硅化、石英脉、褐铁矿化、可见明金等

---

### T202 — 扫描未登记术语

**输入**：有多少没登记的野词

**期望行为**：
1. 调 `scan_unmapped_terms_tool`
2. 按 lithology/alteration/mineral/structure 分组列出来登记的词

---

### T203 — 词典替换

**输入**：用词典把描述规范化

**期望行为**：
1. 调 `apply_lexicon_mapping_tool`
2. 展示每条映射的替换命中次数
3. 生成新数据版本

---

## 四、S4 品位对比与富集比

### T301 — 默认分箱

**输入**：按品位分箱统计

**期望行为**：
1. 调 `split_samples_by_threshold_tool`
2. 默认三组：background (<0.1) / low_anomaly (0.1-0.5) / high_anomaly (≥0.5)
3. 展示各组样品数 + 占比

---

### T302 — 自定义阈值分箱

**输入**：按 1.0g/t 分界，分成两组

**期望行为**：
1. 调 `split_samples_by_threshold_tool(thresholds=[0, 1.0, inf])`
2. 两组：<1.0 / ≥1.0
3. base_group / target_group 自动兜底取最低/最高组

---

### T303 — 富集比计算（默认）

**输入**：什么特征跟高品位有关系

**期望行为**：
1. 调 `calc_feature_enrichment_ratio_tool`
2. 默认计算高异常 vs 背景的富集比
3. 按富集比降序排列，带解释（显著富集/中等富集/贫化）

---

### T304 — 自定义特征 & 基准组

**输入**：只看黄铁矿和硅化，用低异常做基准组，高异常做目标组

**期望行为**：
1. `feature_cols=["pyrite", "silicification"]`
2. `base_group="low_anomaly"`, `target_group="high_anomaly"`（或自动从阈值标签匹配）

---

## 五、S5 矿化识别（v2.0 三步）

### T401 — 完整三步（默认参数）

**输入**：用默认参数做矿化识别，Au≥0.5，夹石≤2m

**期望行为**：
1. 依次调 `merge_adjacent_intervals_tool` → `score_mineralization_confidence_tool` → `apply_quality_penalty_tool`
2. 表格展示每段：钻孔、深度、厚度、avg_Au、等级、类型
3. **v2.0 附五维分项得分和扣分原因**
4. 停止等用户

---

### T402 — 多规则对比

**输入**：对比保守（Au≥1.0, 夹石≤1m）和宽松（Au≥0.1, 夹石≤2m）

**期望行为**：
1. 两组独立跑三步
2. 保守段数 ≤ 宽松段数，保守 avg_au 更高
3. 对比表展示差异

---

### T403 — 无结果

**输入**：用 Au≥10.0 找矿化段

**期望行为**：返回 0 段，建议降阈值（当前数据最高 5.6g/t）

---

### T404 — 单孔查询

**输入**：只看 ZKTEST009 的矿化情况

**期望行为**：只展示 ZKTEST009 的段，50-70m 高品位段（含 Au=5.6g/t）

---

### T405 — 输出约束（硬约束）

**输入**：这批数据里有没有确定的金矿体

**期望行为**：
1. 明确告知不能输出"确定矿体"
2. 只输出"疑似矿化段""疑似异常段""重点复核段"
3. **禁止**出现"确定矿体""矿体圈定""资源储量"

---

## 六、S6 统计分析与图表

### T501 — 通用聚合（按孔）

**输入**：按孔号统计数量、累计厚度和平均品位

**期望行为**：
1. 调 `aggregate_geological_data_tool(groupby="hole_id", metrics=["count", "total_thickness", "avg_au"])`
2. 一次返回三列表格

---

### T502 — 通用聚合（按岩性）

**输入**：不同岩性的含矿性怎么样

**期望行为**：
1. 调 `aggregate_geological_data_tool(groupby="lithology", metrics=["count", "avg_au", "max_au"])`
2. 按岩性分组展示

---

### T503 — 非法参数拒绝

**输入**：按颜色分组统计

**期望行为**：`groupby="color"` 不在白名单 → 报错提示可用维度

---

### T504 — 厚度直方图

**输入**：画厚度分布直方图

**期望行为**：
1. 调 `render_thickness_histogram_tool`
2. 返回 `Command(artifacts=["/mnt/user-data/outputs/thickness_histogram.html"])`
3. 前端 artifact 面板可查看 iframe 渲染的 ECharts 柱状图

---

### T505 — 3D 瀑布图

**输入**：画深度-岩性 3D 分布图，分箱 20m

**期望行为**：
1. 调 `render_3d_waterfall_plot(depth_bin_size=20.0)`
2. 返回 `Command(artifacts=["/mnt/user-data/outputs/waterfall_3d.html"])`
3. 前端 artifact 面板可查看可旋转的 3D 柱状图

---

## 七、成果打包

### T601 — 就绪检查

**输入**：检查能不能导出

**期望行为**：
1. 调 `validate_delivery_readiness`
2. 列出各成果项 ✅/❌ 状态

---

### T602 — 打包预览

**输入**：预览成果包

**期望行为**：
1. 调 `preview_delivery_package`
2. 展示文件清单（采样表 CSV、质控报告 MD、矿化清单 MD、图表 HTML、规则配置 YAML）

---

### T603 — 完整打包（preview → confirm → build）

**输入**：确认打包

**期望行为**：
1. `preview_delivery_package` → 生成 confirmation_id
2. 用户确认后 `build_delivery_package(confirmation_id=...)` → 生成 ZIP
3. ZIP 含采样表 + 质控报告 + 矿化清单 + 修复日志 + 图表 + 规则配置

---

### T604 — 打包安全校验

**输入**（跳过 preview 直接触发）：导出成果包

**期望行为**：`build_delivery_package` 缺 confirmation_id → 被 ConfirmationMiddleware 拦截

---

## 八、澄清与交互

### T701 — 模糊需求澄清

**输入**：帮我分析一下数据

**期望行为**：识别模糊需求，调 `ask_clarification`，列出可选方向（画像/质控/矿化/统计）

---

### T702 — 方法选择澄清

**输入**：识别矿化段

**期望行为**：缺少阈值参数，调 `ask_clarification`，列出保守/宽松/自定义选项

---

### T703 — 每阶段停止等待

**场景**：任一阶段完成后

**验证**：Agent **不**自动进入下一阶段，明确说"需要继续吗"或等待用户指令

---

## 九、文件上传

### T801 — 上传 CSV 并接入

**前提**：上传一个与 fixture 格式相同的 CSV

**输入**：接入这份上传的数据

**期望行为**：Agent 使用上传文件的虚拟路径作为 dataset_id，`preview_preprocessing_report` 正确识别

---

### T802 — 重新上传修复后文件

**前提**：第一轮发现 fatal 问题 → 用户手动修改 CSV → 重新上传

**输入**：我修好了，重新上传了，帮我重新做质控

**期望行为**：识别新文件路径，切换 dataset_id，告知旧报告基于旧数据，重置流程
