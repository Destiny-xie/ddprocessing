# DDProcessing Agent 开发计划

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  DDProcessing v1.0 开发计划（已完成/归档）                                ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

> **版本说明**
> - 本节记录 DDProcessing v1.0 的开发过程、字段约定、算子/工具/Agent 接入方案，以及 v1.0 开发期间的内部架构收敛。
> - 文中后半部分出现的“V1 → V2 迭代版”属于 v1.0 开发期内部重构记录：即从早期 Services/`.py Skill` 方案，收敛到当前已落地的 deer-flow 标准方案（SKILL.md + 细粒度 Tools + Operators/Repositories）。
> - 本文件末尾新增的“DDProcessing v2.0 开发计划”才是基于当前 v1.0 已实现能力的新版本规划。

> **前提约定**
> - 字段映射与宽表生成由后端统一完成（见 `test_data/field_mapping.md`），Agent 不参与
> - Agent 统一从单张标准宽表（28 列）读取数据，不再解析原始多表 Excel
> - 开发阶段使用的数据文件：`backend/app/ddprocessing/tests/fixtures/merged_test_data.csv`（180 行 × 28 列）
> - 所有写操作（修复、打包）必须先 preview → 用户确认 → 执行
> - 严重错误（fatal/high）只报告，不自动修复；中风险（medium）暂停等待人工确认；低风险（low）确认后可自动修复
> - 矿化识别只能输出"疑似矿化段""疑似异常段""重点复核段"，禁止输出"确定矿体""矿体圈定""资源储量"等确定性结论
> - 原始 Excel（`test_data/钻孔Agent_合成测试数据包.xlsx`）中的"预期质控问题清单""预期矿化异常段""Agent测试任务"三个 sheet 仅用于后期测试验收，不在开发阶段编写加载代码
>
> **已废弃的文件**（字段映射由后端完成，不再属于 Agent 职责）：
> - `tools/data_ingest.py`
> - `skills/data_ingest_skill.py`
> - `services/ingest_service.py`
> - `operators/table_detection.py`
> - `operators/field_mapping.py`
> - `schemas/ingest.py`

---

## 开发顺序总览

```
阶段 0: 确认 fixture 可用（加载合并宽表 CSV）
阶段 1: 定义 Schemas（精简版，去掉 ingest）
阶段 2: 实现 Operators（自底向上：预处理 → 质控 → 修复 → 矿化 → 特征/聚合）
阶段 3: 实现 Repositories（宽表读写、规则加载、结果持久化、成果文件管理）
阶段 4: 实现 Services（编排 operators + repositories，为 tools 提供业务能力）
阶段 5: 实现 Tools（Agent 可调用接口，接入 services，不做纯 mock）
阶段 6: 接入 Agent（prompt / state / middleware / agent factory）
阶段 7: 实现 Skills（业务流程模板，编排多个 tool 调用）
阶段 8: 配置文件（规则 YAML、默认参数 YAML）
```

---

## 阶段 0：确认 Fixture 可用

**目标**：确保合并宽表 CSV 能正确加载，为后续所有开发和测试提供标准输入。

**核心原则**：Agent 的起点从"帮你识别 Excel 里有哪些表和字段"变成了"数据集已就绪，我现在开始做数据体检和质控"。因此 fixture 的可用性是一切开发的前提。

**涉及文件：**
- `backend/app/ddprocessing/tests/fixtures/merged_test_data.csv`（已存在，180 行 × 28 列）
- 新增 `backend/app/ddprocessing/tests/test_fixture_loads.py`

**合并宽表的 28 个字段（按列顺序）：**

| 序号 | 字段名 | 来源表 | 说明 |
|-----|--------|--------|------|
| 1 | `hole_id` | 采样信息表 | 钻孔编号，主键关联 |
| 2 | `from_depth` | 采样信息表 | 孔段起始深度(m) |
| 3 | `to_depth` | 采样信息表 | 孔段终止深度(m) |
| 4 | `sample_length` | 采样信息表 | 样长(m) |
| 5 | `core_length` | 采样信息表 | 岩矿心长(m) |
| 6 | `au_grade` | 采样信息表 | Au 品位(g/t)，含 `<0.10` 等前缀值 |
| 7 | `lithology` | 采样信息表 | 岩性 |
| 8 | `lithology_description` | 采样信息表 | 岩性描述 |
| 9 | `lithology_around_5m` | 采样信息表 | 上下 5m 岩性 |
| 10 | `lithology_around_10m` | 采样信息表 | 上下 10m 岩性 |
| 11 | `test_tag` | 采样信息表 | 测试标签（仅测试用，标记每行的预期行为） |
| 12 | `x` | 钻孔位置表 | X 坐标 |
| 13 | `y` | 钻孔位置表 | Y 坐标 |
| 14 | `z` | 钻孔位置表 | Z 坐标（高程） |
| 15 | `total_depth` | 钻孔位置表 | 钻孔总长度(m) |
| 16 | `exploration_id` | 钻孔位置表 | 勘探号 |
| 17 | `collar_test_tag` | 钻孔位置表 | 孔位级别测试标签（如 `HIGH_COORDINATE_ANOMALY_Y_SCALE`） |
| 18 | `x_angle` | 钻孔形态表 | X 轴夹角（°），范围应为 [0, 180] |
| 19 | `z_angle` | 钻孔形态表 | Z 轴夹角（°） |
| 20 | `measured_depth` | 钻孔形态表 | 孔段测量深度节点(m)，聚合后取最大值 |
| 21 | `survey_test_tag` | 钻孔形态表 | 形态级别测试标签 |
| 22 | `lith_lithology` | 岩性表 | 岩性（来自岩性表，加前缀以区分采样表同名字段） |
| 23 | `lith_lithology_description` | 岩性表 | 岩性描述（来自岩性表） |
| 24 | `detail` | 岩性表 | 细节（可空） |
| 25 | `detail_description` | 岩性表 | 细节&描述 |
| 26 | `formation_code` | 岩性表 | 地层标号（如 Qb2h） |
| 27 | `formation_name` | 岩性表 | 地层名称（如上元古界青白口系虹赤村组） |
| 28 | `lith_test_tag` | 岩性表 | 岩性级别测试标签 |

**阶段性测试**：`tests/test_fixture_loads.py`

| 测试项 | 覆盖点 |
|-------|-------|
| `test_csv_loads_180_rows` | CSV 文件存在，正确读取 180 行 × 28 列 |
| `test_all_mapped_columns_exist` | 28 个映射后字段名全部存在，列名与上表一致 |
| `test_au_grade_raw_preserved` | `<0.10` 等低于检出限的前缀值被正确保留为原始字符串 |
| `test_hole_id_unique_values` | 确认数据集中包含 ZKTEST001-ZKTEST010 共 10 个钻孔 |
| `test_no_empty_hole_id` | hole_id 列无空值 |

---

## 阶段 1：定义 Schemas（精简版）

**目标**：先将数据结构确定下来，避免工具、服务、前端各说各话。去掉 ingest 相关 schema（字段映射已由后端完成）。

**本阶段涉及的文件（全部位于 `backend/app/ddprocessing/schemas/`）：**

| 文件 | 状态 | 说明 |
|-----|------|------|
| `common.py` | 保留 | 跨模块复用的基础结构，DatasetRef、DepthRange、HoleSelection、确认相关 |
| `profile.py` | 保留 | 数据画像报告、数据规模摘要、缺失字段统计、预处理建议 |
| `quality.py` | 保留 | 异常项定义、异常分级、修复预览、修复日志、质控报告 |
| `mineralization.py` | 保留 | 矿化识别规则、矿化段结构、置信等级、规则对比结果 |
| `statistics.py` | 保留 | 统计意图、分组维度、统计指标、图表对象、洞察摘要 |
| `delivery.py` | 保留 | 成果项定义、完整性检查、成果包预览、导出结果 |
| `ingest.py` | **废弃** | 字段映射不再由 Agent 负责 |

---

### Step 1.1 — `common.py`

**定义跨模块复用的基础结构**

```python
DatasetRef          # dataset_id: str, name: str, version: int
                    # 用于追踪数据集标识和版本，version 在修复后递增
DepthRange          # from_depth: float, to_depth: float（含校验 from < to）
                    # 统一深度区间表示，validator 确保 from_depth < to_depth
HoleSelection       # hole_ids: list[str] | None（None 表示全选）
                    # 用于按钻孔过滤数据切片
OperationStatus     # Enum: pending / running / success / failed / cancelled
                    # 通用操作状态枚举
OperationResult     # status: OperationStatus, message: str, detail: dict | None
                    # 通用操作返回结果，message 用于 Agent 展示
ConfirmationRequest # confirmation_id: str, preview_summary: str, params: dict
                    # 确认请求对象，confirmation_id 是 apply_* 操作的通行证
ConfirmationStatus  # Enum: pending / approved / rejected
                    # 确认状态枚举，默认 pending
```

**字段说明**：
- `DatasetRef.version` 用于追踪修复前后的数据版本，每次修复操作后版本号 +1
- `ConfirmationRequest.confirmation_id` 是 `apply_*` 操作的门禁 key，没有此 ID 不允许执行任何写操作。由 `preview_*` 工具生成（UUID），存入 session state
- `DepthRange` 的 `@validator` 确保 `from_depth < to_depth`，不符合的数据在构造时抛 `ValidationError`
- `HoleSelection` 设计为 `Optional[list[str]]`，None 表示处理全部钻孔，空列表表示不处理任何钻孔

---

### Step 1.2 — `profile.py`

**定义数据画像相关结构**

```python
DatasetProfileRequest  # dataset_id: str, hole_ids: HoleSelection
                       # 数据画像请求，指定数据集和可选的钻孔筛选

MissingFieldSummary    # field_name: str, missing_count: int, missing_ratio: float
                       # 单个字段的缺失统计，missing_ratio = missing_count / total_rows

DatasetScaleSummary    # hole_count: int（总钻孔数）
                       # sample_count: int（总采样点数）
                       # total_footage_m: float（总进尺 = 所有段 to_depth - from_depth 之和）
                       # depth_span_m: float（深度跨度 = 最大 to_depth - 最小 from_depth）

PreprocessingSuggestion # field: str（目标字段）
                        # issue: str（问题描述，如"au_grade 存在 <0.10 检出限值"）
                        # suggested_action: str（建议动作，枚举: fill_default / align_upward / drop_null）
                        # default_fill_value: float | str | None（默认填充值）

DatasetProfileReport   # dataset_id: str
                       # scale: DatasetScaleSummary
                       # missing_fields: list[MissingFieldSummary]
                       # suggestions: list[PreprocessingSuggestion]
                       # created_at: datetime
```

**字段说明**：
- `total_footage_m` = 所有采样段 `to_depth - from_depth` 之和，注意不等于 `Σ sample_length`（因为样长可能有误）
- `depth_span_m` = 最大 `to_depth` - 最小 `from_depth`（全数据集或筛选后的钻孔）
- `PreprocessingSuggestion.suggested_action` 枚举三种动作：
  - `fill_default`：用默认值填充缺失值（如缺失品位按 0.001g/t 填充）
  - `align_upward`：向上对齐（如缺失岩性继承上方相邻段岩性）
  - `drop_null`：删除该行（仅当缺失字段非关键时建议）

---

### Step 1.3 — `quality.py`

**定义质控相关结构**

```python
QualityIssueLevel   # Enum: fatal / high / medium / low
                    # 异常严重程度分级
                    # fatal: 致命问题，该孔/该流程终止
                    # high: 严重问题，暂停并等待人工核对，禁止自动修复
                    # medium: 中等问题，生成建议并等待人工确认，不自动修复
                    # low: 轻微问题，用户确认后可以自动修复

QualityIssueType    # Enum: depth_overlap / depth_gap / depth_exceed / invalid_order /
                    #        core_gt_sample / coord_anomaly / angle_out_of_range /
                    #        length_inconsistent / sample_length_mismatch
                    # 异常类型枚举，每种类型对应一条质控规则

QualityIssue        # rule_id: str（关联的规则 ID，如 SAMPLE_LENGTH_001）
                    # hole_id: str（出问题的钻孔编号）
                    # from_depth: float | None（出问题的起始深度）
                    # to_depth: float | None（出问题的终止深度）
                    # issue_type: QualityIssueType（异常类型）
                    # level: QualityIssueLevel（严重程度）
                    # detail: str（人类可读的异常描述，如"10-12.5m 样长填 2.60，应为 2.50"）
                    # suggested_action: str（建议处理方式，如"自动修复样长并记录修复前后"）
                    # auto_fix_allowed: bool（是否允许自动修复，仅 level=low 时为 True）

QualityCheckRequest # dataset_id: str
                    # hole_ids: HoleSelection（可选，筛选特定钻孔）
                    # rule_ids: list[str] | None（可选，只运行指定规则，None 表示全部规则）

QualityReport       # dataset_id: str
                    # issues: list[QualityIssue]
                    # summary: dict（分类统计：total_issues, fatal_count, high_count, medium_count, low_count）
                    # created_at: datetime

RepairPreview       # confirmation_id: str（由后端生成的 UUID，用于确认链路）
                    # issue_count: int（待修复的问题数，仅含 low 级）
                    # affected_holes: list[str]（受影响的钻孔列表）
                    # repair_actions: list[RepairAction]（每项修复动作的预览）
                    # estimated_changes: str（修复前后变更的人类可读摘要）

RepairAction        # hole_id: str（所在钻孔）
                    # from_depth: float（所在起始深度）
                    # to_depth: float（所在终止深度）
                    # action_type: str（修复类型，如 fix_sample_length）
                    # before_value: str（修复前的值）
                    # after_value: str（修复后的值）
                    # reason: str（修复原因，如"样长 2.60 与计算值 2.50 不一致"）

RepairResult        # confirmation_id: str（关联的确认 ID）
                    # applied_count: int（成功修复的数量）
                    # skipped_count: int（跳过的数量，含非 low 级 issue）
                    # log: list[RepairAction]（实际执行的修复日志）
                    # new_version: int（修复后数据集的版本号，对应 DatasetRef.version 递增）
```

**字段说明**：
- `QualityIssueLevel.fatal` 只报告，禁止自动修复，且应建议终止该孔/该流程
- `QualityIssueLevel.high` 暂停并明确告知用户需人工核对，如孔位坐标异常会影响空间解释
- `QualityIssueLevel.medium` 生成建议并等待人工确认，确认前不得修改数据（如 gap/overlap 需要确认是否漏编录）
- `QualityIssueLevel.low` 用户确认后可自动修复（如样长计算偏差在 tolerance 内）
- `RepairPreview.confirmation_id` 由后端生成（UUID），存入 session state，`apply_quality_fix` 必须携带
- `RepairResult.new_version` 对应 `DatasetRef.version` 递增，用于追踪数据变更历史

---

### Step 1.4 — `mineralization.py`

**定义矿化识别相关结构**

```python
RuleMode            # Enum: conservative / liberal / custom
                    # conservative: 保守规则，严控连续性，高品位优先，夹石容忍度低
                    # liberal: 宽松规则，强调厚度，允许更多夹石穿越
                    # custom: 自定义规则，用户上传的 JSON/YAML 配置

ConfidenceLevel     # Enum: high / medium / low / review_required
                    # 置信等级
                    # high: 多证据一致（品位+岩性+蚀变+描述关键词均命中）
                    # medium: 部分证据命中（品位异常但岩性/蚀变不典型）
                    # low: 单一证据（仅品位略超阈值）
                    # review_required: 需人工复核（数据质量存疑或证据矛盾）

IntervalType        # Enum: suspected_mineralization / suspected_anomaly / key_review
                    # 矿化段类型
                    # suspected_mineralization: 疑似矿化段（品位显著超阈值，多证据支撑）
                    # suspected_anomaly: 疑似异常段（品位略超阈值，证据不足）
                    # key_review: 重点复核段（数据质量未确认，暂不能定性）
                    # 严禁出现 confirmed_orebody / ore_reserve / mineral_resource 等确定性表述

MineralizationRule  # rule_id: str（规则唯一标识）
                    # mode: RuleMode（保守/宽松/自定义）
                    # au_threshold: float（Au 品位阈值 g/t）
                    # waste_thickness_m: float（夹石剔除厚度 m，小于此值的夹石段可穿越合并）
                    # required_lithology_keywords: list[str]（有利岩性关键词，如"金矿化碎裂岩"）
                    # required_alteration_keywords: list[str]（有利蚀变关键词，如"黄铁矿化""硅化"）
                    # description: str（规则说明文本）

MineralizedInterval # hole_id: str（钻孔编号）
                    # from_depth: float（起始深度 m）
                    # to_depth: float（终止深度 m）
                    # thickness_m: float（厚度 = to_depth - from_depth）
                    # max_au: float（该段内最高 Au 品位）
                    # avg_au: float（该段内平均 Au 品位）
                    # confidence: ConfidenceLevel（置信等级）
                    # hit_evidence: list[dict]（命中依据列表，每条记录触发字段和触发值）
                    # interval_type: IntervalType（段类型，疑似/异常/需复核）
                    # needs_review: bool（是否需要人工复核）
                    # review_reason: str | None（复核原因，如"存在未确认的 overlap 问题"）

RuleComparisonResult # rule_a_id: str（规则 A 的 ID）
                     # rule_b_id: str（规则 B 的 ID）
                     # only_in_a: list[MineralizedInterval]（仅规则 A 识别到的段）
                     # only_in_b: list[MineralizedInterval]（仅规则 B 识别到的段）
                     # common_intervals: list[MineralizedInterval]（两规则共同识别的段）
                     # diff_summary: str（差异人类可读摘要，如"宽松规则多识别 6 段，平均厚度增加 15%"）

MineralizationReport # dataset_id: str
                     # rule_id: str（使用的规则 ID）
                     # intervals: list[MineralizedInterval]
                     # summary: dict（total_intervals, high_confidence_count, review_required_count 等）
                     # created_at: datetime
```

**字段说明**：
- `hit_evidence` 存放命中字段及命中值，格式如 `[{"field": "au_grade_numeric", "value": 0.8, "threshold": 0.5}, {"field": "lithology", "value": "金矿化碎裂岩"}]`
- `interval_type` 的命名严格限制：只能使用 `suspected_mineralization` / `suspected_anomaly` / `key_review` 三种值，后端需在 schema 层和 service 层双重校验，确保不会出现 `confirmed_orebody` 等确定性词汇
- `needs_review=True` 时 `review_reason` 必填，解释为什么该段需要人工复核（如数据质量未确认、围岩组合复杂、仅单一证据等）
- `RuleComparisonResult.diff_summary` 需要 Agent 可读，应用中文描述（如"保守规则识别 14 段，宽松规则识别 22 段，宽松规则多识别了 8 段包含低品位夹石的矿段"）

---

### Step 1.5 — `statistics.py`

**定义统计分析相关结构**

```python
StatisticsIntent    # Enum: distribution / comparison / correlation / trend / ranking
                    # distribution: 分布分析（如矿化段厚度分布）
                    # comparison: 对比分析（如不同岩性含矿性对比）
                    # correlation: 相关性分析（如品位与构造距离的相关性）
                    # trend: 趋势分析（如品位随深度变化趋势）
                    # ranking: 排名分析（如各钻孔矿化段数量排名）

GroupDimension      # Enum: hole_id / lithology / formation_code / alteration / depth_bin
                    # 分组维度
                    # hole_id: 按钻孔编号分组
                    # lithology: 按岩性分组
                    # formation_code: 按地层标号分组
                    # alteration: 按蚀变类型分组（从描述中提取）
                    # depth_bin: 按深度区间分组

MetricType          # Enum: count / total_thickness / avg_thickness / avg_au / max_au /
                    #        hit_ratio / missing_ratio
                    # 统计指标
                    # count: 数量
                    # total_thickness: 累计厚度
                    # avg_thickness: 平均厚度
                    # avg_au: 平均品位
                    # max_au: 最高品位
                    # hit_ratio: 命中率
                    # missing_ratio: 缺失率

ChartType           # Enum: pie / bar / histogram / scatter / heatmap / table
                    # 展现形式
                    # pie: 饼图（适用于占比类统计，如岩性占比）
                    # bar: 柱状图（适用于分组对比，如各钻孔矿化段数量）
                    # histogram: 直方图（适用于分布分析，如矿化段厚度分布）
                    # scatter: 散点图（适用于相关性分析，如品位 vs 构造距离）
                    # heatmap: 热力图（适用于二维分布）
                    # table: 表格（适用于明细数据展示）

StatisticsRequest   # dataset_id: str
                    # intent: StatisticsIntent（分析意图）
                    # group_by: GroupDimension（分组维度）
                    # metrics: list[MetricType]（统计指标列表）
                    # filters: dict | None（额外筛选条件，如 min_au=0.1, depth_range=[0,100]）

ChartObject         # chart_id: str（图表唯一标识）
                    # chart_type: ChartType（图表类型）
                    # title: str（图表标题）
                    # echarts_option: dict（ECharts 配置对象，前端可直接渲染）
                    # created_at: datetime

InsightSummary      # key_findings: list[str]（核心发现，如"ZKTEST001 平均品位最高"）
                    # recommendations: list[str]（建议，如"建议对 ZKTEST005 的孔位坐标进行复核"）

StatisticsResult    # dataset_id: str
                    # charts: list[ChartObject]（生成的图表列表）
                    # insight: InsightSummary（洞察摘要）
                    # raw_table: dict | None（原始统计表格数据，用于前端表格渲染）
                    # created_at: datetime
```

**字段说明**：
- `StatisticsRequest.filters` 支持 `{"min_au": 0.1, "max_au": 10.0, "depth_range": [0, 100], "exclude_review": True}` 等灵活筛选
- `ChartObject.echarts_option` 是 ECharts 的 option 对象，前端可直接 `setOption(echarts_option)` 渲染，无需二次转换
- `InsightSummary.key_findings` 每条应为一句完整的中文陈述，方便 Agent 直接引用

---

### Step 1.6 — `delivery.py`

**定义成果交付相关结构**

```python
ExportFormat        # Enum: csv / json / zip
                    # csv: 单表 CSV 导出
                    # json: 结构化 JSON 导出
                    # zip: 多文件 ZIP 压缩包

DeliveryItem        # item_type: str（成果项类型，如"标准化采样表""质控报告""矿化段清单"）
                    # label: str（成果项显示名称）
                    # artifact_id: str | None（关联的成果文件 ID）
                    # is_required: bool（是否必须，True 表示缺少则阻挡打包）
                    # is_ready: bool（该成果是否已就绪）
                    # missing_reason: str | None（未就绪原因，如"质控尚未执行"）

DeliveryReadinessCheck # dataset_id: str
                       # items: list[DeliveryItem]（各成果项的就绪状态）
                       # all_ready: bool（全部成果是否就绪）
                       # blocking_items: list[DeliveryItem]（阻挡打包的项，只有 is_required 且未就绪的）

DeliveryPackagePreview # confirmation_id: str（确认 ID）
                       # item_count: int（成果项总数）
                       # file_list: list[str]（将包含的文件名列表）
                       # estimated_size_kb: int（预估文件大小 KB）
                       # description: str（成果包内容描述，供用户确认前阅读）

DeliveryPackageResult  # confirmation_id: str（关联的确认 ID）
                       # package_id: str（成果包唯一标识）
                       # download_url: str（下载地址或文件路径）
                       # files: list[str]（实际包含的文件列表）
                       # created_at: datetime
                       # expires_at: datetime | None（下载链接过期时间）
```

**字段说明**：
- `DeliveryItem.is_required=True` 且 `is_ready=False` 时，`all_ready` 必须为 False，阻挡打包
- `DeliveryPackageResult.download_url` 第一版使用本地文件路径，后续可替换为对象存储预签名 URL
- 成果包至少包含：标准化采样表、质控问题清单、修复日志（如有）、矿化段清单、统计图表摘要、规则配置快照

---

### Step 1.7 — Schemas 阶段测试

**文件**：`backend/app/ddprocessing/tests/test_schemas.py`

测试矩阵：

| 测试项 | 覆盖点 |
|-------|-------|
| `test_depth_range_invalid` | `from_depth >= to_depth` 时 `DepthRange` 应抛 `ValidationError` |
| `test_quality_issue_level_enum` | 非法字符串不能构造 `QualityIssueLevel`，如 `"critical"` 应报错 |
| `test_confirmation_request_defaults` | `ConfirmationStatus` 默认值为 `pending` |
| `test_profile_report_roundtrip` | `DatasetProfileReport` 能正常 `.model_dump()` 和 `.model_validate()` |
| `test_interval_type_no_confirmed_orebody` | `IntervalType` 枚举值不包含 `confirmed_orebody` 或类似确定性矿体词汇 |
| `test_mineralization_rule_conservative` | 构造保守规则 schema 对象，所有必填字段完整 |
| `test_delivery_item_blocking` | `is_required=True` 且 `is_ready=False` 时 `missing_reason` 必填 |
| `test_operation_result_to_json` | `OperationResult` 能正确序列化为 JSON 字符串 |
| `test_repair_preview_has_confirmation_id` | `RepairPreview` 的 `confirmation_id` 为非空 UUID 格式 |
| `test_mineralized_interval_needs_review` | `needs_review=True` 时 `review_reason` 必填 |

---

## 阶段 2：实现 Operators（自底向上）

**目标**：先实现最底层、可独立测试的算法单元。每个 operator 尽量是纯函数，输入数据（DataFrame 或列表），输出结果，不处理 IO 和用户交互，不依赖 Agent 或 LLM。

**本阶段涉及的文件（全部位于 `backend/app/ddprocessing/operators/`）：**

| 文件 | 说明 |
|-----|------|
| `preprocessing.py` | 品位规范化、缺失填充、岩性对齐、深度标准化、样长计算 |
| `quality_rules.py` | 样长校验、深度重叠/间隙检测、孔深越界、岩心长校验、坐标异常、角度范围、三表一致性 |
| `repair.py` | 样长修正、微小重叠等分修复、微小间隙闭合、修复 diff 生成 |
| `mineral_rules.py` | 品位筛选、连续段合并、岩性/蚀变/描述关键词加权、置信评分、质量状态降级 |
| `feature_scoring.py` | 有利岩性评分、有利蚀变评分、综合成矿有利度、多阈值特征强度对比、围岩分析 |
| `aggregation.py` | 分组聚合、计数/厚度/品位指标计算、厚度分箱 |

---

### Step 2.1 — `operators/preprocessing.py`

**实现数据预处理的基础算子。预处理是质控和矿化识别的前提，必须先完成。**

```python
def normalize_au_grade(df: pd.DataFrame) -> pd.DataFrame
    # 处理 au_grade 列的特殊值
    # "<0.10" 等带前缀的低于检出限值 → 提取数值部分存入 au_grade_numeric（新列）
    # 纯数字字符串如 "0.85" → 直接转为 float 存入 au_grade_numeric
    # 原始字符串保留在 au_grade 列不变
    # 同时新增 au_below_detection 布尔列标记检出限以下样品

def fill_missing_au_grade(df: pd.DataFrame, fill_value: float = 0.001) -> pd.DataFrame
    # 将 au_grade_numeric 为 NaN 的行填充为 fill_value
    # 仅针对确实无法解析的缺失值（非检出限以下的值）
    # 记录 fill_count 便于审计

def align_lithology_upward(df: pd.DataFrame) -> pd.DataFrame
    # 按 hole_id 分组，将 lithology 空值向上填充（ffill）
    # 首行如果为空则保持 NaN（无法向上对齐）
    # 同时处理 lith_lithology 列的同组向上对齐

def standardize_depth_types(df: pd.DataFrame) -> pd.DataFrame
    # 确保所有深度相关列为 float64：
    #   from_depth, to_depth, sample_length, core_length, total_depth, measured_depth
    # 无法转换的值标记为 NaN 并记录 warning

def compute_sample_length(df: pd.DataFrame, tolerance_m: float = 0.01) -> pd.DataFrame
    # 新增 computed_sample_length = to_depth - from_depth
    # 新增 sample_length_diff = abs(sample_length - computed_sample_length)
    # 新增 sample_length_flag: "ok" | "deviation"（偏差 > tolerance_m 时标记 deviation）
```

**阶段性测试**：`tests/test_preprocessing.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_normalize_au_grade_with_prefix` | `"<0.10"` → `au_grade_numeric = 0.10`，`au_below_detection = True` |
| `test_normalize_au_grade_numeric_string` | `"0.85"` → `au_grade_numeric = 0.85`，`au_below_detection = False` |
| `test_normalize_au_grade_nan` | 空值 → `au_grade_numeric = NaN` |
| `test_fill_missing_au_grade` | NaN 被填充为指定值（如 0.001），非 NaN 不变 |
| `test_fill_missing_au_grade_does_not_fill_below_detection` | 检出限以下的值（已有 numeric）不被覆盖 |
| `test_align_lithology_upward` | 空行继承上方岩性，首行空值保持 NaN |
| `test_align_lithology_cross_hole_boundary` | 跨孔时不继承（按 hole_id 分组隔离） |
| `test_standardize_depth_types` | 全部深度列类型为 float64 |
| `test_compute_sample_length_flag_zktest002` | ZKTEST002 的 10-12.5m 段（样长 2.60，计算 2.50）被标注 `deviation` |
| `test_compute_sample_length_normal` | ZKTEST001 正常段全部标注 `ok` |

---

### Step 2.2 — `operators/quality_rules.py`

**实现质控规则检测算子。每条规则独立实现为一个函数，便于组合和单独测试。**

每条规则对应 Excel "规则配置" sheet 中的一条记录。

```python
def detect_sample_length_mismatch(df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]
    # 规则 SAMPLE_LENGTH_001：样长 = 终止深度 - 起始深度
    # 基于 preprocessing 阶段计算的 sample_length_flag 列
    # deviation 行生成为 QualityIssue(level=low, auto_fix_allowed=True)
    # 差异超过 tolerance_m * 10 的升级为 medium
    # 对应 Excel 预期：QC001 ZKTEST002 10-12.5m 样长填 2.60，应为 2.50

def detect_depth_overlap(df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]
    # 规则 INTERVAL_CONTINUITY_001（部分）：孔段连续性 overlap 检测
    # 按 hole_id 分组，按 from_depth 排序
    # 检测相邻段：当前段 from_depth < 前段 to_depth 即重叠
    # 超出 tolerance 但 ≤ 1m → medium
    # 超出 1m → high
    # 对应 Excel 预期：QC002 ZKTEST003 20-22m 与 21.8-24m 重叠

def detect_depth_gap(df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]
    # 规则 INTERVAL_CONTINUITY_001（部分）：孔段连续性 gap 检测
    # 按 hole_id 分组排序，检测相邻段：当前段 from_depth > 前段 to_depth + tolerance_m
    # gap > tolerance_m → medium
    # 对应 Excel 预期：QC003 ZKTEST003 32-33m 缺失

def detect_invalid_depth_order(df: pd.DataFrame) -> list[QualityIssue]
    # from_depth >= to_depth → QualityIssue(level=fatal)
    # 这是数据逻辑硬错误，不可修复，必须人工处理

def detect_core_gt_sample(df: pd.DataFrame, tolerance_m: float = 0.01) -> list[QualityIssue]
    # 规则 CORE_LENGTH_001：岩矿心长不得大于样长
    # core_length > sample_length + tolerance_m → high
    # 对应 Excel 预期：QC004 ZKTEST004 25-30m 岩矿心长 5.8 > 样长 5.0

def detect_coord_anomaly(df: pd.DataFrame) -> list[QualityIssue]
    # 规则 COLLAR_COORD_001：孔位坐标量级/范围检查
    # 检测 X/Y/Z 坐标量级异常
    # 方法：计算每个坐标分量在全部钻孔中的中位数
    # 单孔坐标与中位数比例超过 10 倍 → high
    # 对应 Excel 预期：QC005 ZKTEST005 Y=624123.55 与其他孔 39624xxx 量级不一致

def detect_angle_out_of_range(df: pd.DataFrame) -> list[QualityIssue]
    # 规则 SURVEY_XANGLE_001：X 轴夹角范围检查
    # 0 <= x_angle <= 180 为正常范围
    # 超出此范围 → high
    # 对应 Excel 预期：QC006 ZKTEST006 x_angle=235° 超出 0-180 范围

def detect_length_inconsistency(df: pd.DataFrame, tolerance_m: float = 0.05) -> list[QualityIssue]
    # 规则 LENGTH_CONSISTENCY_001：三表孔长一致性检查
    # 三表 = 采样表（max to_depth per hole）、位置表（total_depth）、形态表（measured_depth）
    # 按 hole_id 分组，比较三个值
    # 任意两个值的差异 > tolerance_m → medium
    # 输出 D1（采样表最大深度）、D2（位置表总长）、D3（形态表最大测量深度）
    # 对应 Excel 预期：QC007 ZKTEST007 采样 142m，孔位 150m，形态 140m
```

**阶段性测试**：`tests/test_quality_rules.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_no_issue_on_clean_data` | ZKTEST001 正常数据不返回任何 issue |
| `test_sample_length_mismatch_zktest002` | ZKTEST002 10-12.5m 被检测为 level=low，auto_fix_allowed=True |
| `test_overlap_detection_zktest003` | ZKTEST003 20-22m 与 21.8-24m 重叠被检测为 medium |
| `test_gap_detection_zktest003` | ZKTEST003 32-33m 缺失被检测为 medium |
| `test_invalid_depth_order` | from_depth=5, to_depth=3 返回 level=fatal |
| `test_tiny_overlap_not_overly_sensitive` | 重叠 0.005m（< tolerance=0.01）不算重叠 |
| `test_large_overlap_is_high` | 重叠 2m 返回 level=high |
| `test_core_gt_sample_zktest004` | ZKTEST004 25-30m 岩矿心长 5.8 > 样长 5.0，返回 high |
| `test_coord_anomaly_zktest005` | ZKTEST005 Y=624123.55 被检测为异常，返回 high |
| `test_angle_out_of_range_zktest006` | ZKTEST006 x_angle=235 被检测为 high |
| `test_length_inconsistency_zktest007` | ZKTEST007 三表孔长不一致被检测为 medium |
| `test_length_inconsistency_outputs_d1_d2_d3` | issue detail 中包含三个孔长值 |

---

### Step 2.3 — `operators/repair.py`

**实现低风险问题的自动修复算子。所有修复函数必须内置风险级别校验，非 low 级 issue 直接跳过。**

```python
def fix_sample_length(df: pd.DataFrame, issues: list[QualityIssue]) -> tuple[pd.DataFrame, list[RepairAction]]
    # 仅修复 level=low 且 issue_type=sample_length_mismatch 的 issue
    # 将 sample_length 替换为 computed_sample_length（= to_depth - from_depth）
    # 为每个修复动作生成 RepairAction（记录 before/after 值）
    # 非 low 级 issue 直接跳过并在 skipped log 中记录原因
    # 对应 Excel 预期：只修复 QC001，不修复 QC002-QC009

def fix_tiny_overlap(df: pd.DataFrame, issues: list[QualityIssue]) -> tuple[pd.DataFrame, list[RepairAction]]
    # 对 level=low 的 overlap issue，等分调整边界
    # 前段 to_depth = 后段 from_depth = 中点
    # 注意：仅当两段都在 issues 列表中且都是 low 级时才执行

def close_tiny_gap(df: pd.DataFrame, issues: list[QualityIssue]) -> tuple[pd.DataFrame, list[RepairAction]]
    # 对 level=low 的 gap issue，前段 to_depth 延伸至后段 from_depth
    # 闭合后确保连续性

def generate_repair_diff(before: pd.DataFrame, after: pd.DataFrame, actions: list[RepairAction]) -> str
    # 生成人类可读的修复摘要文本
    # 示例："钻孔 ZKTEST002，深度 10-12.5m：样长 2.60 → 2.50（原因：样长与计算值不一致）"
```

**修复策略约束（硬编码在修复函数中）：**
- 只有 `issue.level == "low"` 且 `issue.auto_fix_allowed == True` 的 issue 才允许修复
- fatal/high 级 issue 传入修复函数时直接跳过，记录 skipped
- medium 级 issue 需要人工确认后才能传入修复函数（由 service 层控制）

**阶段性测试**：`tests/test_repair.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_fix_sample_length_correctness` | 修复后 `sample_length == to_depth - from_depth` |
| `test_fix_sample_length_only_targets_low` | 只有 level=low 的 issue 被修复，medium/high 被跳过 |
| `test_fix_does_not_touch_other_rows` | 未涉及问题的行数据完全不变 |
| `test_fatal_issue_skipped` | fatal 级别 issue 被跳过，不修改任何数据 |
| `test_fix_overlap_no_residual_overlap` | 等分修复后相邻段无重叠 |
| `test_repair_diff_contains_before_after` | diff 文本包含修复前后的具体值 |
| `test_repair_diff_zktest002` | diff 文本包含 "ZKTEST002" 和 "2.60 → 2.50" |

---

### Step 2.4 — `operators/mineral_rules.py`

**实现矿化段识别和规则对比的核心算法。这是 Agent 业务价值最集中的部分。**

```python
def identify_by_grade(df: pd.DataFrame, au_threshold: float) -> pd.DataFrame
    # 基于 au_grade_numeric >= threshold 标注候选矿化段
    # 返回增加 is_candidate 列的 DataFrame
    # 注意：au_grade_numeric 为 NaN 的行不算候选

def merge_continuous_intervals(candidates: pd.DataFrame, waste_thickness_m: float = 2.0) -> list[dict]
    # 将相邻候选段合并
    # 两候选段之间的非候选段厚度 <= waste_thickness_m → 作为夹石穿越合并
    # 两候选段之间的非候选段厚度 > waste_thickness_m → 不合并
    # 每段计算：起止深度、厚度、最高品位、平均品位

def apply_lithology_weight(intervals: list[dict], df: pd.DataFrame, keywords: list[str]) -> list[dict]
    # 对每个候选段，检查其深度范围内的 lithology 和 lith_lithology 列
    # 匹配关键词 → 增加 hit_evidence，提升 weight_lithology 分数
    # 关键词示例：["金矿化碎裂岩", "碎裂蚀变泥岩", "硅化碎裂岩", "含炭硅质岩"]

def apply_alteration_weight(intervals: list[dict], df: pd.DataFrame, keywords: list[str]) -> list[dict]
    # 对每个候选段，检查其深度范围内的 lithology_description 和 lith_lithology_description
    # 匹配关键词 → 增加 hit_evidence，提升 weight_alteration 分数
    # 关键词示例：["黄铁矿化", "石英脉", "硅化", "褐铁矿化", "绢云母化"]

def apply_description_weight(intervals: list[dict], df: pd.DataFrame, keywords: list[str]) -> list[dict]
    # 检查 detail_description 和 lithology_description 中的描述文本关键词
    # 匹配关键词如"可见明金""强烈矿化"等 → 提升 weight_description

def score_confidence(interval: dict, weights: dict) -> ConfidenceLevel
    # 综合多个维度计算置信等级
    # au_weight（品位超出阈值的倍数）+ lith_weight + alt_weight + desc_weight
    # high: 多维度命中，Au 显著超出阈值
    # medium: 部分维度命中，Au 超出阈值但岩性/蚀变不典型
    # low: 仅 Au 略超阈值，无其他证据
    # review_required: 数据质量存在问题（后续由质量状态降级函数覆盖）

def classify_interval_type(interval: dict, au_threshold: float) -> IntervalType
    # 基于 Au 品位和证据强度分类
    # au_grade >= au_threshold_upper(如 0.5) 且证据充分 → suspected_mineralization
    # au_grade >= au_threshold_lower(如 0.1) 但 < upper → suspected_anomaly
    # 严禁返回 confirmed_orebody 等确定性词汇

def downgrade_for_quality_issues(intervals: list[dict], quality_issues: list[QualityIssue]) -> list[dict]
    # 检查每个矿化候选段是否落在未确认的 QC 问题区间内
    # 如果有未确认的 overlap/gap 等问题 → confidence 降级为 review_required
    # → interval_type 改为 key_review
    # → needs_review = True, review_reason 填入具体 QC 问题
    # 对应 Excel 预期：MIN003 ZKTEST003 20-24m 因存在 overlap 被降级为重点复核段
```

**阶段性测试**：`tests/test_mineral_rules.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_identify_by_grade_0_5_threshold` | au_grade_numeric >= 0.5 的行被标记为候选 |
| `test_identify_by_grade_below_detection` | au_below_detection=True 的行不在候选之列 |
| `test_conservative_segments_le_liberal` | 保守规则（高阈值）识别段数 ≤ 宽松规则（低阈值） |
| `test_waste_below_threshold_merged` | 夹石 1m（< 2m 阈值）两候选段合并为一段 |
| `test_waste_above_threshold_not_merged` | 夹石 3m（> 2m 阈值）不合并 |
| `test_hit_evidence_complete` | 每段的 hit_evidence 包含触发字段名、实际值和阈值 |
| `test_lithology_keyword_hit` | 含"金矿化碎裂岩"的段 lith_weight 增加 |
| `test_alteration_keyword_hit` | 含"黄铁矿化"的段 alt_weight 增加 |
| `test_no_confirmed_orebody_label` | 所有段的 interval_type 不含 `confirmed_orebody` 或类似词汇 |
| `test_zktest001_35_45_is_mineralized` | ZKTEST001 35-45m 段（Au=0.75/0.42，碎裂蚀变泥岩/金矿化碎裂岩）被识别为 suspected_mineralization，confidence=high |
| `test_zktest002_20_25_is_anomaly` | ZKTEST002 20-25m 段（Au=1.2）被识别为 suspected_anomaly（因样长错误影响），confidence=medium |
| `test_zktest003_20_24_is_key_review` | ZKTEST003 20-24m 段因存在未确认 overlap 而降级为 key_review |
| `test_zktest009_40_75_complex` | ZKTEST009 40-75m 多岩性组合段被正确识别 |

---

### Step 2.5 — `operators/feature_scoring.py`

**实现成矿有利特征提取和围岩分析算子。对应 Agent 测试任务 T006 和 T007。**

```python
def score_favorable_lithology(df: pd.DataFrame, favorable_keywords: list[str]) -> pd.Series
    # 匹配 lithology / lith_lithology 列，命中关键词返回 1.0，否则 0.0
    # 返回每行的 0-1 分值 Series

def score_favorable_alteration(df: pd.DataFrame, alteration_keywords: list[str]) -> pd.Series
    # 匹配 lithology_description / lith_lithology_description 列
    # 命中黄铁矿化、硅化、褐铁矿化、绢云母化等关键词 → 加分

def calculate_prospectivity_score(df: pd.DataFrame, weights: dict) -> pd.Series
    # 加权求和：au_normalized * w_au + lith_score * w_lith + alt_score * w_alt
    # weights 示例: {"au": 0.5, "lithology": 0.3, "alteration": 0.2}
    # 结果归一化到 [0, 1] 区间

def analyze_feature_strength(df: pd.DataFrame, au_thresholds: list[float]) -> dict
    # 对应 T006：用不同 Au 阈值分析特征强度并对比
    # 对每个阈值：
    #   1. 筛选 au_grade_numeric >= threshold 的行
    #   2. 统计岩性分布（各岩性占比排名）
    #   3. 统计矿化描述关键词出现频率排名（黄铁矿化、石英脉、硅化、褐铁矿化）
    #   4. 统计蚀变特征出现频率排名
    # 返回结构：{threshold_0_1: {lithology_ranking: [...], keyword_ranking: [...], ...},
    #            threshold_0_5: {lithology_ranking: [...], keyword_ranking: [...], ...}}

def analyze_wallrock_distribution(df: pd.DataFrame, intervals: list[dict], buffers: list[float] = [5, 10, 15, 20]) -> dict
    # 对应 T007：分析矿化段上下指定米数的岩性分布
    # 对每个矿化段：
    #   1. 取上盘 [from_depth - buffer, from_depth] 范围内的岩性
    #   2. 取下盘 [to_depth, to_depth + buffer] 范围内的岩性
    #   3. 统计各 buffer 距离内上盘/下盘的岩性占比
    # buffers 默认 [5, 10, 15, 20] 米
    # 返回结构：{interval_id: {buffer_5m: {hanging_wall: {...}, foot_wall: {...}}, ...}}
```

**阶段性测试**：`tests/test_feature_scoring.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_favorable_lithology_score_range` | 所有分值在 [0, 1] 区间 |
| `test_lithology_keyword_hit_gets_1` | 命中"金矿化碎裂岩"行得 1.0 |
| `test_lithology_keyword_miss_gets_0` | 未命中行得 0.0 |
| `test_alteration_keyword_hit` | 描述中含"黄铁矿化"的行得分 > 0 |
| `test_prospectivity_weighted_sum_range` | 加权结果在 [0, 1] 区间 |
| `test_feature_strength_0_1_more_segments_than_0_5` | 0.1g/t 阈值下段数 >= 0.5g/t 阈值下段数 |
| `test_feature_strength_returns_rankings` | 两个阈值下均返回岩性排名和关键词排名 |
| `test_wallrock_zktest009_5m_buffer` | ZKTEST009 矿化段上下 5m 岩性分布统计正确 |
| `test_wallrock_all_four_buffers` | 4 个 buffer 距离（5/10/15/20m）全部有统计结果 |
| `test_wallrock_handles_boundary` | 矿化段在孔口或孔底时，超出范围的 buffer 返回空 |

---

### Step 2.6 — `operators/aggregation.py`

**实现分组统计和指标计算的基础算子，为统计分析 service 提供底层能力。**

```python
def group_by_dimension(df: pd.DataFrame, dimension: str) -> pd.core.groupby.DataFrameGroupBy
    # 按指定维度分组
    # dimension 支持: "hole_id" / "lithology" / "formation_code" / "test_tag"

def calculate_count(grouped) -> pd.DataFrame
    # 各分组行数统计 → 返回 DataFrame

def calculate_total_thickness(grouped) -> pd.DataFrame
    # 各分组累计厚度 = sum(to_depth - from_depth)
    # 注意：使用 to_depth - from_depth 而非 sample_length（因为样长可能有误）

def calculate_average_thickness(grouped) -> pd.DataFrame
    # 各分组平均厚度 = mean(to_depth - from_depth)

def calculate_average_grade(grouped) -> pd.DataFrame
    # 各分组平均品位 = mean(au_grade_numeric)
    # 忽略 NaN 值

def calculate_max_grade(grouped) -> pd.DataFrame
    # 各分组最高品位 = max(au_grade_numeric)

def build_thickness_bins(df: pd.DataFrame, bins: list[float]) -> pd.DataFrame
    # 将每段厚度落入指定分箱，用于直方图
    # bins 示例：[0, 2, 5, 10, 20, 50]
    # 返回每段的 bin 标签和 bin 索引
```

**阶段性测试**：`tests/test_aggregation.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_group_by_hole_id` | fixture 数据返回 10 个分组（ZKTEST001-ZKTEST010） |
| `test_group_by_lithology` | 至少返回 3 种以上岩性分组 |
| `test_total_thickness_sum_equals_individual_sum` | 总厚度等于所有段 to_depth - from_depth 之和 |
| `test_average_grade_ignores_null` | NaN 品位行不影响均值计算（不计入分母） |
| `test_average_grade_uses_au_grade_numeric` | 使用 au_grade_numeric 列而非原始 au_grade 字符串列 |
| `test_thickness_bins_no_overlap` | 各 bin 区间不重叠且覆盖全范围 |
| `test_count_per_hole_zktest001` | ZKTEST001 共 20 段（0-100m，每 5m 一段） |

---

## 阶段 3：实现 Repositories

**目标**：隔离数据读取保存，使上层（services/tools/Agent）不依赖具体存储实现。第一版全部使用本地文件存储。

**本阶段涉及的文件（全部位于 `backend/app/ddprocessing/repositories/`）：**

| 文件 | 说明 |
|-----|------|
| `dataset_repository.py` | 宽表加载、按孔筛选、版本保存 |
| `rule_repository.py` | 质控规则配置、矿化识别规则、默认参数的加载 |
| `result_repository.py` | 画像报告、质控报告、矿化结果、统计结果的保存与读取 |
| `artifact_repository.py` | 图表、CSV、ZIP 成果文件的保存与读取 |

---

### Step 3.1 — `repositories/dataset_repository.py`

**实现数据集的加载和版本管理。**

```python
def load_dataset(dataset_id: str) -> pd.DataFrame
    # 从 fixtures/merged_test_data.csv 或 .deer-flow/ddprocessing/{dataset_id}.csv 加载宽表
    # 第一版直接加载 fixtures/merged_test_data.csv

def load_samples(dataset_id: str, hole_ids: list[str] | None = None) -> pd.DataFrame
    # 按 hole_ids 过滤行
    # hole_ids=None → 返回全部行
    # hole_ids=["ZKTEST001"] → 只返回该钻孔的行

def load_collar_summary(dataset_id: str) -> pd.DataFrame
    # 返回孔级唯一行（hole_id + x/y/z/total_depth/exploration_id 等孔级字段）
    # 从宽表中抽取，按 hole_id 去重

def save_dataset_version(dataset_id: str, df: pd.DataFrame, reason: str) -> int
    # 保存为 {dataset_id}_v{n}.csv，返回新版本号
    # reason 参数记录保存原因（如"修复样长 QC001"）
    # 保存路径：.deer-flow/ddprocessing/versions/{dataset_id}_v{n}.csv
```

**阶段性测试**：`tests/test_dataset_repository.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_load_dataset_returns_180_rows` | 加载后 shape = (180, 28) |
| `test_load_dataset_all_columns_present` | 28 个字段名全部存在 |
| `test_load_samples_by_single_hole` | 过滤 ZKTEST001，返回该孔全部 20 行 |
| `test_load_samples_by_multiple_holes` | 过滤 ZKTEST001+ZKTEST002，返回两个孔的行 |
| `test_load_samples_none_returns_all` | hole_ids=None 返回全部 180 行 |
| `test_save_creates_new_version` | 保存后版本号递增，文件实际存在 |
| `test_save_preserves_data` | 保存后再加载，数据完全一致 |

---

### Step 3.2 — `repositories/rule_repository.py`

**实现规则配置的加载。第一版规则配置存放在 `config/` 目录下的 YAML 文件中。**

```python
def load_quality_rules() -> list[dict]
    # 加载 config/quality_rules.yaml
    # 返回规则列表，每条包含 rule_id, rule_name, module, default_param, risk_level, auto_fix_allowed

def load_default_params() -> dict
    # 加载 config/default_params.yaml
    # 返回默认参数字典：tolerance_m, fill_value, au_thresholds 等

def load_mineralization_rule(rule_id: str) -> MineralizationRule
    # 加载指定规则
    # "conservative" → config/rules/conservative.yaml
    # "liberal" → config/rules/liberal.yaml
    # 其他 → 按 rule_path 查找，找不到抛 FileNotFoundError

def load_user_rule(rule_path: str) -> MineralizationRule
    # 解析用户自定义 YAML 规则文件
    # 格式不合法时抛 ValueError，附带具体错误信息
    # 解析成功后构造 MineralizationRule 对象
```

**阶段性测试**：`tests/test_rule_repository.py`

| 测试项 | 预期结果 |
|-------|---------|
| `test_load_quality_rules_has_required_fields` | 每条规则含 rule_id, risk_level, auto_fix_allowed, module |
| `test_load_quality_rules_risk_level_enum` | risk_level 值在 fatal/high/medium/low 范围内 |
| `test_load_default_params_has_tolerance` | default_params 含 quality.tolerance_m 和 preprocessing.au_grade_fill_value |
| `test_load_conservative_rule` | 返回 MineralizationRule(mode=conservative)，含 au_threshold |
| `test_load_liberal_rule` | 返回 MineralizationRule(mode=liberal) |
| `test_load_nonexistent_rule_raises` | 不存在的 rule_id 抛 FileNotFoundError |
| `test_invalid_user_rule_format_raises` | 格式错误的用户规则抛 ValueError |
| `test_conservative_au_threshold_gt_liberal` | conservative.au_threshold >= liberal.au_threshold |

---

### Step 3.3 — `repositories/result_repository.py` & `artifact_repository.py`

**result_repository.py** — 处理报告和中间结果的持久化：

```python
def save_profile_report(report: DatasetProfileReport) -> str      # 返回 report_id
def save_quality_report(report: QualityReport) -> str              # 返回 report_id
def save_mineralization_result(report: MineralizationReport) -> str # 返回 result_id
def save_statistics_result(result: StatisticsResult) -> str        # 返回 result_id
def save_repair_log(result: RepairResult) -> str                   # 返回 log_id
def load_report(report_id: str) -> dict                            # 按 ID 读取报告
```

第一版保存到 `.deer-flow/ddprocessing/results/` 目录，格式为 JSON。

**artifact_repository.py** — 处理输出文件的管理：

```python
def save_chart_artifact(chart: ChartObject) -> str          # 返回 artifact_id
def save_csv_artifact(df: pd.DataFrame, name: str) -> str   # 返回 artifact_id
def save_zip_artifact(file_paths: list[str], name: str) -> str  # 返回 artifact_id
def get_download_ref(artifact_id: str) -> str               # 返回下载 URL 或本地文件路径
```

第一版 artifact 保存到 `.deer-flow/ddprocessing/artifacts/` 目录。

---

## 阶段 4：实现 Services

**目标**：每个 Service 是业务编排层，协调 operators + repositories，形成可被 tools/skills/API 复用的业务能力。Service 内部调用 operators 完成计算，调用 repositories 完成数据读写。

**本阶段涉及的文件（全部位于 `backend/app/ddprocessing/services/`）：**

| 文件 | 说明 |
|-----|------|
| `profiling_service.py` | 数据画像与预处理 |
| `quality_service.py` | 数据质控与修复 |
| `mineralization_service.py` | 矿化段识别与规则对比 |
| `feature_service.py` | 成矿有利特征提取、特征强度对比、围岩分析 |
| `statistics_service.py` | 意图驱动统计分析与图表生成 |
| `delivery_service.py` | 成果完整性检查与打包交付 |

---

### Step 4.1 — `services/profiling_service.py`

```python
class ProfilingService:
    def profile(self, dataset_id: str, hole_ids: list[str] | None = None) -> DatasetProfileReport
        # 流程：
        #   1. dataset_repo.load_samples(dataset_id, hole_ids) → DataFrame
        #   2. 统计 DatasetScaleSummary（孔数、样品数、总进尺、深度跨度）
        #   3. 逐个字段检测 MissingFieldSummary（缺失数量、缺失占比）
        #   4. 生成 PreprocessingSuggestion 列表
        #      - au_grade 含 <0.10 前缀 → 建议规范化为 au_grade_numeric
        #      - au_grade 缺失 → 建议按 fill_value 填充
        #      - lithology 缺失 → 建议向上对齐
        #   5. 构造 DatasetProfileReport → 保存 → 返回

    def apply_preprocessing(self, dataset_id: str, confirmation_id: str, suggestions: list[PreprocessingSuggestion]) -> OperationResult
        # 流程：
        #   1. 验证 confirmation_id 有效性
        #   2. 根据 suggestions 执行对应预处理：
        #      - normalize_au_grade: 调用 preprocessing.normalize_au_grade
        #      - fill_default: 调用 preprocessing.fill_missing_au_grade
        #      - align_upward: 调用 preprocessing.align_lithology_upward
        #   3. 调用 preprocessing.standardize_depth_types 和 compute_sample_length
        #   4. dataset_repo.save_dataset_version 保存新版本
        #   5. 返回 OperationResult
```

---

### Step 4.2 — `services/quality_service.py`

```python
class QualityService:
    def run_check(self, dataset_id: str, hole_ids: list[str] | None = None) -> QualityReport
        # 流程：
        #   1. dataset_repo.load_samples → DataFrame
        #   2. preprocessing.standardize_depth_types → 确保深度列为 float
        #   3. preprocessing.compute_sample_length → 计算样长偏差
        #   4. 依次调用 quality_rules 中的全部检测函数：
        #      detect_sample_length_mismatch + detect_depth_overlap + detect_depth_gap
        #      + detect_invalid_depth_order + detect_core_gt_sample
        #      + detect_coord_anomaly + detect_angle_out_of_range
        #      + detect_length_inconsistency
        #   5. 汇总所有 issues，按 level 分类统计
        #   6. 构造 QualityReport → 保存 → 返回

    def preview_fix(self, dataset_id: str, report_id: str) -> RepairPreview
        # 流程：
        #   1. 加载 QualityReport
        #   2. 筛选 level=low 且 auto_fix_allowed=True 的 issues
        #   3. 为每个 issue 生成 RepairAction 预览（before/after 值）
        #   4. 生成 confirmation_id（UUID）
        #   5. 生成 estimated_changes 文本摘要
        #   6. 将 confirmation_id 存入 pending_confirmation（通过 state 或内存）
        #   7. 返回 RepairPreview（不实际执行修复）

    def apply_fix(self, dataset_id: str, confirmation_id: str) -> RepairResult
        # 流程：
        #   1. 验证 confirmation_id 与 preview 阶段生成的一致
        #   2. 加载数据集和对应的 issues
        #   3. 调用 repair.fix_sample_length（及其他 low 级修复函数）
        #   4. dataset_repo.save_dataset_version 保存修复后数据（版本号 +1）
        #   5. result_repo.save_repair_log 保存修复日志
        #   6. 返回 RepairResult
```

---

### Step 4.3 — `services/mineralization_service.py`

```python
class MineralizationService:
    def identify(self, dataset_id: str, rule_id: str) -> MineralizationReport
        # 流程：
        #   1. rule_repo.load_mineralization_rule(rule_id) → MineralizationRule
        #   2. dataset_repo.load_samples → DataFrame
        #   3. mineral_rules.identify_by_grade → 标注候选段
        #   4. mineral_rules.merge_continuous_intervals → 合并相邻段
        #   5. mineral_rules.apply_lithology_weight → 岩性加权
        #   6. mineral_rules.apply_alteration_weight → 蚀变加权
        #   7. mineral_rules.apply_description_weight → 描述关键词加权
        #   8. mineral_rules.score_confidence → 置信等级
        #   9. mineral_rules.classify_interval_type → 段类型
        #   10. 加载当前质量报告，mineral_rules.downgrade_for_quality_issues → 质量降级
        #   11. 构造 MineralizationReport → 保存 → 返回

    def compare_rules(self, dataset_id: str, rule_a_id: str, rule_b_id: str) -> RuleComparisonResult
        # 流程：
        #   1. 分别调用 identify(rule_a_id) 和 identify(rule_b_id)
        #   2. 比较两套结果，识别 only_in_a、only_in_b、common
        #   3. 生成差异摘要文本（中文，描述段数、厚度、品位差异）
        #   4. 返回 RuleComparisonResult
```

---

### Step 4.4 — `services/feature_service.py`

```python
class FeatureService:
    def extract_prospectivity_features(self, dataset_id: str, mineralized_result_id: str) -> dict
        # 提取成矿有利特征，包括：
        #   1. 有利岩性命中统计
        #   2. 有利蚀变命中统计
        #   3. 综合成矿有利度评分
        # 返回特征增强数据

    def analyze_feature_strength(self, dataset_id: str, thresholds: list[float]) -> dict
        # 对应 Agent 测试任务 T006
        # 调用 feature_scoring.analyze_feature_strength
        # 对每个阈值分别统计岩性、矿化关键词、蚀变特征强度排名
        # 返回多阈值对比结果

    def analyze_wallrock(self, dataset_id: str, mineralized_result_id: str, buffers: list[float] = [5, 10, 15, 20]) -> dict
        # 对应 Agent 测试任务 T007
        # 调用 feature_scoring.analyze_wallrock_distribution
        # 对每个矿化段分析上下指定米数的围岩岩性分布
        # 返回按矿化段 × buffer 距离的围岩统计
```

---

### Step 4.5 — `services/statistics_service.py`

```python
class StatisticsService:
    def generate(self, dataset_id: str, request: StatisticsRequest) -> StatisticsResult
        # 流程：
        #   1. 加载数据集
        #   2. 按 request.group_by 分组
        #   3. 按 request.metrics 逐项计算指标
        #   4. 生成图表数据和洞察摘要
        #   5. 返回 StatisticsResult

    def build_chart(self, dataset_id: str, chart_type: ChartType, group_by: GroupDimension, metric: MetricType) -> ChartObject
        # 构造 ECharts option 对象
        # pie → utils/chart_builder.build_pie_option
        # bar → utils/chart_builder.build_bar_option
        # histogram → utils/chart_builder.build_histogram_option
        # scatter → utils/chart_builder.build_scatter_option
        # table → utils/chart_builder.build_table_data

    def summarize(self, result_id: str) -> InsightSummary
        # 从统计结果中提取核心发现和建议
```

---

### Step 4.6 — `services/delivery_service.py`

```python
class DeliveryService:
    def validate(self, dataset_id: str) -> DeliveryReadinessCheck
        # 检查以下成果项是否就绪：
        #   1. 标准化采样表（always ready，从宽表可直接导出）
        #   2. 数据画像报告（检查 report 是否存在）
        #   3. 质控报告（检查 quality report 是否存在）
        #   4. 修复日志（如果有修复操作）
        #   5. 矿化段清单（检查 mineralization result 是否存在）
        #   6. 统计图表摘要（检查 statistics result 是否存在）
        #   7. 规则配置快照（always ready，从 config 读取）
        # 返回就绪状态，is_required=True 且 is_ready=False 的项进入 blocking_items

    def preview(self, dataset_id: str) -> DeliveryPackagePreview
        # 生成 confirmation_id
        # 列出将包含的所有文件
        # 估算文件大小
        # 返回预览（不实际打包）

    def build(self, dataset_id: str, confirmation_id: str) -> DeliveryPackageResult
        # 验证 confirmation_id
        # 导出各成果 CSV
        # 打包为 ZIP
        # 返回下载引用
```

---

### Services 集成测试

每个 service 一个测试文件，位于 `tests/` 下。

| 测试项（以 QualityService 为例） | 预期结果 |
|--------------------------------|---------|
| `test_run_check_with_fixture` | 从 fixture 数据识别出多条 issue |
| `test_run_check_finds_sample_length_error` | ZKTEST002 的样长错误被识别 |
| `test_run_check_finds_overlap` | ZKTEST003 的重叠被识别 |
| `test_run_check_finds_gap` | ZKTEST003 的间隙被识别 |
| `test_run_check_finds_core_gt_sample` | ZKTEST004 的岩心长超样长被识别 |
| `test_run_check_finds_coord_anomaly` | ZKTEST005 的坐标异常被识别 |
| `test_run_check_issue_levels_match_expected` | low/medium/high 分级正确 |
| `test_preview_generates_non_empty_confirmation_id` | confirmation_id 为非空 UUID |
| `test_apply_fix_with_wrong_id_returns_failed` | 错误 ID 返回 OperationResult(status=failed) |
| `test_apply_fix_with_correct_id_succeeds` | 正确 ID 修复成功，版本号递增 |
| `test_apply_fix_only_affects_low_risk` | 中高风险 issue 未被修复 |
| `test_identify_returns_mineralization_report` | 识别结果可构造 MineralizationReport |
| `test_compare_conservative_vs_liberal` | 保守规则段数 < 宽松规则段数 |
| `test_wallrock_analysis_returns_four_buffers` | 4 个 buffer 距离结果完整 |

---

## 阶段 5：实现 Tools（Agent 可调用接口）

**目标**：每个工具函数包装一个 Service 方法，面向 Agent 暴露稳定的业务动作接口。不做纯 mock，直接接入 fixture 数据和 service 层。

**本阶段涉及的文件（全部位于 `backend/app/ddprocessing/tools/`）：**

| 文件 | 函数 | 说明 |
|-----|------|------|
| `data_profile.py` | `profile_dataset` | 扫描数据集，生成数据体检报告 |
| | `suggest_preprocessing` | 分析缺失情况，给出预处理建议 |
| | `apply_preprocessing` | 确认后执行填充/对齐（需要 confirmation_id） |
| `quality_check.py` | `run_quality_check` | 执行全部质控规则检测，生成分级异常清单 |
| | `preview_quality_fix` | 预览低风险修复方案，生成 confirmation_id |
| | `apply_quality_fix` | 确认后执行低风险修复（需要 confirmation_id） |
| `mineralization.py` | `identify_mineralized_intervals` | 按指定规则识别疑似矿化段 |
| | `compare_mineralization_rules` | 保守/宽松/自定义规则结果对比 |
| | `list_mineralized_intervals` | 输出结构化矿化段清单（含命中依据和置信等级） |
| `feature_extract.py` | `analyze_feature_strength` | 多阈值特征强度对比（对应 T006） |
| | `analyze_wallrock_distribution` | 矿化段上下围岩岩性分布分析（对应 T007） |
| | `extract_prospectivity_features` | 成矿有利特征提取与评分 |
| `statistics.py` | `generate_statistics` | 按意图生成分组统计结果 |
| | `build_chart` | 构造 ECharts/Table 数据对象 |
| | `summarize_statistics` | 从统计结果输出洞察摘要 |
| `delivery.py` | `validate_delivery_readiness` | 检查全部成果的完整性 |
| | `preview_delivery_package` | 预览成果包内容并生成 confirmation_id |
| | `build_delivery_package` | 确认后生成 ZIP/CSV 成果包（需要 confirmation_id） |

每个工具函数的要求：
- 入参简单、语义明确，便于 Agent 理解和调用
- 返回值结构稳定，符合对应的 schema 定义
- 错误信息用中文，适合直接展示给用户
- 写操作类工具（`apply_*`、`build_*`）必须校验 `confirmation_id`，未通过时返回失败状态

---

### 工具层集成测试

**文件**：`tests/test_tools_integration.py`

| 测试项 | 覆盖点 |
|-------|-------|
| `test_profile_dataset_returns_valid_report` | 返回值能通过 `DatasetProfileReport.model_validate()` |
| `test_apply_preprocessing_requires_confirmation` | 无 confirmation_id 时返回 status=failed |
| `test_quality_check_finds_issues` | fixture 数据上检出多条 issue |
| `test_apply_fix_wrong_confirmation_rejected` | 错误 confirmation_id 返回 status=failed |
| `test_mineralization_conservative_lt_liberal` | 保守规则识别段数 ≤ 宽松规则 |
| `test_no_confirmed_orebody_in_tool_output` | 矿化段输出中不含确定性矿体词汇 |
| `test_feature_strength_compare_two_thresholds` | 两个阈值下均返回完整排名数据 |
| `test_wallrock_analysis_four_buffers` | 4 个 buffer 距离全部有结果 |
| `test_build_delivery_requires_confirmation` | 无确认 ID 时拒绝打包 |
| `test_full_pipeline_with_fixture` | 用 fixture 数据跑通完整六阶段流程：profile → qc → fix → mineralize → statistics → deliver |
| `test_all_tool_returns_json_serializable` | 所有工具返回值可 JSON 序列化 |
| `test_tool_error_messages_in_chinese` | 异常时返回的错误 message 为中文 |

---

## 阶段 6：接入 Agent / LangGraph

**目标**：让 deer-flow 能加载 DDProcessing Agent，Agent 能够理解六阶段任务流并正确调用工具。

**本阶段涉及的文件（全部位于 `backend/app/ddprocessing/agents/mineral_agent/`）：**

| 文件 | 说明 |
|-----|------|
| `state.py` | Agent 运行态状态定义，只存 ID 和摘要，不存 DataFrame |
| `prompt.py` | 系统提示词，描述六阶段流程和输出约束 |
| `agent.py` | `make_ddprocessing_agent` 工厂函数，注册工具和中间件 |
| `middlewares/stage_tracker.py` | 阶段进度追踪，根据工具调用更新 current_stage |
| `middlewares/confirmation.py` | 写操作确认拦截，确保 apply_* 类操作先经过 preview |

---

### Step 6.1 — `agents/mineral_agent/state.py`

**实现 `DDProcessingState`**

```python
class DDProcessingState(TypedDict):
    current_stage: str
        # 当前处理阶段，枚举值：
        # "profile" / "quality" / "mineralization" / "feature" / "statistics" / "delivery"
        # 由 StageTrackerMiddleware 根据最近一次工具调用自动更新

    dataset_id: str | None
        # 当前数据集的唯一标识，预处理和修复后版本号可能变化

    active_hole_ids: list[str] | None
        # 当前用户关注的钻孔列表，None 表示全选

    profile_report_id: str | None
        # 数据画像报告的 ID，用于后续引用

    quality_report_id: str | None
        # 质控报告的 ID，用于修复预览和矿化识别质量降级

    repair_version: int | None
        # 修复后数据集版本号

    mineralization_result_id: str | None
        # 矿化识别结果的 ID

    selected_rule_ids: list[str]
        # 当前启用的识别规则列表（默认 ["conservative", "liberal"]）

    feature_result_id: str | None
        # 成矿有利特征分析结果的 ID

    chart_ids: list[str]
        # 已生成的图表 ID 列表

    delivery_package_id: str | None
        # 成果包 ID

    pending_confirmation: dict | None
        # 等待用户确认的操作信息
        # 结构：{"confirmation_id": str, "action_type": str, "preview_summary": str, "expires_at": datetime}
        # confirmation_id 是 apply_* 操作的门禁 key
```

**约束**：state 中只存 ID 和摘要，不存 DataFrame 或大型数据表。大数据通过 repository 按 ID 读取。

---

### Step 6.2 — `agents/mineral_agent/prompt.py`

**实现 `build_system_prompt()` 函数，返回系统提示词字符串。**

提示词必须包含以下内容：

**1. 角色定位**
- 你是矿产数据处理专家 Agent，辅助地质师完成从原始数据到分析成果的标准化流程
- 你的职责是分析数据、发现问题、提出建议，并在用户确认后执行操作

**2. 数据约定**
- 字段映射与宽表生成由系统后端完成，你继承标准化宽表（28 列）
- 数据已就绪（dataset_id），你不需要做字段识别或 Excel 解析
- 直接从数据体检和质控开始工作

**3. 六阶段工作流**
- 阶段一：数据画像 — 汇报数据规模、缺失统计、预处理建议
- 阶段二：数据质控 — 检测异常、分级展示、生成修复预览
- 阶段三：矿化识别 — 保守/宽松/自定义规则识别、规则对比、输出矿化段
- 阶段四：特征提取 — 多阈值特征强度对比、围岩岩性分布分析
- 阶段五：统计分析 — 分组统计、图表生成、洞察摘要
- 阶段六：成果打包 — 完整性检查、成果包预览、确认后导出

**4. 写操作约束（硬性规则）**
- `apply_preprocessing`、`apply_quality_fix`、`build_delivery_package` 在调用前必须先调用对应的 `preview_*` 工具
- 严重错误（fatal/high）只报告，不修复，必须等待用户决策
- 中风险问题（medium）生成建议，等待人工确认，确认前不修改数据
- 低风险问题（low）在用户确认参数后可调用修复

**5. 输出硬约束（来自数据包说明）**
- 只能输出"疑似矿化段""疑似异常段""重点复核段"
- 不得输出"确定矿体""矿体圈定结论""资源储量结论"等确定性表述
- 数据质量未确认的区段，矿化识别结果必须降级为"重点复核段"
- 孔位坐标异常会影响空间解释，必须向用户提示
- 这是合成测试数据，不代表真实地质结论

**6. 交互风格**
- 每次完成一个阶段后，简要总结结果并建议下一步操作
- 涉及修改数据的操作，必须明确说明影响范围和参数
- 使用专业但不晦涩的中文，字段名用英文（如 `hole_id`）

---

### Step 6.3 — `agents/mineral_agent/middlewares/stage_tracker.py`

**实现 `StageTrackerMiddleware`**

根据最近一次成功执行的工具调用，更新 `state.current_stage`。

```python
TOOL_TO_STAGE_MAP = {
    "profile_dataset":              "profile",
    "suggest_preprocessing":        "profile",
    "apply_preprocessing":          "profile",
    "run_quality_check":            "quality",
    "preview_quality_fix":          "quality",
    "apply_quality_fix":            "quality",
    "identify_mineralized_intervals": "mineralization",
    "compare_mineralization_rules":   "mineralization",
    "list_mineralized_intervals":     "mineralization",
    "analyze_feature_strength":       "feature",
    "analyze_wallrock_distribution":  "feature",
    "extract_prospectivity_features": "feature",
    "generate_statistics":            "statistics",
    "build_chart":                    "statistics",
    "summarize_statistics":           "statistics",
    "validate_delivery_readiness":    "delivery",
    "preview_delivery_package":       "delivery",
    "build_delivery_package":         "delivery",
}
```

中间件逻辑：
1. 在每次工具调用返回后，检查工具名称
2. 如果工具在映射表中，将 `state.current_stage` 更新为对应阶段
3. 注入阶段信息到 Agent 上下文（如"当前阶段：数据质控"），帮助 Agent 理解当前进度

---

### Step 6.4 — `agents/mineral_agent/middlewares/confirmation.py`

**实现 `ConfirmationMiddleware`**

拦截以下工具调用，在执行前验证 `confirmation_id`：
- `apply_preprocessing`
- `apply_quality_fix`
- `build_delivery_package`

中间件逻辑：
1. 检查工具调用参数中是否包含 `confirmation_id`
2. 验证该 `confirmation_id` 在 `state.pending_confirmation` 中存在
3. 验证 `confirmation_id` 未过期（`expires_at > now`）
4. 未通过验证时，拦截执行并返回中文提示："请先调用 `preview_*` 工具生成预览并获取确认 ID，确认后再执行此操作"
5. 通过验证后，清除 `state.pending_confirmation` 中的对应记录，允许执行

注意：确认 ID 由对应的 `preview_*` 工具生成并存入 `state.pending_confirmation`。如果用户长时间未确认导致过期，需要重新调用 `preview_*`。

---

### Step 6.5 — `agents/mineral_agent/agent.py`

**实现 `make_ddprocessing_agent(config: dict)` 工厂函数**

```python
def make_ddprocessing_agent(config: dict):
    # 1. 加载全部 DDProcessing 工具（18 个函数）
    tools = [
        # 阶段一：数据画像
        profile_dataset, suggest_preprocessing, apply_preprocessing,
        # 阶段二：数据质控
        run_quality_check, preview_quality_fix, apply_quality_fix,
        # 阶段三：矿化识别
        identify_mineralized_intervals, compare_mineralization_rules, list_mineralized_intervals,
        # 阶段四：特征提取
        analyze_feature_strength, analyze_wallrock_distribution, extract_prospectivity_features,
        # 阶段五：统计分析
        generate_statistics, build_chart, summarize_statistics,
        # 阶段六：成果打包
        validate_delivery_readiness, preview_delivery_package, build_delivery_package,
    ]

    # 2. 注册中间件
    middlewares = [
        StageTrackerMiddleware(),
        ConfirmationMiddleware(),
    ]

    # 3. 创建 Agent
    return create_agent(
        model=load_chat_model(config),        # 从 config 中获取 LLM 配置
        tools=tools,
        middleware=middlewares,
        system_prompt=build_system_prompt(),
        state_schema=DDProcessingState,
    )
```

---

### 阶段 6 单元测试

| 文件 | 测试项 | 覆盖点 |
|-----|-------|-------|
| `test_agent_state.py` | `test_state_default_values` | `current_stage` 默认值、`selected_rule_ids` 默认含 conservative/liberal |
| | `test_state_pending_confirmation_structure` | pending_confirmation 结构包含必需字段 |
| `test_confirmation_middleware.py` | `test_blocked_without_confirmation_id` | 无 confirmation_id 时 apply_quality_fix 被拦截 |
| | `test_passes_with_valid_confirmation_id` | 有效 ID 通过拦截，工具正常执行 |
| | `test_blocked_with_expired_confirmation_id` | 过期 ID 被拦截并返回过期提示 |
| | `test_blocked_with_wrong_confirmation_id` | 不存在的 ID 被拦截 |
| | `test_confirmation_cleared_after_use` | 确认执行后 pending_confirmation 被清除 |
| `test_stage_tracker.py` | `test_stage_updates_on_profile` | 调用 profile_dataset 后 current_stage == "profile" |
| | `test_stage_updates_on_quality` | 调用 run_quality_check 后 current_stage == "quality" |
| | `test_stage_updates_on_mineralization` | 调用 identify_mineralized_intervals 后 current_stage == "mineralization" |
| | `test_stage_not_updated_on_unknown_tool` | 未在映射表中的工具调用不改变 current_stage |

---

## 阶段 7：实现 Skills

**目标**：Skills 是对工具组合的高层封装，每个 Skill 对应一个完整的业务流程片段。Skill 负责编排工具调用顺序、确认节点和结果解释，不承载底层算法。

**本阶段涉及的文件（全部位于 `backend/app/ddprocessing/skills/`）：**

| 文件 | 名称 | 编排的工具链 |
|-----|------|------------|
| `data_profile_skill.py` | 数据画像流程 | profile_dataset → suggest_preprocessing → 等待确认 → apply_preprocessing |
| `quality_check_skill.py` | 数据质控流程 | run_quality_check → 分级展示 → preview_quality_fix → 等待确认 → apply_quality_fix |
| `mineralization_skill.py` | 矿化识别流程 | identify_mineralized_intervals → compare_mineralization_rules → list_mineralized_intervals |
| `statistics_skill.py` | 统计分析流程 | generate_statistics → build_chart → summarize_statistics |
| `delivery_skill.py` | 成果打包流程 | validate_delivery_readiness → preview_delivery_package → 等待确认 → build_delivery_package |

每个 Skill 的核心是一个 `run()` 方法，接受 `dataset_id` 和用户参数，返回 Skill 执行摘要。

---

## 阶段 8：配置文件

**目标**：将规则参数、默认阈值、修复策略等从代码中抽离到 YAML 配置文件，便于非开发人员调整和版本管理。

**目录**：`backend/app/ddprocessing/config/`

```
config/
├── default_params.yaml          # 全局默认参数
├── quality_rules.yaml           # 质控规则注册表
├── field_mapping.yaml           # 字段映射定义（原始列名 → 标准列名，供后端使用）
└── rules/
    ├── conservative.yaml        # 保守矿化识别规则
    ├── liberal.yaml             # 宽松矿化识别规则
    └── templates/
        └── gold_high_grade.yaml # 金矿高品位规则模板
```

**`default_params.yaml` 示例：**
```yaml
quality:
  tolerance_m: 0.01
  coord_anomaly_factor: 10.0
  angle_min: 0
  angle_max: 180
  length_inconsistency_tolerance_m: 0.05

preprocessing:
  au_grade_fill_value: 0.001
  lithology_align: "upward"

mineralization:
  au_threshold_conservative: 1.0
  au_threshold_liberal: 0.5
  waste_thickness_conservative_m: 1.0
  waste_thickness_liberal_m: 2.0
  favorable_lithology_keywords:
    - 金矿化碎裂岩
    - 碎裂蚀变泥岩
    - 硅化碎裂岩
    - 含炭硅质岩
  favorable_alteration_keywords:
    - 黄铁矿化
    - 石英脉
    - 硅化
    - 褐铁矿化
    - 绢云母化

delivery:
  export_format: zip
  include_rule_snapshot: true
  include_repair_log: true
```

**`conservative.yaml` 示例：**
```yaml
rule_id: conservative
mode: conservative
au_threshold: 1.0
waste_thickness_m: 1.0
required_lithology_keywords:
  - 金矿化碎裂岩
  - 含金碎裂岩
required_alteration_keywords:
  - 黄铁矿化
  - 硅化
description: "高品位保守规则，严控连续性，夹石容忍度低（1m），适用于工业品位评估场景"
```

**`liberal.yaml` 示例：**
```yaml
rule_id: liberal
mode: liberal
au_threshold: 0.5
waste_thickness_m: 2.0
required_lithology_keywords:
  - 金矿化碎裂岩
  - 碎裂蚀变泥岩
  - 硅化碎裂岩
  - 含炭硅质岩
required_alteration_keywords:
  - 黄铁矿化
  - 石英脉
  - 硅化
  - 褐铁矿化
description: "低品位宽松规则，强调厚度连续性，夹石容忍度高（2m），适用于异常筛查场景"
```

---

### 配置加载测试

**文件**：`tests/test_config_loading.py`

| 测试项 | 覆盖点 |
|-------|-------|
| `test_default_params_yaml_exists_and_valid` | 文件存在且可被 `yaml.safe_load` 解析 |
| `test_default_params_has_quality_section` | quality 段含 tolerance_m, coord_anomaly_factor |
| `test_default_params_has_preprocessing_section` | preprocessing 段含 au_grade_fill_value |
| `test_quality_rules_yaml_valid` | 每条规则含 rule_id、risk_level、auto_fix_allowed、module 字段 |
| `test_quality_rules_risk_level_enum_valid` | risk_level 值均在 fatal/high/medium/low 范围内 |
| `test_field_mapping_yaml_complete` | 28 个目标字段全部有原始名→标准名映射 |
| `test_conservative_rule_loadable_and_valid` | 能构造为 MineralizationRule 对象，mode=conservative |
| `test_liberal_rule_loadable_and_valid` | 能构造为 MineralizationRule 对象，mode=liberal |
| `test_rule_param_ranges_positive` | au_threshold > 0，waste_thickness_m >= 0 |
| `test_conservative_au_threshold_gt_liberal` | conservative.au_threshold >= liberal.au_threshold |
| `test_conservative_waste_le_liberal` | conservative.waste_thickness_m <= liberal.waste_thickness_m |

---

## 附录：文件结构总览（调整版）

```
backend/app/ddprocessing/
├── agents/mineral_agent/
│   ├── agent.py                 # make_ddprocessing_agent 工厂函数
│   ├── prompt.py                # build_system_prompt 系统提示词生成
│   ├── state.py                 # DDProcessingState 运行态状态定义
│   └── middlewares/
│       ├── confirmation.py      # 写操作确认拦截中间件
│       └── stage_tracker.py     # 阶段进度追踪中间件
│
├── config/
│   ├── default_params.yaml      # 全局默认参数（tolerance、填充值、阈值等）
│   ├── quality_rules.yaml       # 质控规则注册表（规则 ID、名称、风险级别等）
│   ├── field_mapping.yaml       # 字段映射定义（供后端字段映射使用）
│   └── rules/
│       ├── conservative.yaml    # 保守矿化识别规则（高品位、严连续性）
│       ├── liberal.yaml         # 宽松矿化识别规则（低品位、强调厚度）
│       └── templates/
│           └── gold_high_grade.yaml  # 金矿高品位规则模板
│
├── operators/
│   ├── preprocessing.py         # 数据预处理：品位规范化、缺失填充、岩性对齐、样长计算
│   ├── quality_rules.py         # 质控规则检测：样长、重叠、间隙、越界、岩心长、坐标、角度、一致性
│   ├── repair.py                # 低风险自动修复：样长修正、间隙闭合、重叠等分
│   ├── mineral_rules.py         # 矿化识别：品位筛选、连续合并、多证据加权、置信评分、质量降级
│   ├── feature_scoring.py       # 特征提取：有利岩性/蚀变评分、多阈值对比、围岩分布分析
│   └── aggregation.py           # 统计聚合：分组、计数、厚度、品位指标、厚度分箱
│
├── repositories/
│   ├── dataset_repository.py    # 宽表加载、按孔筛选、版本保存
│   ├── rule_repository.py       # 质控规则、矿化规则、默认参数的加载
│   ├── result_repository.py     # 报告/结果（画像、质控、矿化、统计、修复日志）的持久化
│   └── artifact_repository.py   # 成果文件（图表、CSV、ZIP）的管理
│
├── schemas/
│   ├── common.py                # DatasetRef、DepthRange、HoleSelection、确认对象
│   ├── profile.py               # 数据画像报告、规模摘要、缺失统计、预处理建议
│   ├── quality.py               # 异常项、异常分级、修复预览、修复动作、修复日志
│   ├── mineralization.py        # 识别规则、矿化段、置信等级、规则对比、识别报告
│   ├── statistics.py            # 统计意图、分组维度、统计指标、图表对象、洞察摘要
│   └── delivery.py              # 成果项、完整性检查、成果包预览、导出结果
│
├── services/
│   ├── profiling_service.py     # 数据画像与预处理业务编排
│   ├── quality_service.py       # 数据质控与修复业务编排
│   ├── mineralization_service.py # 矿化段识别与规则对比业务编排
│   ├── feature_service.py       # 特征提取、特征强度对比、围岩分析业务编排
│   ├── statistics_service.py    # 统计分析、图表生成业务编排
│   └── delivery_service.py      # 成果检查与打包交付业务编排
│
├── skills/
│   ├── data_profile_skill.py    # 数据画像流程模板
│   ├── quality_check_skill.py   # 数据质控与修复流程模板
│   ├── mineralization_skill.py  # 矿化识别与规则调优流程模板
│   ├── statistics_skill.py      # 意图驱动统计分析流程模板
│   └── delivery_skill.py        # 成果检查与打包交付流程模板
│
├── tools/
│   ├── data_profile.py          # profile_dataset, suggest_preprocessing, apply_preprocessing
│   ├── quality_check.py         # run_quality_check, preview_quality_fix, apply_quality_fix
│   ├── mineralization.py        # identify_mineralized_intervals, compare_mineralization_rules, list_mineralized_intervals
│   ├── feature_extract.py       # analyze_feature_strength, analyze_wallrock_distribution, extract_prospectivity_features
│   ├── statistics.py            # generate_statistics, build_chart, summarize_statistics
│   └── delivery.py              # validate_delivery_readiness, preview_delivery_package, build_delivery_package
│
├── utils/
│   ├── data_loader.py           # CSV/Excel/Parquet 格式读取适配
│   ├── validators.py            # 通用参数校验、schema 校验
│   ├── chart_builder.py         # ECharts 饼图/柱状图/直方图/散点图/表格 option 构造
│   ├── export.py                # CSV 写出、ZIP 打包、文件命名
│   └── text_summary.py          # 报告摘要、图表洞察文本模板化生成
│
└── tests/
    ├── fixtures/
    │   └── merged_test_data.csv     # 合并后的标准化宽表（180行 × 28列）
    ├── test_fixture_loads.py        # fixture 可用性验证
    ├── test_schemas.py              # 全部 schema 的构造/校验/序列化测试
    ├── test_preprocessing.py        # 品位规范化、缺失填充、岩性对齐、样长计算
    ├── test_quality_rules.py        # 逐条质控规则的检测准确性测试
    ├── test_repair.py               # 修复算法正确性和安全性测试
    ├── test_mineral_rules.py        # 矿化识别、置信评分、质量降级测试
    ├── test_feature_scoring.py      # 特征评分、多阈值对比、围岩分析测试
    ├── test_aggregation.py          # 分组统计和指标计算准确性测试
    ├── test_dataset_repository.py   # 宽表加载、筛选、版本保存测试
    ├── test_rule_repository.py      # 规则 YAML 加载和校验测试
    ├── test_profiling_service.py    # 数据画像 service 集成测试
    ├── test_quality_service.py      # 质控与修复 service 集成测试
    ├── test_mineralization_service.py # 矿化识别 service 集成测试
    ├── test_feature_service.py      # 特征分析 service 集成测试
    ├── test_statistics_service.py   # 统计分析 service 集成测试
    ├── test_delivery_service.py     # 成果交付 service 集成测试
    ├── test_tools_integration.py    # 全部工具的端到端集成测试
    ├── test_agent_state.py          # Agent 状态默认值和结构测试
    ├── test_confirmation_middleware.py # 确认拦截中间件测试
    ├── test_stage_tracker.py        # 阶段追踪中间件测试
    └── test_config_loading.py       # YAML 配置文件加载和校验测试
```

> **已废弃文件（字段映射由后端完成，不再属于 Agent 代码职责）：**
> - `tools/data_ingest.py`
> - `skills/data_ingest_skill.py`
> - `services/ingest_service.py`
> - `operators/table_detection.py`
> - `operators/field_mapping.py`
> - `schemas/ingest.py`


<!-- ────────────────────────────────────────────────────────────────────────────
     V1 → V2 迭代分界线
     上方为 V1 原始开发计划（保留存档）
     下方为 V1 实践中发现的问题、修改方案，以及 V2 调整后的开发计划
     ──────────────────────────────────────────────────────────────────────── -->

---

---

# ═══════════════════════════════════════════════════════════════════════════════
#  V2 迭代版开发计划
# ═══════════════════════════════════════════════════════════════════════════════

---

## V1 实践中发现的架构问题

在完成阶段 0-4 的开发后，重新审视 deer-flow 框架的 Skills/Tools 设计，发现了 V1 方案中的四个架构问题：

### 问题 1：Services 层与 Skills 层职责冲突

**V1 设计**：Services 层硬编码了完整的业务流程（如 `QualityService.run_check()` 依次执行 8 个检测器），Skills 层定义为 `.py` 流程模板文件。

**实际发现**：
- deer-flow 的 **Skills 是 .md 文档**（SKILL.md + YAML frontmatter），通过 system prompt 注入给 Agent，Agent 通过 `read_file` 渐进式加载。Skills 不是可执行代码。
- Services 硬编码了执行顺序后，Agent 失去了灵活组合的能力——用户只看一段的深度重叠，也必须跑完 8 个检测器。

### 问题 2：Tools 粒度过粗

**V1 设计**：Tools 暴露的是"粗粒度业务入口"（如 `run_quality_check` 一次跑全部质控）。

**实际发现**：
- 用户有时只需要单个检测器（如只看深度重叠），粗粒度工具浪费计算和 token。
- Agent 看不到底层的操作函数，无法按需组合。
- deer-flow 的 `config.yaml` 中每个 `tool` 对应一个 `BaseTool` 实例，注册路径为 `module.path:variable_name`。多个 `@tool` 函数可以共存于同一个 `.py` 文件，通过不同的变量名区分。

### 问题 3：Skills 存放位置和格式不符合 deer-flow 规范

**V1 设计**：Skills 放在 `backend/app/ddprocessing/skills/` 下，使用 `.py` 文件。

**实际发现**：
- deer-flow 的自定义 Skills 必须放在 `skills/custom/` 目录下（项目根目录）
- Skills 必须是 SKILL.md 格式（YAML frontmatter + Markdown）
- Skills 支持嵌套目录，通过 `os.walk` 递归扫描
- SKILL.md 推荐包含：Capabilities、Instructions/Workflow、Required Tools、Output Format 四段

### 问题 4：Services 层最终冗余

**V1 设计**：Services 编排 operators + repositories。

**实际发现**：
- 当 Tools 改为细粒度、直接调用 operators + repositories 后，Services 只剩下 `load_and_prep()` 一类样板代码。
- 这些加载操作已被 Tools 内联，Services 不再被任何模块调用。
- 最终决策：**删除 Services 层**。

---

## V2 修改方案

### 修改 1：Tools 从粗粒度改为细粒度

每个 operator 独立暴露为 `@tool` 装饰的 `BaseTool` 实例，Agent 按需调用。同时保留 `run_mineralization` 等完整流程工具作为快捷入口。

### 修改 2：Skills 从 .py 改为 SKILL.md

Skills 移到 `skills/custom/ddprocessing/` 下，按四段式编写：Capabilities（能力范围）、Instructions/Workflow（工作流）、Required Tools（必须工具）、Output Format（输出规范），含 `allowed-tools` 白名单。

### 修改 3：删除 Services 层

Services 层的编排职责由细粒度 Tools 承担，数据加载内联到每个 Tool 中。删除整个 `services/` 目录。

### 修改 4：数据清洗移交后端

字段映射和数据清洗（5 步预处理）均在后端完成，Agent 收到的宽表已是清洗后的 33 列数据，直接从质控起步。

---

## V2 开发顺序

```
阶段 0: 确认 fixture 可用（加载清洗后的宽表 CSV）                    ✅ 已完成
阶段 1: 定义 Schemas（common/profile/quality/mineralization/
        statistics/delivery，去掉 ingest）                          ✅ 已完成
阶段 2: 实现 Operators（预处理→质控→修复→矿化→特征/聚合）            ✅ 已完成
阶段 3: 实现 Repositories（宽表读写、规则加载、结果/成果持久化）      ✅ 已完成
阶段 4: ~~实现 Services~~ → 已删除，Tools 直接调 operators+repos
阶段 5: 实现 Tools（细粒度 @tool 函数，39个注册工具）                ✅ 已完成
阶段 6: 接入 Agent（prompt / state / middleware / agent factory）   待开发
阶段 7: 实现 Skills（5个 SKILL.md，放在 skills/custom/ddprocessing/） ✅ 已完成
阶段 8: 配置文件（规则 YAML、默认参数 YAML）                         待开发
```

---

## V2 层级关系

```text
┌─────────────────────────────────────────────────┐
│ config.yaml              Agent 注册层             │
│  tools: [check_sample_length, run_mineralization,│
│          run_group_count, preview_quality_fix...]│
└─────────────────┬───────────────────────────────┘
                  │ function call
┌─────────────────▼───────────────────────────────┐
│ tools/                   @tool 装饰函数           │
│  每个函数: load → operator → return             │
│  Agent 可见，可单独调用                           │
└────────┬──────────────────────┬─────────────────┘
         │                      │
┌────────▼────────┐  ┌──────────▼──────────────────┐
│ repositories/   │  │ operators/                   │
│  数据读写        │  │  纯计算函数                   │
│  Agent 不可见    │  │  Agent 不可见                 │
└─────────────────┘  └─────────────────────────────┘

┌─────────────────────────────────────────────────┐
│ skills/custom/ddprocessing/                      │
│  SKILL.md 文档（system prompt 注入）              │
│  指导 Agent 在什么场景下调用哪些 tools             │
└─────────────────────────────────────────────────┘
```

---

## V2 当前文件结构

```
backend/app/ddprocessing/
├── agents/mineral_agent/
│   ├── agent.py                 # make_ddprocessing_agent()
│   ├── prompt.py                # build_system_prompt()
│   ├── state.py                 # DDProcessingState
│   └── middlewares/
│       ├── confirmation.py      # 写操作确认拦截
│       └── stage_tracker.py     # 阶段状态更新
├── config/                      # 待阶段8
├── operators/                   # ✅ 6个文件
├── repositories/                # ✅ 4个文件
├── schemas/                     # ✅ 6个文件
├── tools/                       # ✅ 6个文件，39个工具
├── utils/                       # 5个辅助文件
└── tests/                       # 测试+debug脚本

skills/custom/ddprocessing/       # ✅ 5个 SKILL.md
```

---

## V2 config.yaml 注册示例

```yaml
tool_groups:
  - name: ddprocessing

tools:
  # 数据画像（5个）
  - {name: profile_dataset,              group: ddprocessing, use: app.ddprocessing.tools.data_profile:profile_dataset}
  - {name: normalize_au_grade_tool,      group: ddprocessing, use: app.ddprocessing.tools.data_profile:normalize_au_grade_tool}
  - {name: fill_missing_au_grade_tool,   group: ddprocessing, use: app.ddprocessing.tools.data_profile:fill_missing_au_grade_tool}
  - {name: align_lithology_upward_tool,  group: ddprocessing, use: app.ddprocessing.tools.data_profile:align_lithology_upward_tool}
  - {name: compute_sample_length_tool,   group: ddprocessing, use: app.ddprocessing.tools.data_profile:compute_sample_length_tool}

  # 数据质控（10个）
  - {name: check_sample_length,          group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_sample_length}
  - {name: check_depth_overlap,          group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_depth_overlap}
  - {name: check_depth_gap,              group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_depth_gap}
  - {name: check_invalid_depth_order,    group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_invalid_depth_order}
  - {name: check_core_gt_sample,         group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_core_gt_sample}
  - {name: check_coord_anomaly,          group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_coord_anomaly}
  - {name: check_angle_out_of_range,     group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_angle_out_of_range}
  - {name: check_length_inconsistency,   group: ddprocessing, use: app.ddprocessing.tools.quality_check:check_length_inconsistency}
  - {name: preview_quality_fix,          group: ddprocessing, use: app.ddprocessing.tools.quality_check:preview_quality_fix}
  - {name: apply_quality_fix,            group: ddprocessing, use: app.ddprocessing.tools.quality_check:apply_quality_fix}

  # 矿化识别（5个）
  - {name: identify_by_grade_tool,       group: ddprocessing, use: app.ddprocessing.tools.mineralization:identify_by_grade_tool}
  - {name: merge_intervals_tool,         group: ddprocessing, use: app.ddprocessing.tools.mineralization:merge_intervals_tool}
  - {name: score_confidence_tool,        group: ddprocessing, use: app.ddprocessing.tools.mineralization:score_confidence_tool}
  - {name: run_mineralization,           group: ddprocessing, use: app.ddprocessing.tools.mineralization:run_mineralization}

  # 特征提取（6个）
  - {name: lithology_score_tool,         group: ddprocessing, use: app.ddprocessing.tools.feature_extract:lithology_score_tool}
  - {name: alteration_score_tool,        group: ddprocessing, use: app.ddprocessing.tools.feature_extract:alteration_score_tool}
  - {name: prospectivity_score_tool,     group: ddprocessing, use: app.ddprocessing.tools.feature_extract:prospectivity_score_tool}
  - {name: run_feature_strength,         group: ddprocessing, use: app.ddprocessing.tools.feature_extract:run_feature_strength}
  - {name: run_wallrock_analysis,        group: ddprocessing, use: app.ddprocessing.tools.feature_extract:run_wallrock_analysis}

  # 统计分析（6个）
  - {name: run_group_count,              group: ddprocessing, use: app.ddprocessing.tools.statistics:run_group_count}
  - {name: run_group_total_thickness,    group: ddprocessing, use: app.ddprocessing.tools.statistics:run_group_total_thickness}
  - {name: run_group_avg_grade,          group: ddprocessing, use: app.ddprocessing.tools.statistics:run_group_avg_grade}
  - {name: run_group_max_grade,          group: ddprocessing, use: app.ddprocessing.tools.statistics:run_group_max_grade}
  - {name: run_group_avg_thickness,      group: ddprocessing, use: app.ddprocessing.tools.statistics:run_group_avg_thickness}
  - {name: run_thickness_bins,           group: ddprocessing, use: app.ddprocessing.tools.statistics:run_thickness_bins}

  # 成果打包（3个）
  - {name: validate_delivery_readiness,  group: ddprocessing, use: app.ddprocessing.tools.delivery:validate_delivery_readiness}
  - {name: preview_delivery_package,     group: ddprocessing, use: app.ddprocessing.tools.delivery:preview_delivery_package}
  - {name: build_delivery_package,       group: ddprocessing, use: app.ddprocessing.tools.delivery:build_delivery_package}
```

---

## V1 → V2 变更速查

| 层级 | V1 | V2 | 原因 |
|------|----|----|------|
| Tools | 粗粒度业务入口 | 细粒度 `@tool` 函数（36个） | Agent 按需组合，节省计算和 token |
| Services | 6 个 Service 类，硬编码流程 | **删除** | 编排职责由 Tools 承担 |
| Skills | `.py` 文件，放在 `backend/app/ddprocessing/skills/` | `SKILL.md`，放在 `skills/custom/ddprocessing/` | 遵循 deer-flow 规范 |
| 数据清洗 | Agent 负责 | 后端负责 | 与字段映射一致，Agent 从清洗后数据起步 |
> - `schemas/ingest.py`


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  DDProcessing v2.0 开发计划（基于 v1.0 已实现能力的新版本规划）             ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

> **v2.0 规划基线**
> - 当前 v1.0 已经完成：标准宽表读取、基础 Schemas、Operators、Repositories、细粒度 Tools、DDProcessing Agent 工厂、确认中间件雏形、`skills/custom/ddprocessing/` 下的 SKILL.md 业务指南。
> - v2.0 不推翻 v1.0 的 deer-flow 接入方式，继续遵守：Skill 是 Markdown 指南，不是可执行代码；Tool 是 Agent 可调用的业务动作；Operator 是不可见的纯计算函数；Repository 负责数据、版本、结果和成果持久化。
> - v2.0 的核心目标是补齐“正式生产闭环”：数据集注册、不可变版本管理、确认状态闭环、低/中风险交互修复、知识词典演进、特征富集对比、矿化段评分重构、通用统计聚合和图件成果输出。

---

## v2.0 总体架构原则

### 1. deer-flow 框架约束

- **Agent 入口保持不变**：继续使用 `backend/langgraph.json` 中的 `ddprocessing_agent` 图入口，指向 `app.ddprocessing.agents.mineral_agent.agent:make_ddprocessing_agent`。
- **Tool 注册保持配置驱动**：新增工具全部注册到 `config.yaml` 的 `ddprocessing` tool group，通过 `get_available_tools(groups=["ddprocessing", "file:read"])` 注入 Agent。
- **Skill 只写 SOP，不写执行代码**：新增或调整 Skills 时，只在 `skills/custom/ddprocessing/{skill-name}/SKILL.md` 中描述触发场景、工具调用顺序、确认节点、输出格式。
- **App/Harness 边界不破坏**：DDProcessing 代码继续放在 `backend/app/ddprocessing/`，不得让 `backend/packages/harness/deerflow/` 反向 import `app.*`。
- **写操作必须可拦截**：所有 `apply_*`、`update_*`、`build_*`、`register_*` 中会改变数据、词典、成果文件或会话状态的工具，都必须走 `preview/confirm/apply` 或等价确认机制。

### 2. 数据与状态约束

- **DataFrame 不进 Agent State**：`DDProcessingState` 只保存 `dataset_id`、`version_id`、`report_id`、`confirmation_id`、`artifact_id` 等轻量引用。
- **原始宽表不可变**：任何修复、隔离、词典映射、文本规范化都生成新 dataset version，不覆盖原始上传宽表。
- **行级操作必须有稳定 ID**：v2.0 需要为宽表生成 `row_id` 或 `sample_id`，不能依赖 Pandas index 作为用户勾选和修复定位依据。
- **所有结果可审计**：质控报告、修复日志、隔离日志、词典变更日志、矿化评分解释、统计图件参数都要保存到 `.deer-flow/ddprocessing/results/` 或 artifacts 目录。

### 3. 字段命名约束

v2.0 继续以 v1.0 标准宽表字段为基础，避免工具文档与代码字段错位：

| 业务含义 | 标准字段 | 备注 |
|---------|---------|------|
| 钻孔编号 | `hole_id` | 主分组键 |
| 起始深度 | `from_depth` | float |
| 终止深度 | `to_depth` | float |
| 样长 | `sample_length` | 原始记录样长 |
| 岩矿心长 | `core_length` | 用于 QC5 |
| Au 原始品位 | `au_grade` | 保留 `<0.10` 等原始值 |
| Au 数值品位 | `au_grade_numeric` | 由规范化算子生成 |
| 低于检出限标记 | `au_below_detection` | 由规范化算子生成 |
| 岩性 | `lithology` / `lith_lithology` | 采样表/岩性表来源 |
| 地质描述 | `lithology_description` / `lith_lithology_description` / `detail_description` | S3/S5 文本特征来源 |
| 坐标 | `x` / `y` / `z` | 孔级字段，需按孔去重检测 |
| 孔长 | `total_depth` / `measured_depth` | QC8 一致性检查 |
| 测斜角 | `x_angle` / `z_angle` | v1.0 当前字段；如后续引入方位角，应新增字段而非混用 |

### 4. deer-flow 框架能力边界（硬约束）

> **重要**：以下约束来自对 deer-flow 框架底层执行代码的逐行审查，v2.0 所有设计必须在此边界内进行，不得假设框架具备下述未实现的能力。

#### 4.1 写 Agent State 的三种机制

deer-flow 中存在三种不同的写 state 机制，适用于不同场景。v2.0 必须根据上下文选择正确的机制。

##### 机制 A：`@tool` 返回 `Command(update=...)`（工具写 state 的唯一方式）

`@tool` 装饰的函数返回普通 `dict` 时，返回值仅作为 `ToolMessage.content` 写入消息历史，**不会**写入 `DDProcessingState` 的自定义字段。`@tool` 要写 state 必须返回 `Command`：

```python
from langgraph.types import Command
from langchain_core.messages import ToolMessage
from langchain.tools import InjectedToolCallId
from typing_extensions import Annotated

@tool
def preview_quality_fix(
    dataset_id: str | None = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    cid = str(uuid.uuid4())
    return Command(update={
        "pending_confirmation": {"confirmation_id": cid, ...},
        "messages": [ToolMessage(content="预览结果...", tool_call_id=tool_call_id)],
    })
```

> **影响**：v2.0 中所有需要写 state 的 `@tool` 函数（preview_*、apply_*、register_* 等）必须用 `Command` + `InjectedToolCallId`。当前框架中 `present_file_tool.py`、`view_image_tool.py` 正确实现了此模式。

##### 机制 B：Middleware 钩子返回 `dict`（middleware 写 state 的方式）

`before_agent`、`after_model`、`after_agent` 等 middleware 钩子返回 `dict | None`，LangGraph 直接将其合并到 state，**无需** `Command`。这是 lead agent 最常用的写 state 方式：

```python
# ThreadDataMiddleware — 每轮对话前写入 thread_data
def before_agent(self, state, runtime):
    return {"thread_data": {**paths}, "messages": messages}

# SandboxMiddleware (eager) — 写入 sandbox
def before_agent(self, state, runtime):
    return {"sandbox": {"sandbox_id": sandbox_id}}

# TitleMiddleware — 首轮对话后写入 title
async def aafter_model(self, state, runtime):
    return {"title": generated_title}
```

> **影响**：DDProcessing 的 `BoundaryGuardMiddleware`、`ConfirmationMiddleware` 可以通过钩子返回 `dict` 直接写 state，无需 `Command`。但钩子无法控制路由（没有 `goto`）。

##### 机制 C：`runtime.state["key"] = value` 原地修改（绕过 reducer）

工具执行期间，`runtime.state` 是对 state dict 的**活引用**，可以直接赋值：

```python
# sandbox/tools.py:1141 — lazy 模式首次 sandbox 工具调用
runtime.state["sandbox"] = {"sandbox_id": sandbox_id}
```

> **注意**：此方式绕过字段的 merge reducer，直接覆盖。仅适用于已知无 reducer 的 `NotRequired` 字段。DDProcessing 应优先使用机制 A（Command）。

##### 三种机制选择指南

| 场景 | 使用机制 | 示例 |
|------|---------|------|
| DDProcessing `@tool` 写 state（preview_*/apply_*/render_*） | A: `Command(update=...)` | `preview_quality_fix` |
| DDProcessing `@tool` 只读查询（check_*/scan_*/calc_*） | 普通 `dict` 即可 | `check_depth_overlap` |
| DDProcessing middleware 钩子写 state | B: 返回 `dict` | `BoundaryGuardMiddleware.before_agent` |
| `ConfirmationMiddleware.wrap_tool_call` 拦截 | 返回 `ToolMessage` 或 `Command` | 直接返回 error ToolMessage |

#### 4.2 没有结构化前端输入通道

Gateway `start_run` 和 `normalize_input` 只处理 `raw_input["messages"]`。run request schema 中虽然存在 `command: dict | None` 和 `checkpoint_id: str | None` 字段，但 `start_run` **从不读取它们**。Agent 的 **唯一输入是 `{"messages": [...]}`**。

**影响**：不能假设前端能传 `{"command": "select_rows", "row_ids": [...]}` 或 `{"cleaning_config": {...}}` 等结构化指令。所有用户输入（包括勾选行、选择路线、填写阈值）都必须通过**自然语言消息**传递给 Agent。前端可提供 UI 辅助生成这些消息文本，但 Agent 接收的始终是 messages。

#### 4.3 ClarificationMiddleware 不是可恢复中断

`ClarificationMiddleware` 内部使用 `Command(goto=END)`（`from langgraph.graph.END`），**不是** LangGraph 的 `interrupt()` / `Command(resume=...)`。这意味着：
- `ask_clarification` 被调用后，当前 run **直接结束**。
- 用户的回复作为**新的 run**（同一 thread_id）启动，从头执行 agent。
- Agent state 仅通过 **Checkpointer** 在 runs 之间持久化。

**影响**：确认流程（preview → 用户确认 → apply）必然跨多个 run。`confirmation_id` 不能只放在内存 state 中，必须落地到**文件/数据库**（即 `confirmation_repository`），确保下一个 run 能读到。

#### 4.4 Artifacts 的可见路径是 `/mnt/user-data/outputs/` + `present_files`

前端只能通过 Gateway artifacts 路由访问 `{thread_dir}/user-data/outputs/` 下的文件。工具必须：
1. 将文件写入 `/mnt/user-data/outputs/`（sandbox 虚拟路径）。
2. 通过 `Command(update={"artifacts": [path]})` 使前端可见。

**DDProcessing 工具获取物理 outputs 路径的正确方式**：

DDProcessing 工具是普通 `@tool`（非 sandbox 工具），不能使用 `sandbox.translate_path()`。应通过 `Runtime` 参数从 `thread_data` 获取物理路径：

```python
from deerflow.tools.types import Runtime

@tool
def render_chart(
    dataset_id: str,
    runtime: Runtime,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    thread_data = runtime.state.get("thread_data") or {}
    outputs_dir = Path(thread_data.get("outputs_path"))
    physical_path = outputs_dir / "chart.json"
    with open(physical_path, "w") as f:
        json.dump(fig_json, f)
    return Command(update={
        "artifacts": ["/mnt/user-data/outputs/chart.json"],
        "messages": [ToolMessage(content="图表已生成。", tool_call_id=tool_call_id)],
    })
```

> **注意**：`thread_data` 由 `ThreadDataMiddleware.before_agent()` 每轮对话前写入 state（返回 `{"thread_data": {...}}`），因此在 DDProcessing 工具执行时 `runtime.state["thread_data"]` 已可用。

**安全约束**：`text/html`、`application/xhtml+xml`、`image/svg+xml` 类型的 artifact 被**强制下载**（XSS 防护），不能内联渲染。如需内联可视化，使用 Plotly JSON 由前端自行渲染，或使用 `image/png`。

---

## v2.0 开发顺序总览

```text
阶段 A0: v1.0 现状对齐与文档/配置清理
阶段 A1: 数据集注册、行 ID、不可变版本与确认状态闭环
阶段 A2: S0 数据接入与清洗策略确认 data_ingestion
阶段 A3: S1 钻孔专业质控 drillhole_qc 重构与增强
阶段 A4: S2 质控修复与多路线交互 qc_repair_freeze
阶段 A5: S3 成矿特征提取与知识字典演进 mineral_feature_extraction
阶段 A6: S4 高低品位对比与特征强度分析 grade_contrast_analysis
阶段 A7: S5 矿化段识别与评分 mineralization_identification 重构
阶段 A8: S6 统计分析、图件生成与交互分析 statistics_and_charts
阶段 A9: Skills / Prompt / Agent State / Middleware 同步升级
阶段 A10: 前端交互契约、Artifacts 展示与端到端验收
```

---

## 阶段 A0：v1.0 现状对齐与文档/配置清理

**目标**：把当前代码、文档、配置中的 v1.0 内部迭代遗留表述统一，避免开发团队误解 v2.0 的起点。

### 需要处理的问题

1. `DEV_PLAN.md` 中早期 V1/V2 表述属于 v1.0 内部架构演进，不等同于本节新增的 DDProcessing v2.0。
2. 早期文档仍提到 Services 层和 `.py Skill`，但当前已实际收敛到 `SKILL.md + Tools + Operators + Repositories`。
3. 工具数量在不同文档中出现 36/39 等不一致，应以 `config.yaml` 实际注册为准。
4. `ConfirmationMiddleware` 已存在，但仅保护部分写工具，且 preview 工具尚未可靠写入 `state.pending_confirmation`。

### 涉及文件

| 文件 | 操作 |
|-----|------|
| `backend/app/ddprocessing/DEV_PLAN.md` | 标注 v1.0/v2.0 分界，补充本开发计划 |
| `backend/app/ddprocessing/DEERFLOW_DEV_GUIDE.md` | 若后续实现 v2.0，再同步新增 v2.0 最佳实践 |
| `backend/app/ddprocessing/SKILLS_TOOLS_MAPPING.md` | 后续新增 v2.0 工具后同步更新映射 |
| `config.yaml` | 新增工具注册时保持 `ddprocessing` group 一致 |

### 验收标准

- 文档中能清楚区分：v1.0 已实现能力、v1.0 内部重构记录、v2.0 新规划。
- 不再把 deer-flow Skill 描述为 `.py` 执行模块。
- 新增计划中的所有工具名、字段名与当前 v1.0 代码命名保持一致。

---

## 阶段 A1：数据集注册、行 ID、不可变版本与确认状态闭环

**目标**：在进入具体 S0-S6 业务阶段前，先补齐 v2.0 的工程地基：数据集注册、稳定行标识、版本化、确认状态、审计日志。

### A1.1 Schemas 扩展

**文件**：`backend/app/ddprocessing/schemas/common.py`

新增或扩展：

```python
DatasetRef
    dataset_id: str
    version: int
    source: str                 # fixture / upload / cleaned / patched / quarantined / lexicon_mapped
    parent_dataset_id: str | None
    row_count: int
    column_count: int
    created_at: datetime

DatasetVersionRef
    dataset_id: str
    version: int
    path: str
    reason: str
    parent_version: int | None

RowSelection
    dataset_id: str
    row_ids: list[str]
    reason: str | None

PendingConfirmation
    confirmation_id: str
    action_type: str             # apply_patch / quarantine_rows / update_lexicon / build_delivery 等
    preview_payload: dict
    created_at: datetime
    expires_at: datetime | None
```

### A1.2 Dataset Repository 重构

**文件**：`backend/app/ddprocessing/repositories/dataset_repository.py`

新增能力：

```python
def register_dataset(path: str, source: str, parent_dataset_id: str | None = None) -> DatasetRef
    # 注册上传/清洗后的标准宽表，返回 dataset_id
    # 如果缺少 row_id，则生成稳定 row_id

def ensure_row_ids(df: pd.DataFrame, dataset_id: str) -> pd.DataFrame
    # 生成 row_id，建议格式：{dataset_id}:{hole_id}:{from_depth}:{to_depth}:{sequence}
    # 同孔同深度重复时用 sequence 消歧

def save_dataset_snapshot(df: pd.DataFrame, dataset_id: str, reason: str, parent_version: int | None = None) -> DatasetVersionRef
    # 保存不可变快照，不覆盖旧版本

def load_dataset_version(dataset_id: str, version: int | None = None) -> pd.DataFrame
    # version=None 默认读取最新版本

def split_dataset_by_row_ids(dataset_id: str, row_ids: list[str], reason: str) -> dict
    # 返回 clean_dataset_ref + quarantine_dataset_ref + audit_log_id
```

### A1.3 Confirmation Repository / State 闭环（**v2.0 关键修复**）

#### 背景：v1.0 确认机制存在致命缺陷

当前 v1.0 代码中存在一个确认流程 bug，导致 `apply_quality_fix` **永远被拦截**：

1. `preview_quality_fix`（`tools/quality_check.py:105`）生成 `confirmation_id` 后，返回普通 `dict`：
   ```python
   return {"confirmation_id": cid, "issue_count": ..., ...}  # ← 只写入 ToolMessage.content
   ```
2. `ConfirmationMiddleware._validate_confirmation`（`middlewares/confirmation.py:44`）读取：
   ```python
   pending = request.state.get("pending_confirmation")  # ← 永远是 None
   ```
3. 结果：middleware 永远返回错误 ToolMessage "没有待确认的操作"，写操作永远被阻止。

**根因**：普通 `@tool` 返回 `dict` 只更新 `ToolMessage.content`，不写入 `AgentState` 自定义字段。写入 state 必须用 `Command(update={...})`（见框架能力边界 §4.1）。

#### 修复方案：confirmation_repository 作为唯一真相源

由于 deer-flow 的确认流程必然跨多个 run（见框架能力边界 §4.3），`confirmation_id` 不能只放在内存 state 中。必须落地到文件。

**新增文件**：`backend/app/ddprocessing/repositories/confirmation_repository.py`

```python
def save_confirmation(confirmation: PendingConfirmation) -> str
    # 写入 .deer-flow/ddprocessing/confirmations/{confirmation_id}.json

def load_confirmation(confirmation_id: str) -> PendingConfirmation
    # 从文件读取，校验未过期

def consume_confirmation(confirmation_id: str, action_type: str) -> PendingConfirmation
    # 校验存在、未过期、action_type 匹配，然后标记 consumed=True
    # 已消费的 confirmation 不可重复使用
```

#### 修复后的 preview 工具签名（Command 模式）

```python
from langgraph.types import Command
from langchain_core.messages import ToolMessage
from langchain.tools import InjectedToolCallId
from typing_extensions import Annotated

@tool
def preview_quality_fix(
    dataset_id: str | None = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    cid = str(uuid.uuid4())
    # 1. 落地到文件（跨 run 持久化）
    save_confirmation(PendingConfirmation(
        confirmation_id=cid,
        action_type="apply_quality_fix",
        preview_payload={...},
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    ))
    # 2. 同时写入 state（当前 run 内 Agent 可直接引用）
    return Command(update={
        "pending_confirmation": {"confirmation_id": cid, "action_type": "apply_quality_fix"},
        "messages": [ToolMessage(
            content=f"预览完成。确认 ID: {cid[:8]}...，请回复'确认修复'以执行。",
            tool_call_id=tool_call_id,
        )],
    })
```

#### ConfirmationMiddleware 升级

middleware 改为优先从 repository 校验：

1. 从 `request.tool_call.args` 提取 `confirmation_id`。
2. 调用 `load_confirmation(confirmation_id)` 从文件校验：存在性、未过期、`action_type` 匹配。
3. 校验通过 → 放行 handler。
4. handler 执行成功后 → `consume_confirmation()` 标记已消费，防止重复执行。
5. state 中的 `pending_confirmation` 降级为 Agent 上下文提示（非安全校验依据）。

### A1.4 全局工具契约（v2.0 所有工具必须遵守）

#### 返回类型规则

| 工具类型 | 返回类型 | 是否需要 InjectedToolCallId | 示例 |
|---------|---------|--------------------------|------|
| 只读查询（check_*、scan_*、calc_*） | `dict` | 否 | `check_depth_overlap`、`scan_unmapped_terms` |
| 写入 state 的预览（preview_*） | `Command` | **是** | `preview_quality_fix`、`preview_delivery_package` |
| 写操作（apply_*、register_*、build_*） | `Command` | **是** | `apply_approved_patch`、`build_delivery_package` |
| 图件/Artifact 生成（render_*） | `Command` | **是** | `render_3d_waterfall_plot` |

#### dataset_id 参数约定

DDProcessing 工具之间**不通过 Agent State 传递 dataset_id**。每个工具独立接收 `dataset_id: str | None = None` 参数：
- `None` → 自动使用最新注册的 dataset。
- 显式传入 → 使用指定 dataset。

此约定避免工具依赖 state 中可能存在也可能不存在的 `active_dataset_version` 字段（该字段仅作为 Agent 上下文提示，不是工具的数据来源）。

#### confirmation_id 参数约定

所有 write 工具接收 `confirmation_id: str` 作为必选参数。middleware 层从 repository 校验该 ID。工具实现层不再自行校验 confirmation。

#### Runtime 参数约定（获取 thread_id / outputs_path）

需要写入文件（artifact）或读取用户上传文件的 DDProcessing 工具，必须接受 `runtime: Runtime` 参数来获取 `thread_data`：

```python
from deerflow.tools.types import Runtime

@tool
def render_chart(
    dataset_id: str,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 获取 thread_id
    thread_id = runtime.context.get("thread_id") if runtime.context else None
    # 获取物理 outputs 路径（由 ThreadDataMiddleware 写入 state）
    thread_data = runtime.state.get("thread_data") or {}
    outputs_dir = Path(thread_data.get("outputs_path"))
    # 写入文件到 outputs 目录
    ...
```

> **注意**：`thread_data` 由 `ThreadDataMiddleware.before_agent()` 每轮对话前写入 state（以 middleware 钩子返回 `dict` 的方式，见 §4.1 机制 B）。因此在 DDProcessing 工具执行时 `runtime.state["thread_data"]` 已可用。

#### ToolRuntime 与 InjectedToolCallId 的配合使用

DDProcessing 工具如果既要**写 artifact 文件**（需要 `runtime` 获取 `outputs_path`），又要**写 state**（需要 `tool_call_id` 构造 ToolMessage），则需同时接受两个参数：

```python
@tool
def render_3d_waterfall_plot(
    dataset_id: str,
    depth_bin_size: float = 10.0,
    runtime: Runtime = None,                              # ← 获取 thread_data
    tool_call_id: Annotated[str, InjectedToolCallId] = "",  # ← 构造 ToolMessage
) -> Command:
    ...
```

两者并不互斥。`InjectedToolCallId` 只注入 `tool_call_id` 字符串；`Runtime` 提供完整的运行时上下文（`state`、`context`、`config`）。只在不需要访问 `thread_data`/`runtime.state` 时，才单独使用 `InjectedToolCallId`。

### 阶段 A1 测试

| 测试文件 | 测试项 |
|---------|-------|
| `tests/test_dataset_versioning.py` | 注册 dataset 后生成 dataset_id 和 row_id |
| | 同一 dataset 多次修复生成递增版本，旧版本不变 |
| | 根据 row_ids 隔离数据后 clean/quarantine 行数正确 |
| `tests/test_confirmation_repository.py` | confirmation 可保存、读取、消费 |
| | 错误 action_type 拒绝 |
| | consumed confirmation 不能重复使用 |
| `tests/test_confirmation_middleware.py` | preview 工具返回 Command 且正确写入 state + repository |
| | 所有 v2.0 写工具无 confirmation 时被拦截 |
| | middleware 优先从 repository 校验，state 仅作提示 |

---

## 阶段 A2：S0 数据接入与结构确认（data_ingestion）

**目标**：把 Agent 的职责限定为“清洗策略确认中介”，后端负责文件扫描、字段映射、宽表生成，Agent 只校验和提交用户确认后的控制元数据。

### 拆分思路

- 后端完成原始 Excel/CSV 的物理扫描、字段候选推荐、标准宽表生成。
- 前端展示字段映射、核心字段缺失、默认清洗参数，用户确认后交给 Agent 调用 Tool 注册清洗策略。
- Agent 不直接读取原始多表 Excel，不做字段猜测，不写打宽表算法。

### Tool: `confirm_cleaning_strategy_tool`

**文件**：新增 `backend/app/ddprocessing/tools/data_ingestion.py`

职责：

```python
@tool
def confirm_cleaning_strategy_tool(
    dataset_id: str,
    cleaning_config: dict,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 1. validate_cleaning_config_schema(cleaning_config)
    # 2. 保存 cleaning_profile.json 到 results/configs
    # 3. 若后端已经生成 cleaned wide table，则 register_dataset(..., source="cleaned")
    # 4. 返回 DatasetRef + cleaning_profile_id + 字段映射摘要
```

### Operators / Utils

**建议文件**：

| 文件 | 函数 |
|-----|------|
| `utils/validators.py` | `validate_cleaning_config_schema(config)` |
| `schemas/profile.py` 或新增 `schemas/ingestion.py` | `CleaningProfile`, `FieldBinding`, `CleaningDefaults` |
| `repositories/result_repository.py` | `save_cleaning_profile(profile)` |

### 清洗配置 Schema 要求

必须包含：

- `hole_id`
- `from_depth`
- `to_depth`
- `sample_length` 或允许由 `to_depth - from_depth` 计算
- `au_grade`
- 至少一个岩性/描述文本字段
- 坐标字段如缺失，需要明确标记空间分析受限

### 阶段 A2 测试

| 测试项 | 预期 |
|-------|------|
| `test_confirm_cleaning_strategy_requires_core_fields` | 缺 `hole_id/from_depth/to_depth` 时拒绝 |
| `test_confirm_cleaning_strategy_saves_profile` | 生成 cleaning_profile_id |
| `test_confirm_cleaning_strategy_registers_dataset` | 返回 DatasetRef |
| `test_agent_does_not_parse_raw_excel` | Tool 不直接读取原始多表 Excel |

---

## 阶段 A3：S1 钻孔专业质控（drillhole_qc）

**目标**：在 v1.0 八类质控基础上，统一相邻区间差分算子、补充坐标缺失/离群、角度字段一致性，并保持每个 Tool 职责单一。

### v1.0 可复用能力

当前已存在工具：

- `check_sample_length`
- `check_depth_overlap`
- `check_depth_gap`
- `check_invalid_depth_order`
- `check_core_gt_sample`
- `check_coord_anomaly`
- `check_angle_out_of_range`
- `check_length_inconsistency`

### A3.1 Operators 重构

**文件**：`backend/app/ddprocessing/operators/quality_rules.py`

新增/调整：

```python
def assert_from_less_than_to(df: pd.DataFrame) -> list[QualityIssue]
    # from_depth < to_depth，否则 fatal

def calc_adjacent_interval_delta(df: pd.DataFrame) -> pd.DataFrame
    # 按 hole_id + from_depth 排序
    # next_from = from_depth.shift(-1) within same hole
    # adjacent_delta = to_depth - next_from
    # adjacent_delta > 0 表示 overlap
    # adjacent_delta < 0 表示 gap

def detect_depth_overlap_from_delta(delta_df: pd.DataFrame, tolerance_m: float) -> list[QualityIssue]

def detect_depth_gap_from_delta(delta_df: pd.DataFrame, tolerance_m: float) -> list[QualityIssue]

def detect_collar_coordinate_nulls(df: pd.DataFrame) -> list[QualityIssue]
    # 按 hole_id 去重后检测 x/y/z 缺失

def detect_collar_coordinate_zscore_outliers(df: pd.DataFrame, z_threshold: float = 3.0) -> list[QualityIssue]
    # 按孔级坐标计算 z-score 离群

def detect_survey_angle_ranges(df: pd.DataFrame) -> list[QualityIssue]
    # 当前字段 x_angle: [0, 180]
    # z_angle 如有业务范围要求，必须显式配置
```

### A3.2 Tools 调整

**文件**：`backend/app/ddprocessing/tools/quality_check.py`

保留现有工具名，内部重构为调用新算子，避免破坏 Skills 和 config。新增可选工具：

```python
check_collar_coordinate_nulls_tool
check_collar_coordinate_outliers_tool
check_survey_angles_tool
run_drillhole_qc_summary_tool
```

`run_drillhole_qc_summary_tool` 只做汇总快捷入口，不替代单项检查工具。

### A3.3 QC 分级规则

| QC | Tool | 默认等级 | 自动修复 |
|----|------|---------|----------|
| QC1 深度逆序 | `check_invalid_depth_order` | fatal | 否 |
| QC2 样长偏差 | `check_sample_length` | low/medium | low 可修 |
| QC3 深度重叠 | `check_depth_overlap` | low/medium/high | low 可修 |
| QC4 深度间隙 | `check_depth_gap` | low/medium | low 可修 |
| QC5 岩心长超样长 | `check_core_gt_sample` | high | 否 |
| QC6 坐标缺失/离群 | `check_coord_anomaly` 或新增工具 | high | 否 |
| QC7 测斜角异常 | `check_angle_out_of_range` / `check_survey_angles_tool` | high | 否 |
| QC8 孔长一致性 | `check_length_inconsistency` | medium | 否 |

### 阶段 A3 测试

| 测试项 | 预期 |
|-------|------|
| `test_adjacent_delta_overlap_positive` | overlap 行 delta > 0 |
| `test_adjacent_delta_gap_negative` | gap 行 delta < 0 |
| `test_overlap_and_gap_share_delta_operator` | 两类检测复用同一 delta 结果 |
| `test_coordinate_null_report_once_per_hole` | 坐标缺失按孔报一次 |
| `test_coordinate_zscore_outlier` | 离群孔被标记 high |
| `test_survey_x_angle_range_uses_0_180` | `x_angle` 使用当前字段范围 |

---

## 阶段 A4：S2 质控修复与多路线交互（qc_repair_freeze）

**目标**：把 v1.0 的低风险自动修复扩展为三条明确路线：修改重传、隔离继续、确认修复，并保证不可变版本和审计日志。

### 拆分思路

- 原始数据不被原地修改。
- 用户选择不同路线时，对应不同 Tool 和底层算子，不用一个巨型工具包揽全部逻辑。
- 所有路线都必须生成审计结果，后续 delivery 能解释数据如何变化。

### A4.1 Tool: `preview_low_risk_patch_tool`

**文件**：`backend/app/ddprocessing/tools/qc_repair.py`

```python
@tool
def preview_low_risk_patch_tool(
    dataset_id: str,
    issue_ids: list[str] | None = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 1. 加载最近一次 quality report
    # 2. 筛选 low 且 machine_fixable 的 issue
    # 3. generate_json_diff(before, proposed_after)
    # 4. save_confirmation(action_type="apply_patch")
    # 5. 返回 confirmation_id + patch preview + affected row_ids
```

### A4.2 Tool: `apply_approved_patch_tool`

```python
@tool
def apply_approved_patch_tool(
    dataset_id: str,
    confirmation_id: str,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 1. consume_confirmation(action_type="apply_patch")
    # 2. df.copy(deep=True)
    # 3. patch_dataframe
    # 4. save_dataset_snapshot(source="patched")
    # 5. save_repair_log
    # 6. 返回新 DatasetRef
```

### A4.3 Tool: `quarantine_selected_rows_tool`

```python
@tool
def quarantine_selected_rows_tool(
    dataset_id: str,
    row_ids: list[str],
    confirmation_id: str,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 1. 用户在前端勾选异常 row_ids（以自然语言传递给 Agent）
    # 2. consume_confirmation(action_type="quarantine_rows")
    # 3. split_dataset_by_row_ids
    # 4. clean dataset 回流主线，quarantine dataset 保存为隔离表
    # 5. 返回 clean_dataset_id + quarantine_dataset_id + quarantine_log_id
```

### A4.4 Tool: `trigger_reupload_pipeline_tool`

```python
@tool
def trigger_reupload_pipeline_tool(dataset_id: str, reason: str) -> dict:
    # 1. 标记当前 dataset abandoned/replaced_pending
    # 2. 返回前端重新上传提示所需结构
    # 3. 不删除旧数据，只记录用户选择了修改重传路线
```

### A4.5 Operators

**文件**：`backend/app/ddprocessing/operators/repair.py`

新增：

```python
def generate_json_diff(before: pd.DataFrame, proposed_after: pd.DataFrame, row_ids: list[str]) -> list[dict]

def patch_dataframe(df: pd.DataFrame, patch_actions: list[RepairAction]) -> pd.DataFrame

def split_df_by_user_selection(df: pd.DataFrame, row_ids: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]
```

### 阶段 A4 测试

| 测试项 | 预期 |
|-------|------|
| `test_preview_patch_generates_confirmation` | preview 返回 confirmation_id |
| `test_apply_patch_deepcopy_keeps_original_version` | 原版本不变，新版本有修复 |
| `test_quarantine_selected_rows_counts` | clean + quarantine 行数等于原始行数 |
| `test_quarantine_requires_row_id` | 无效 row_id 拒绝 |
| `test_reupload_does_not_delete_dataset` | 修改重传不删除旧 dataset |

---

## 阶段 A5：S3 成矿特征提取与知识字典演进（mineral_feature_extraction）

**目标**：让 Agent 能发现地质描述中的未登记术语，向专家推荐映射，确认后更新本地词典并规范化文本，减少“野词”污染后续特征识别。

### 拆分思路

- Agent 不逐行阅读大表文本。
- Operator 负责抽取唯一文本 token、做词典差集、计算相似度、执行替换。
- Agent 负责把推荐结果解释给用户，并在用户确认后调用更新工具。

### A5.1 词典 Repository

**建议新增文件**：`backend/app/ddprocessing/repositories/lexicon_repository.py`

```python
def load_lexicon(domain: str) -> dict[str, str]
    # domain: lithology / alteration / mineral / structure

def append_lexicon_mapping(domain: str, source_term: str, target_term: str, confirmed_by: str | None = None) -> str
    # 写入 JSON，并生成 lexicon_change_id

def save_lexicon_change_log(change: dict) -> str
```

词典文件建议：

```text
backend/app/ddprocessing/config/lexicons/
├── lithology.json
├── alteration.json
├── mineral.json
└── structure.json
```

### A5.2 Operators

**建议新增文件**：`backend/app/ddprocessing/operators/text_features.py`

```python
def extract_unique_text_tokens(df: pd.DataFrame, text_cols: list[str]) -> set[str]

def filter_existing_lexicon(tokens: set[str], lexicon: dict[str, str]) -> set[str]

def calc_semantic_similarity(term: str, candidates: list[str]) -> list[tuple[str, float]]
    # v2.0 第一阶段可用编辑距离/拼音/字符相似度；向量相似度作为增强项

def execute_lexicon_mapping(df: pd.DataFrame, text_cols: list[str], lexicon: dict[str, str]) -> pd.DataFrame
    # 对句子级文本做 substring/token replacement，不只做整格 .replace

def filter_negation_words(tokens: list[str], keyword: str, window: int = 3) -> bool
    # keyword 前 window 个词存在 未见/无/不含/未发现 时，判为否定

def extract_indicator_keywords(df: pd.DataFrame, keyword_config: dict) -> pd.DataFrame
    # 生成 indicator columns，如 has_pyrite / has_arsenopyrite / has_silicification
```

### A5.3 Tools

**文件**：新增 `backend/app/ddprocessing/tools/feature_lexicon.py`

```python
# 只读查询 → 返回 dict
scan_unmapped_terms_tool(dataset_id: str, domains: list[str] | None = None) -> dict
suggest_geo_mapping_tool(unmapped_terms: list[str], domain: str) -> dict
extract_indicator_keywords_tool(dataset_id: str) -> dict

# 写 state 的预览 → 返回 Command
preview_lexicon_update_tool(domain: str, mappings: dict[str, str], tool_call_id: Annotated[str, InjectedToolCallId] = "") -> Command

# 写操作 → 返回 Command
update_knowledge_lexicon_tool(domain: str, mappings: dict[str, str], confirmation_id: str, tool_call_id: Annotated[str, InjectedToolCallId] = "") -> Command
execute_lexicon_mapping_tool(dataset_id: str, domains: list[str], confirmation_id: str, tool_call_id: Annotated[str, InjectedToolCallId] = "") -> Command
```

### A5.4 注意事项

- `update_knowledge_lexicon_tool` 是写操作，必须纳入 `ConfirmationMiddleware`。
- `execute_lexicon_mapping_tool` 会生成新 dataset version，不能覆盖原版本。
- 否定词过滤必须进入测试，避免“未见黄铁矿”被误判为黄铁矿命中。
- 如果引入 `jieba`，需要在依赖和领域词典中显式配置；没有领域词典时应允许 fallback 到 substring 匹配。

### 阶段 A5 测试

| 测试项 | 预期 |
|-------|------|
| `test_scan_unmapped_terms_returns_unknown_terms` | 能识别未登记词 |
| `test_suggest_geo_mapping_similarity_sorted` | 推荐按相似度排序 |
| `test_update_lexicon_requires_confirmation` | 无确认 ID 拒绝写词典 |
| `test_execute_mapping_creates_new_dataset_version` | 映射后生成新版本 |
| `test_negation_filter_blocks_false_positive` | “未见黄铁矿”不标记命中 |

---

## 阶段 A6：S4 高低品位对比与特征强度分析（grade_contrast_analysis）

**目标**：以用户自定义品位阈值为边界，比较不同地质特征在高/低品位样本中的出现频率和富集比，形成可解释找矿标志。

### A6.1 Operators

**文件**：`backend/app/ddprocessing/operators/feature_scoring.py` 或新增 `grade_contrast.py`

```python
def cut_numeric_bins(df: pd.DataFrame, field: str, bins: list[float], labels: list[str]) -> pd.DataFrame
    # 默认 field="au_grade_numeric"

def calc_group_hit_rate(df: pd.DataFrame, group_col: str, feature_col: str) -> pd.DataFrame
    # 每组 feature_col == 1 的比例 + 样本量

def divide_with_zero_protect(numerator: float, denominator: float) -> float | None
    # denominator=0 返回 None，并在结果中说明不可计算

def calc_feature_enrichment_ratio(df: pd.DataFrame, group_col: str, feature_cols: list[str], base_group: str, target_group: str) -> list[dict]
```

### A6.2 Tools

**文件**：新增 `backend/app/ddprocessing/tools/grade_contrast.py`

```python
split_samples_by_threshold_tool(dataset_id: str, thresholds: list[float] | None = None) -> dict
calc_feature_enrichment_ratio_tool(dataset_id: str, feature_cols: list[str], thresholds: list[float] | None = None) -> dict
```

默认分箱：

```python
bins = [0, 0.1, 0.5, float("inf")]
labels = ["background", "low_anomaly", "high_anomaly"]
```

### 输出要求

每个富集比结果必须包含：

- `feature_name`
- `target_group`
- `base_group`
- `target_hit_rate`
- `base_hit_rate`
- `enrichment_ratio`
- `target_sample_count`
- `base_sample_count`
- `interpretation`

### 阶段 A6 测试

| 测试项 | 预期 |
|-------|------|
| `test_split_samples_default_bins` | 默认三档分箱存在 |
| `test_hit_rate_contains_sample_count` | 命中率结果包含样本量 |
| `test_divide_zero_protect` | 分母为 0 不报错 |
| `test_enrichment_ratio_json_serializable` | 输出可 JSON 序列化 |

---

## 阶段 A7：S5 矿化段识别与评分重构（mineralization_identification）

**目标**：将 v1.0 的矿化识别从“品位筛选 + 单行夹石穿越 + 证据数量评分”升级为“边界过滤 → 连续聚类 → 累计夹石控制 → 品位厚度加权 → 多证据线性评分 → 质控惩罚降级”。

### v1.0 可复用能力

当前 `operators/mineral_rules.py` 已有：

- `identify_by_grade`
- `merge_continuous_intervals`
- `apply_lithology_weight`
- `apply_alteration_weight`
- `apply_description_weight`
- `score_confidence`
- `classify_interval_type`
- `downgrade_for_quality_issues`

### A7.1 Operators 重构

**文件**：`backend/app/ddprocessing/operators/mineral_rules.py`

新增/替换：

```python
def cluster_continuous_segments(df: pd.DataFrame, candidate_col: str = "is_candidate") -> list[dict]
    # 同一 hole_id 内按深度扫描，先形成空间连续簇

def exclude_waste_by_limit(cluster: dict, max_cumulative_waste_m: float) -> list[dict]
    # 累计夹石厚度超过阈值时断开，而不是仅判断单个非候选行

def calc_grade_thickness(interval: dict, df: pd.DataFrame) -> dict
    # 计算 thickness、max_au、avg_au、grade_thickness = Σ(Au * length)

def linear_weighted_sum(evidence_matrix: dict, weights: dict) -> float
    # 岩性、蚀变、矿物、构造、品位厚度等证据线性加权

def deduct_score_by_penalty(score: float, quality_issues: list[QualityIssue], interval: dict, penalty_config: dict) -> tuple[float, list[str]]
    # Medium/High/Fatal 未处理问题导致扣分或强制 review_required

def build_mineralization_score_explanation(interval: dict) -> dict
    # 输出每个分项得分、扣分原因、最终置信等级
```

### A7.2 Tools

**文件**：`backend/app/ddprocessing/tools/mineralization.py`

保留现有工具，同时新增或调整：

```python
merge_adjacent_intervals_tool(dataset_id: str, au_threshold: float = 0.5, max_cumulative_waste_m: float = 2.0) -> dict
score_mineralization_confidence_tool(dataset_id: str, interval_refs: list[dict] | None = None, rule_id: str = "default") -> dict
run_mineralization_v2_tool(dataset_id: str, rule_id: str = "default") -> dict
```

### A7.3 评分配置

**文件**：`backend/app/ddprocessing/config/rules/mineralization_v2.yaml`

```yaml
rule_id: mineralization_v2_default
au_threshold: 0.5
max_cumulative_waste_m: 2.0
weights:
  grade_thickness: 0.35
  lithology: 0.25
  alteration: 0.20
  mineral_keywords: 0.15
  structure: 0.05
quality_penalty:
  medium: 0.15
  high: 0.35
  fatal: force_review
confidence_thresholds:
  high: 0.75
  medium: 0.45
  low: 0.20
```

### A7.4 输出硬约束

- 仍只能输出：`suspected_mineralization`、`suspected_anomaly`、`key_review`。
- 任何质量未确认且影响该区间的问题，必须写入 `review_reason`。
- 输出必须包含评分解释，不允许只给一个黑箱分数。

### 阶段 A7 测试

| 测试项 | 预期 |
|-------|------|
| `test_cumulative_waste_breaks_interval` | 累计夹石超阈值后断开 |
| `test_grade_thickness_weighted_average` | 品位厚度计算正确 |
| `test_linear_score_contains_components` | 输出每个证据分项 |
| `test_quality_high_forces_review_or_penalty` | high 质控问题导致降级 |
| `test_no_confirmed_orebody_v2` | v2 输出不含确定性矿体词 |

---

## 阶段 A8：S6 统计分析、图件生成与交互分析（statistics_and_charts）

**目标**：用一个通用聚合工具替代 v1.0 多个零碎分组工具，并新增后端 Plotly 图件 artifact 输出能力。

### A8.1 通用聚合 Operator

**文件**：`backend/app/ddprocessing/operators/aggregation.py`

```python
ALLOWED_GROUPBY_COLUMNS = {"hole_id", "lithology", "lith_lithology", "formation_code", "formation_name", "exploration_id", "grade_bin"}
ALLOWED_AGG_FUNCS = {"count", "sum", "mean", "max", "min", "weighted_mean", "hit_rate"}

def execute_groupby_aggregation(df: pd.DataFrame, groupby_cols: list[str], agg_spec: dict) -> pd.DataFrame
    # 校验 groupby_cols 白名单
    # 校验 agg_spec 函数白名单
    # 支持 weighted_mean 需要 value_col + weight_col
```

### A8.2 Tool: `aggregate_geological_data_tool`

**文件**：`backend/app/ddprocessing/tools/statistics.py`

```python
@tool
def aggregate_geological_data_tool(dataset_id: str, groupby_cols: list[str], agg_spec: dict, filters: dict | None = None) -> dict:
    # 1. 加载 dataset
    # 2. normalize au_grade_numeric
    # 3. apply filters（字段白名单 + 操作符白名单）
    # 4. execute_groupby_aggregation
    # 5. 保存 statistics result
    # 6. 返回表格 + result_id
```

### A8.3 3D 瀑布图 Artifact

**建议新增文件**：`backend/app/ddprocessing/operators/charting.py`

```python
def build_depth_lithology_frequency_matrix(df: pd.DataFrame, depth_bin_size: float = 10.0) -> dict
    # 深度区间 × 岩性编码 × 频数

def generate_3d_mesh_waterfall(matrix: dict) -> dict
    # 返回 Plotly figure JSON（dict），不直接写文件
```

**Tool**（使用 `runtime.state["thread_data"]` 获取 outputs 物理路径，见 §4.4）：

```python
from deerflow.tools.types import Runtime

@tool
def render_3d_waterfall_plot(
    dataset_id: str,
    depth_bin_size: float = 10.0,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 1. 生成 Plotly figure JSON
    fig_json = generate_3d_mesh_waterfall(matrix)
    # 2. 从 thread_data 获取物理 outputs 路径，写入文件
    thread_data = runtime.state.get("thread_data") or {}
    outputs_dir = Path(thread_data.get("outputs_path"))
    physical_path = outputs_dir / "waterfall_3d.json"
    with open(physical_path, "w") as f:
        json.dump(fig_json, f)
    # 3. 通过 artifacts reducer 使前端可见
    return Command(update={
        "artifacts": ["/mnt/user-data/outputs/waterfall_3d.json"],
        "messages": [ToolMessage(content="3D 瀑布图已生成。", tool_call_id=tool_call_id)],
    })
```

> **注意**：artifact 必须写入 `/mnt/user-data/outputs/`，前端只能通过 Gateway artifacts 路由访问此目录。DDProcessing 工具通过 `runtime.state["thread_data"]["outputs_path"]` 获取物理路径，**不能**使用 `sandbox.translate_path()`（DDProcessing 工具不是 sandbox 工具，无 sandbox 对象）。

### A8.4 其他图件

可逐步新增：

- `render_alteration_pie_chart_tool`
- `render_grade_histogram_tool`
- `render_feature_enrichment_bar_tool`

### 安全和前端约束

- 后端只生成 Plotly JSON 或受控 HTML artifact，不让 Agent 拼接任意 HTML/JS。
- artifact 通过现有 Gateway artifacts 路由提供下载或展示。
- 图件参数必须保存，delivery 阶段能复现图件来源。

### 阶段 A8 测试

| 测试项 | 预期 |
|-------|------|
| `test_aggregate_rejects_unknown_groupby_col` | 非白名单列拒绝 |
| `test_aggregate_rejects_unknown_agg_func` | 非白名单聚合拒绝 |
| `test_weighted_mean_grade_by_hole` | 按孔加权平均品位正确 |
| `test_waterfall_matrix_dimensions` | 深度 × 岩性矩阵维度正确 |
| `test_plot_artifact_saved` | 生成 artifact_id |

---

## 阶段 A9：Skills / Prompt / Agent State / Middleware 同步升级

**目标**：让 Agent 知道 v2.0 新工具如何组合，避免工具增多后调用混乱。

### A9.1 State 扩展

**文件**：`backend/app/ddprocessing/agents/mineral_agent/state.py`

**设计原则**：DDProcessing 工具不通过 Agent State 获取 `dataset_id`（见 A1.4 全局工具契约）。State 中的字段仅作为 Agent 的**上下文提示**，帮助 LLM 在跨 turn 对话中了解"当前进度"，而非工具的数据来源。

新增字段（全部 `NotRequired`，工具不依赖这些字段做决策）：

```python
# ── 上下文提示字段（Agent 跨 turn 记忆，非工具数据源） ──
active_dataset_id: str | None           # 当前会话正在操作的数据集 ID（提示用）
active_dataset_version: int | None      # 当前数据集的版本号（提示用）
cleaning_profile_id: str | None         # 最近一次清洗配置 ID
quarantine_dataset_id: str | None       # 隔离数据集 ID（如有）
lexicon_change_ids: list[str]           # 最近词典变更批次 ID 列表
grade_contrast_result_id: str | None    # 最近一次品位对比结果 ID
mineralization_v2_result_id: str | None # 最近一次矿化识别结果 ID
```

> **注意**：
> - 这些字段由 `Command(update={...})` 在工具返回时附带写入（伴随 ToolMessage），Agent 在后续 turn 中读取它们来了解进度。但工具**绝不**从 state 中读取 `active_dataset_id` 来确定操作目标——工具始终从自己的 `dataset_id` 参数获取。
> - **不新增 `chart_artifact_ids` 字段**。图件 artifact 直接复用继承自 `ThreadState` 的 `artifacts: Annotated[list[str], merge_artifacts]` 字段，该字段已有 merge reducer，多次写入自动去重合并，无需额外字段。

### A9.2 ConfirmationMiddleware 重构（repository-backed）

**文件**：`backend/app/ddprocessing/agents/mineral_agent/middlewares/confirmation.py`

v1.0 的 `_validate_confirmation` 从 `request.state.get("pending_confirmation")` 读取确认信息，但因 preview 工具未正确写入 state 而永远为空。v2.0 改为从 `confirmation_repository` 文件校验，消除对 state 的依赖。

**写操作保护清单扩展为**：

```python
_CONFIRMATION_REQUIRED_TOOLS = {
    # v1.0 原有
    "apply_quality_fix",
    "build_delivery_package",
    # v2.0 新增
    "apply_approved_patch_tool",
    "quarantine_selected_rows_tool",
    "update_knowledge_lexicon_tool",
    "execute_lexicon_mapping_tool",
    # 图件生成会写 artifact 文件，需确认（可选；也可只在 build delivery 时确认）
    # "render_3d_waterfall_plot_tool",
}
```

**middleware 校验流程重构**：

```python
def _validate_confirmation(self, request: ToolCallRequest) -> ToolMessage | None:
    tool_name = request.tool_call.get("name", "")
    if tool_name not in _CONFIRMATION_REQUIRED_TOOLS:
        return None

    args = request.tool_call.get("args", {})
    given_id = args.get("confirmation_id", "")

    if not given_id:
        return ToolMessage(
            content=f"缺少 confirmation_id 参数。请先调用 preview_* 工具获取确认 ID。",
            tool_call_id=request.tool_call.get("id", ""),
            name=tool_name,
        )

    # 从 repository 文件校验（不再读 state）
    try:
        pending = load_confirmation(given_id)
    except FileNotFoundError:
        return ToolMessage(
            content=f"confirmation_id {given_id[:8]}... 不存在或已过期。请重新调用 preview_* 工具。",
            tool_call_id=request.tool_call.get("id", ""),
            name=tool_name,
        )

    if pending.action_type != tool_name:
        return ToolMessage(
            content=f"confirmation_id 的 action_type 为 {pending.action_type}，但当前工具为 {tool_name}，类型不匹配。",
            tool_call_id=request.tool_call.get("id", ""),
            name=tool_name,
        )

    if pending.consumed:
        return ToolMessage(
            content=f"confirmation_id {given_id[:8]}... 已被使用，不可重复执行。",
            tool_call_id=request.tool_call.get("id", ""),
            name=tool_name,
        )

    return None  # 校验通过
```

**`consume_confirmation()` 调用时机**：必须在**工具内部**（`apply_*` 函数体）先调用 `consume_confirmation()` 再执行实际操作，而非在 middleware handler 返回后调用。

原因：middleware 中 `result = handler(request)` 返回后、LangGraph 提交 state 前存在事务窗口——如果进程在此窗口崩溃，confirmation 未被消费但操作已完成，可能被重放。

```python
@tool
def apply_approved_patch_tool(
    dataset_id: str,
    confirmation_id: str,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 1. 先消费 confirmation（防止重放）
    pending = consume_confirmation(confirmation_id, action_type="apply_approved_patch_tool")
    # 2. 再执行实际操作
    df = load_dataset(dataset_id)
    patched = patch_dataframe(df, pending.preview_payload)
    new_version = save_dataset_snapshot(patched, dataset_id, reason="apply_patch")
    # 3. 返回结果
    return Command(update={
        "active_dataset_version": new_version,
        "messages": [ToolMessage(content=f"修复完成，新版本: v{new_version}", tool_call_id=tool_call_id)],
    })
```

middleware 层**只做校验**（存在性、未过期、action_type 匹配），**不做消费**。

### A9.3 Skills 调整

在 `skills/custom/ddprocessing/` 下新增或调整：

```text
skills/custom/ddprocessing/
├── data-ingestion/SKILL.md              # 新增 S0
├── drillhole-qc/SKILL.md                # 可由 quality-check 升级/改名
├── qc-repair-freeze/SKILL.md            # 新增 S2 三路线交互
├── mineral-feature-extraction/SKILL.md  # 新增 S3 词典演进
├── grade-contrast-analysis/SKILL.md     # 新增 S4
├── mineralization-identification/SKILL.md # 升级原 mineralization
└── statistics-and-charts/SKILL.md       # 升级原 statistics
```

每个 SKILL.md 必须写清楚：

- 什么时候触发该 Skill。
- 允许调用哪些 Tools。
- 哪些节点必须先 preview 再 apply。
- 输出给用户的中文格式。
- 哪些结论禁止输出。

### A9.4 Prompt 更新

**文件**：`backend/app/ddprocessing/agents/mineral_agent/prompt.py`

新增 v2.0 工作流提示：

```text
S0 数据接入与结构确认
S1 钻孔专业质控
S2 质控修复与多路线交互
S3 成矿特征提取与知识字典演进
S4 高低品位对比与特征强度分析
S5 矿化段识别与评分
S6 统计分析、图件生成与交互分析
```

同时强调：

- 不解析原始 Excel。
- 不修改原始 dataset。
- 不输出确定性矿体/储量结论。
- 用户没确认时，不调用写操作。
- 当工具结果含 `review_required` 时，优先提示复核原因。

### 阶段 A9 测试

| 测试项 | 预期 |
|-------|------|
| `test_state_has_v2_fields` | v2.0 state 字段存在 |
| `test_confirmation_middleware_blocks_v2_write_tools` | v2 写工具无确认被拦截 |
| `test_skills_are_markdown_not_python` | v2 Skills 均为 SKILL.md |
| `test_prompt_contains_v2_workflow` | prompt 包含 S0-S6 |

---

## 阶段 A10：前端交互契约、Artifacts 展示与端到端验收

**目标**：在 deer-flow 框架的 `messages`-only 输入约束下，设计可落地的用户交互方式。

### A10.1 前端交互方式：对话驱动 + 可选 UI 辅助

deer-flow 框架中 Agent 的唯一输入是 `{"messages": [...]}`（见框架能力边界 §4.2），不存在结构化的 `command`/`checkpoint_id` 输入通道。因此 v2.0 的交互模式为：

**所有用户选择通过自然语言消息传递给 Agent**。前端可以（也应该）提供 UI 辅助用户组织这些消息，但最终传给 Agent 的始终是 message text。

| 阶段 | 用户操作 | 前端 UI 辅助（可选） | Agent 收到的消息示例 |
|-----|---------|-------------------|-------------------|
| S0 | 确认清洗策略 | 展示字段映射摘要 + 确认按钮 | "确认清洗策略，hole_id=钻孔编号, from_depth=深度起, to_depth=深度止, au_grade=Au品位" |
| S2 | 选择修复路线 | 展示 QC 报告 + 路线选择按钮 | "对 issue Q001 和 Q003 执行低风险自动修复" 或 "将 ZKTEST005 的第 3-5 行隔离" |
| S3 | 确认词典映射 | 展示未映射词列表 + 映射建议 | "确认映射：将'花岗斑岩'→'granite_porphyry', '蚀变安山岩'→'altered_andesite'" |
| S4 | 调整分析阈值 | 阈值滑块 + 字段选择器 | "品位阈值设为 1.0 g/t，分箱大小 10m" |
| S6 | 选择图表参数 | 参数表单 + chart 预览 | "生成深度分箱 20m 的 3D 瀑布图" |

**前端实现建议**：
- 在 ToolMessage 的 content 中返回结构化 JSON（含 `review_required`、`options`、`affected_row_ids` 等字段），前端解析后渲染为表格/按钮/勾选框。
- 用户点击按钮时，前端将选择拼接为自然语言文本，追加到 messages 列表发送。
- 前端**不**通过 `command` 字段或自定义 HTTP header 传递结构化指令——Agent 只理解 messages。

### A10.2 Artifact 输出规范

所有 artifact 必须写入 `/mnt/user-data/outputs/` 目录（sandbox 虚拟路径），然后通过 `present_files` 工具使其对前端可见。

**文件类型与格式**：

| 内容类型 | 格式 | MIME | 展示方式 |
|---------|------|------|---------|
| 数据表 | CSV | `text/csv` | 下载 |
| 报告 | Markdown | `text/markdown` | 内联渲染 |
| 图件（可交互） | Plotly JSON | `application/json` | 前端 Plotly.js 渲染 |
| 图件（静态） | PNG | `image/png` | 内联展示 |
| 成果包 | ZIP | `application/zip` | 下载 |

**安全约束**：`text/html`、`application/xhtml+xml`、`image/svg+xml` 被 Gateway artifacts 路由**强制下载**（XSS 防护）。v2.0 不生成 HTML artifact，改用 Plotly JSON 由前端渲染，或用 PNG 替代。

**工具实现模式**（参照 `present_file_tool.py` 的路径解析方式）：

```python
from deerflow.tools.types import Runtime

@tool
def render_3d_waterfall_plot(
    dataset_id: str,
    depth_bin_size: float = 10.0,
    runtime: Runtime = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = "",
) -> Command:
    # 1. 生成 Plotly figure JSON
    fig_json = generate_3d_mesh_waterfall(matrix)
    # 2. 从 thread_data 获取物理 outputs 路径，写入文件
    thread_data = runtime.state.get("thread_data") or {}
    outputs_dir = Path(thread_data.get("outputs_path"))
    physical_path = outputs_dir / "waterfall_3d.json"
    with open(physical_path, "w") as f:
        json.dump(fig_json, f)
    # 3. 通过 artifacts reducer 使前端可见（merge_artifacts 自动去重）
    return Command(update={
        "artifacts": ["/mnt/user-data/outputs/waterfall_3d.json"],
        "messages": [ToolMessage(
            content="3D 瀑布图已生成。",
            tool_call_id=tool_call_id,
        )],
    })
```

> **注意**：DDProcessing 工具是普通 `@tool`（非 sandbox 工具），不能使用 `sandbox.translate_path()`（sandbox 对象不存在于工具上下文）。必须通过 `runtime.state["thread_data"]["outputs_path"]` 获取物理路径，见 §4.4。

### A10.3 端到端验收流程

使用 `backend/app/ddprocessing/tests/fixtures/merged_test_data.csv` 或上传宽表跑通：

```text
1. confirm_cleaning_strategy_tool
2. run_drillhole_qc_summary_tool + 单项 QC 工具抽查
3. preview_low_risk_patch_tool
4. apply_approved_patch_tool 或 quarantine_selected_rows_tool
5. scan_unmapped_terms_tool
6. update_knowledge_lexicon_tool + execute_lexicon_mapping_tool
7. extract_indicator_keywords_tool
8. split_samples_by_threshold_tool
9. calc_feature_enrichment_ratio_tool
10. run_mineralization_v2_tool
11. aggregate_geological_data_tool
12. render_3d_waterfall_plot_tool
13. validate_delivery_readiness
14. preview_delivery_package
15. build_delivery_package
```

### A10.4 验收标准

- 原始 dataset 版本始终可读取，未被覆盖。
- 每一次修复/隔离/词典映射都生成新版本或审计日志。
- 所有写操作无 confirmation 时被拒绝。
- 所有矿化结论均为疑似/异常/重点复核，不出现确定性矿体或储量表述。
- 统计聚合拒绝非白名单字段和函数。
- Delivery 包中包含：当前宽表、质控报告、修复/隔离日志、词典变更日志、矿化段清单、统计结果、图件 artifact、规则配置快照。
- **跨 run 确认流程**：preview 在 run 1 生成的 confirmation_id 能在 run 2 被 middleware 成功校验，且 confirmation 消费后不可重复使用（`test_confirmation_survives_across_runs`）。

---

## v2.0 新增/调整文件清单

### 后端业务代码

```text
backend/app/ddprocessing/
├── schemas/
│   ├── common.py                  # 扩展 DatasetRef / RowSelection / PendingConfirmation
│   ├── ingestion.py               # 新增 CleaningProfile 等（可选，若不并入 profile.py）
│   ├── quality.py                 # 扩展 issue_id / row_id / quarantine 相关字段
│   ├── lexicon.py                 # 新增词典映射与变更日志 schema
│   ├── grade_contrast.py          # 新增分箱和富集比 schema
│   └── charts.py                  # 新增 Plotly/Artifact 图件 schema
│
├── operators/
│   ├── quality_rules.py           # 重构 adjacent delta、坐标缺失/离群、测斜角
│   ├── repair.py                  # 新增 json diff、patch、split/quarantine
│   ├── text_features.py           # 新增词典扫描、映射、否定词过滤、指标抽提
│   ├── grade_contrast.py          # 新增分箱、命中率、富集比
│   ├── mineral_rules.py           # 重构累计夹石、线性评分、质控惩罚
│   ├── aggregation.py             # 新增通用聚合白名单执行器
│   └── charting.py                # 新增 3D waterfall/Plotly artifact 数据生成
│
├── repositories/
│   ├── dataset_repository.py      # 扩展注册、row_id、不可变版本、隔离表
│   ├── confirmation_repository.py # 新增确认保存/消费
│   ├── lexicon_repository.py      # 新增词典读写和变更日志
│   ├── result_repository.py       # 扩展 cleaning/lexicon/contrast/chart 结果保存
│   └── artifact_repository.py     # 扩展 Plotly JSON/HTML artifact 保存
│
├── tools/
│   ├── data_ingestion.py          # 新增 S0
│   ├── quality_check.py           # 增强 S1 或保留兼容
│   ├── qc_repair.py               # 新增 S2 三路线交互
│   ├── feature_lexicon.py         # 新增 S3
│   ├── grade_contrast.py          # 新增 S4
│   ├── mineralization.py          # 增强 S5 v2
│   └── statistics.py              # 增强 S6 通用聚合/图件
│
└── agents/mineral_agent/
    ├── state.py                   # 扩展 v2 state 字段
    ├── prompt.py                  # 加入 S0-S6 v2 工作流
    └── middlewares/confirmation.py # 扩展写工具保护清单
```

### Skills

```text
skills/custom/ddprocessing/
├── data-ingestion/SKILL.md
├── drillhole-qc/SKILL.md
├── qc-repair-freeze/SKILL.md
├── mineral-feature-extraction/SKILL.md
├── grade-contrast-analysis/SKILL.md
├── mineralization-identification/SKILL.md
└── statistics-and-charts/SKILL.md
```

### 配置

```text
backend/app/ddprocessing/config/
├── default_params.yaml
├── quality_rules.yaml
├── lexicons/
│   ├── lithology.json
│   ├── alteration.json
│   ├── mineral.json
│   └── structure.json
└── rules/
    ├── mineralization_v2.yaml
    ├── conservative.yaml
    └── liberal.yaml
```

---

## v2.0 实施优先级建议

### 第一优先级：工程闭环

1. A1 数据集注册、row_id、版本化、confirmation repository。
2. A4 质控修复三路线，尤其是 patch/quarantine。
3. A9 ConfirmationMiddleware 扩展。

原因：没有这些能力，后续所有“确认后修改”“隔离继续”“词典更新”都缺少可靠落点。

### 第二优先级：高价值分析能力

1. A3 质控增强。
2. A6 高低品位富集比。
3. A7 矿化段评分重构。

原因：这些直接提升地质业务解释能力，且能复用 v1.0 大量算子。

### 第三优先级：知识演进和图件展示

1. A5 词典演进。
2. A8 3D 图件和高级 artifact。
3. A10 前端复杂交互优化。

原因：价值高，但涉及前端交互、词典管理、artifact 展示和可视化体验，建议在工程闭环稳定后推进。
