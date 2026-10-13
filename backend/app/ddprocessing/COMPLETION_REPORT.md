# DDProcessing Agent 开发完成报告

> 生成日期：2026-05-29

---

## 一、项目概述

基于 deer-flow 框架开发的矿产数据处理自定义 Agent（DDProcessing），
实现从钻孔数据清洗到成果打包的完整地质数据处理管线。

**核心能力**：数据画像 → 数据质控 → 矿化识别 → 特征提取 → 统计分析 → 成果打包

---

## 二、开发阶段完成情况

| 阶段 | 内容 | 文件数 | 状态 |
|------|------|--------|------|
| 0 | Fixture 可用性验证 | 2 | ✅ |
| 1 | Schemas（Pydantic 数据结构） | 6 | ✅ |
| 2 | Operators（纯计算函数） | 6 | ✅ |
| 3 | Repositories（数据读写） | 4 | ✅ |
| 4 | ~~Services~~ | - | ❌ 删除 |
| 5 | Tools（@tool 装饰函数） | 6 | ✅ |
| 6 | Agent 接入（state/prompt/agent/middleware） | 4 | ✅ |
| 7 | Skills（SKILL.md + references/templates） | 16 | ✅ |
| 8 | 配置文件（YAML + config 注册） | 7 | ✅ |

---

## 三、代码文件清单（58 个文件）

### Schemas（6 文件）
```
schemas/common.py             # DatasetRef, DepthRange, OperationResult, ConfirmationRequest
schemas/profile.py            # DatasetProfileReport, MissingFieldSummary, PreprocessingSuggestion
schemas/quality.py            # QualityIssue, QualityIssueLevel, RepairPreview, RepairResult
schemas/mineralization.py     # MineralizedInterval, ConfidenceLevel, RuleComparisonResult
schemas/statistics.py         # StatisticsRequest, ChartObject, InsightSummary
schemas/delivery.py           # DeliveryItem, DeliveryReadinessCheck, DeliveryPackageResult
```

### Operators（6 文件）
```
operators/preprocessing.py    # normalize_au_grade, fill_missing_au_grade, align_lithology_upward,
                              #   standardize_depth_types, compute_sample_length
operators/quality_rules.py    # 8 条质控检测规则（sample_length/overlap/gap/order/core/coord/angle/length）
operators/repair.py           # fix_sample_length, fix_tiny_overlap, close_tiny_gap, generate_repair_diff
operators/mineral_rules.py    # identify_by_grade, merge_continuous_intervals, apply_*_weight,
                              #   score_confidence, classify_interval_type, downgrade_for_quality_issues
operators/feature_scoring.py  # score_favorable_lithology/alteration, calculate_prospectivity_score,
                              #   analyze_feature_strength(T006), analyze_wallrock_distribution(T007)
operators/aggregation.py      # group_by_dimension, calculate_count/thickness/grade, build_thickness_bins
```

### Repositories（4 文件）
```
repositories/dataset_repository.py   # load_dataset, load_samples, load_collar_summary, save_dataset_version
repositories/rule_repository.py      # load_quality_rules, load_default_params, load_mineralization_rule
repositories/result_repository.py    # save/load 画像报告、质控报告、矿化结果、统计结果、修复日志
repositories/artifact_repository.py  # save_chart/csv/zip, get_download_ref, cleanup_artifacts
```

### Tools（6 文件，33 个 @tool 函数）
```
tools/data_profile.py         # 5 tools: profile_dataset, normalize/fill/align/compute
tools/quality_check.py        # 10 tools: 8 check_* + preview_quality_fix + apply_quality_fix
tools/mineralization.py       # 4 tools: identify_by_grade, merge_intervals, score_confidence, run_mineralization
tools/feature_extract.py      # 5 tools: lithology/alteration/prospectivity score, feature_strength, wallrock
tools/statistics.py           # 6 tools: run_group_count/thickness/grade/max/avg + run_thickness_bins
tools/delivery.py             # 3 tools: validate_delivery_readiness, preview_delivery_package, build_delivery_package
```

### Agent（4 文件）
```
agents/mineral_agent/state.py           # DDProcessingState（继承 ThreadState，13 个专有字段）
agents/mineral_agent/prompt.py          # SYSTEM_PROMPT_TEMPLATE + build_system_prompt()
agents/mineral_agent/agent.py           # make_ddprocessing_agent(config) + 自包含辅助函数
agents/mineral_agent/middlewares/
  confirmation.py                       # ConfirmationMiddleware（wrap_tool_call 确认拦截）
```

### Skills（16 文件）
```
skills/custom/ddprocessing/
├── data-profile/
│   ├── SKILL.md
│   ├── references/field_glossary.md
│   └── templates/profile_report.md
├── quality-check/
│   ├── SKILL.md
│   ├── references/quality_rules_detail.md
│   └── templates/qc_report.md
├── mineralization/
│   ├── SKILL.md
│   ├── references/mineralization_rules_detail.md
│   └── templates/mineralization_report.md
├── statistics/
│   ├── SKILL.md
│   ├── references/statistical_methods.md
│   └── templates/statistics_report.md
└── delivery/
    ├── SKILL.md
    ├── references/delivery_spec.md
    └── templates/delivery_preview.md
```

### Config（7 文件）
```
config/default_params.yaml          # 全局默认参数（tolerance、fill_value、thresholds）
config/quality_rules.yaml           # 7 条质控规则注册表
config/field_mapping.yaml           # 4 表字段映射（后端使用）
config/rules/conservative.yaml      # 保守矿化规则（au>=1.0, waste<=1.0m）
config/rules/liberal.yaml           # 宽松矿化规则（au>=0.5, waste<=2.0m）

项目级:
config.yaml                         # +ddprocessing tool_group +33 tools
backend/langgraph.json              # +ddprocessing_agent graph 入口
```

### 其他文件（9 文件）
```
SOUL.md                             # Agent 个性定义
DATA_PIPELINE.md                    # 数据管线说明（字段映射+数据清洗）
DEV_PLAN.md                         # V1+V2 完整开发计划
DEERFLOW_DEV_GUIDE.md               # 基于 deer-flow 开发自定义 Agent 实践指南
COMPLETION_REPORT.md                # 本文档

tests/
├── fixtures/merged_test_data.csv   # 标准测试数据（180行×28列）
├── test_schemas.py                 # 103 个 schema 单元测试
├── test_preprocessing.py           # 18 个预处理测试
├── test_quality_rules.py           # 25 个质控规则测试
├── test_fixture_loads.py           # 7 个 fixture 测试
├── debug_repair.py                 # 修复流程调试脚本
├── debug_mineral_rules.py          # 矿化识别调试脚本（含保守/宽松对比）
├── debug_feature_scoring.py        # 特征评分调试脚本
└── debug_aggregation.py            # 统计聚合调试脚本
```

---

## 三-B、开发目录结构总览

```
backend/app/ddprocessing/       ← 业务代码（app 层，符合 harness→app 隔离规则）
├── agents/mineral_agent/      ← Agent 入口层
│   ├── agent.py               ← 工厂函数 + 模型解析 + 中间件链组装
│   ├── prompt.py              ← 系统提示词模板 + 拼接
│   ├── state.py               ← 会话状态（继承 ThreadState）
│   └── middlewares/
│       └── confirmation.py    ← 写操作确认拦截中间件
├── config/                     ← 规则 YAML 配置
│   ├── default_params.yaml    ← 全局默认参数
│   ├── quality_rules.yaml     ← 8 条质控规则注册表
│   ├── field_mapping.yaml     ← 四表字段映射
│   └── rules/
│       ├── conservative.yaml  ← 保守矿化规则
│       └── liberal.yaml       ← 宽松矿化规则
├── tools/                      ← Agent 可调用工具（@tool 装饰）
│   ├── data_profile.py        ← 5 个画像工具
│   ├── quality_check.py       ← 10 个质控工具
│   ├── mineralization.py      ← 4 个矿化工具
│   ├── feature_extract.py     ← 5 个特征工具
│   ├── statistics.py          ← 6 个统计工具
│   └── delivery.py            ← 3 个交付工具
├── operators/                  ← 纯计算函数
│   ├── preprocessing.py       ← 5 个预处理算子
│   ├── quality_rules.py       ← 8 个质控检测算子
│   ├── repair.py              ← 3 个修复算子
│   ├── mineral_rules.py       ← 8 个矿化识别算子
│   ├── feature_scoring.py     ← 5 个特征评分算子
│   └── aggregation.py         ← 7 个统计聚合算子
├── repositories/               ← 数据读写
│   ├── dataset_repository.py  ← 宽表加载/筛选/版本保存
│   ├── rule_repository.py     ← 规则加载
│   ├── result_repository.py   ← 报告 JSON 读写
│   └── artifact_repository.py ← 图表/CSV/ZIP 管理
├── schemas/                    ← Pydantic 数据结构
│   ├── common.py              ← 通用基础结构
│   ├── profile.py             ← 数据画像结构
│   ├── quality.py             ← 质控修复结构
│   ├── mineralization.py      ← 矿化识别结构
│   ├── statistics.py          ← 统计分析结构
│   └── delivery.py            ← 成果交付结构
├── utils/                      ← 辅助函数
│   ├── data_loader.py         ← 数据加载适配
│   ├── chart_builder.py       ← ECharts 图表构造
│   ├── export.py              ← CSV/ZIP 导出
│   ├── text_summary.py        ← 文本摘要生成
│   └── validators.py          ← 通用校验
└── tests/                      ← 测试 + 调试
    ├── fixtures/               ← 测试数据
    ├── test_*.py               ← pytest 单元测试
    └── debug_*.py              ← IDE 单步调试脚本

skills/custom/ddprocessing/      ← Skills（框架约定位置）
├── data-profile/SKILL.md
├── quality-check/SKILL.md
├── mineralization/SKILL.md
├── statistics/SKILL.md
└── delivery/SKILL.md
```

---

## 三-C、各层级设计思路与职责划分

### 层级全景图

```text
┌──────────────────────────────────────────────────────┐
│                    Agent (LLM)                        │
│  收到用户输入 → 匹配 Skill → 决定调用哪些 tools       │
└──────────────────────┬───────────────────────────────┘
                       │ function call
┌──────────────────────▼───────────────────────────────┐
│  tools/                  @tool 装饰的 BaseTool 函数    │
│  职责: Agent 与业务逻辑之间的接口适配层                │
│  - 接受 Agent 传入的参数（dataset_id、threshold 等）   │
│  - 调用 repositories 加载数据                         │
│  - 调用 operators 执行计算                            │
│  - 返回 Agent 可读的 dict（JSON 可序列化）             │
│  33 个工具函数，Agent 按需组合调用                    │
└───┬─────────────────────────────┬────────────────────┘
    │ 加载数据                     │ 执行计算
┌───▼──────────────────┐  ┌───────▼─────────────────────┐
│  repositories/       │  │  operators/                  │
│  职责: 数据读写       │  │  职责: 纯计算                │
│  - 从哪里加载 CSV     │  │  - 输入 DataFrame/列表       │
│  - 报告存到哪里       │  │  - 输出 DataFrame/列表       │
│  - 成果文件如何管理   │  │  - 不读文件、不调 Agent      │
│                      │  │  - 可独立单元测试             │
│  Agent 不可见         │  │  Agent 不可见                │
└──────────────────────┘  └─────────────────────────────┘
         │                          │
         │      ┌───────────────────┘
         │      │
┌────────▼──────▼──────────────────────────────────────┐
│  schemas/              Pydantic 数据契约              │
│  职责: 定义 operators ↔ tools ↔ Agent 之间的数据结构  │
│  - 枚举约束（level 只能是 fatal/high/medium/low）     │
│  - 字段校验（from_depth < to_depth）                  │
│  - 序列化（model_dump → Agent 可读的 JSON）           │
│  Agent 不可见（Agent 只看到 dict）                    │
└──────────────────────────────────────────────────────┘
```

### 各层设计原因

#### Schemas 层（数据结构契约）

**为什么要有这层**：
- operators 输出的 dict 字段名不统一（有人写 `hole` 有人写 `hole_id`），Agent 拿到的 JSON 结构不稳定
- "严重程度"有人填中文"高风险"有人填英文"high"，Agent 无法可靠判断
- 需要一个地方集中定义"这个项目里深度区间怎么表示""异常等级有哪几种"

**设计思考**：
- 使用 Pydantic `BaseModel` 而非 `TypedDict`：Pydantic 有 `model_validator`，可以在构造时拦截非法数据（如 `from_depth > to_depth`），TypedDict 做不到
- 枚举用 `StrEnum`：既能在 Python 代码中保证类型安全，又能在序列化后变成普通字符串给 Agent 读取
- Schema 只定义结构，不定义行为：`QualityIssue.machine_fixable` 是 bool 标记，但"谁来修、什么时候修"由 Agent 和中间件决定

#### Operators 层（纯计算函数）

**为什么要有这层**：
- 计算逻辑和 Agent 对话逻辑解耦：同一个 `detect_depth_overlap` 被 Agent 调用、被 debug 脚本调用、被 pytest 测试调用，不需要启动 Agent
- 可独立测试：输入构造好的 DataFrame，断言输出是预期的 `QualityIssue` 列表
- 不会被 Agent prompt 污染：计算逻辑不会因为改了 prompt 就变

**设计思考**：
- 纯函数风格：输入 DataFrame → 输出 list/DataFrame。不读文件、不写文件、不调用 Agent
- 每个函数只做一件事：`identify_by_grade` 只标记候选行，`merge_continuous_intervals` 只合并相邻段。Agent 可以只调标记、不调合并，灵活组合
- 品位的样长加权平均：`Σ(Au × sample_length) / Σ(sample_length)`，而非简单算术平均。这是地质行业标准——5m 段的贡献应是 0.5m 段的 10 倍
- 检出限取半值：`<0.10 → 0.05`，而非取上限 0.10。防止在储量计算中系统性高估品位

#### Repositories 层（数据读写）

**为什么要有这层**：
- 隔离存储实现：当前读 CSV，以后接数据库时，只改 repository 内部，tools 和 operators 不用动
- 统一 dataset_id 语义：Agent 可以传 `dataset_id=None`（默认 fixture）、传文件路径、传版本号 `"v2"`，repository 统一解析

**设计思考**：
- `load_dataset()` 支持三种模式：文件路径（用户上传 CSV）、版本引用（`"v2"`）、None（默认 fixture）
- `save_dataset_version()` 标记为"非默认调用"：只当用户明确要求保存全量快照时触发。日常修复用 `save_repair_log()` 存差异日志（几十字节），不存全量 CSV，避免多会话产生大量冗余副本
- `artifact_repository` 管理图表/CSV/ZIP：成果文件集中管理，通过 `get_download_ref()` 返回下载路径

#### Tools 层（Agent 接口适配）

**为什么要有这层**：
- 把 operators（纯计算）适配成 Agent 能理解的函数签名：Agent 调 `check_depth_overlap(dataset_id="xxx")` 而非 `detect_depth_overlap(df)`
- 封装加载+计算+返回的样板代码：每个 tool 内部调用 repository 加载数据 → operator 计算 → 返回 JSON

**设计思考**：
- 细粒度原则：每个 operator 独立暴露为 `@tool`，而非打包成一个大工具。Agent 可以只调 `check_depth_overlap`（用户只看一段），不必跑全部 8 个检测器
- 保留少量快捷入口：`run_mineralization` 一次性跑完矿化识别全流程，给"完整分析"场景用。但细粒度工具同样可用
- `@tool` 函数之间不能互相调用：`@tool` 装饰后变成 `StructuredTool` 对象，不可直接调用。内部间调用走 operators
- 返回 dict 给 Agent：`model_dump(mode="json")` 将 Pydantic 对象转为 Agent 可读的 JSON

#### Agent 层（prompt / state / agent / middleware）

**为什么要有这层**：
- 定义 Agent 的角色、行为约束、工作流程
- 管理会话状态和确认流
- 组装中间件链

**设计思考**：
- **prompt.py**：采用 deer-flow 标准的模板+拼接模式（`SYSTEM_PROMPT_TEMPLATE.format(...)`）。模板保持静态以利用 LLM prefix-cache。动态内容（memory、日期）由框架 middleware 注入。Skills 通过 `get_skills_prompt_section()` 注入，必须传 `app_config` 参数
- **state.py**：必须继承 `ThreadState`（而非直接继承 `AgentState`），因为框架中间件（MemoryMiddleware、TitleMiddleware 等）依赖 ThreadState 的字段。扩展字段（`dataset_id`、`pending_confirmation` 等）用 `NotRequired` 标记
- **agent.py**：自包含模式——自己写 `_resolve_model_name`、`_build_middlewares`、`_create_todo_list_middleware`，不从 lead_agent 导入私有函数。原因：(1) `_` 前缀函数可能被框架随意修改；(2) 需要定制 TodoMiddleware 的 DDProcessing 专用 prompt；(3) 所有基于 deer-flow 的第三方 Agent 都用此模式
- **confirmation.py**：利用 `AgentMiddleware.wrap_tool_call` hook，在 `apply_*` 工具执行前校验 `confirmation_id` 参数不为空。不解析用户说了什么，只做工具层拦截

#### Skills 层（SKILL.md 指导文档）

**为什么要有这层**：
- 告诉 Agent 在什么场景下应该调用哪些 tools、以什么顺序、注意什么约束
- 不是可执行代码，而是 Markdown 指导文档。Agent 通过 `read_file` 渐进式加载

**设计思考**：
- 必须放在 `skills/custom/ddprocessing/`（框架约定位置），通过 `os.walk` 递归发现
- YAML frontmatter 必须包含 `name` 和 `description`，可选 `allowed-tools` 白名单
- 主体按四段式：Capabilities（能力范围）、Instructions/Workflow（工作流）、Required Tools（必须工具）、Output Format（输出规范）
- 支持 `references/`（参考资料库）、`templates/`（输出模板）、`scripts/`（辅助脚本）、`assets/`（静态资源）四个子目录

### 层级交互示例：质控检测与修复的完整路径

```text
用户: "把样长计算错误的自动修复一下"

┌─ Agent (LLM) ──────────────────────────────────────────────┐
│ 1. 意图识别: 修复 low 级问题                                 │
│ 2. 匹配 Skill: quality-check SKILL.md（通过 read_file 加载） │
│ 3. 按 Skill 指导: 先 check → 再 preview → 确认 → apply      │
└────────────────────────────────────────────────────────────┘
  │ tool call                          │ tool call
  ▼                                    ▼
┌─ tools/quality_check.py ───┐  ┌─ tools/quality_check.py ───┐
│ check_sample_length()      │  │ apply_quality_fix(cid=...) │
│  → load_dataset()          │  │  → load_dataset()          │
│  → _prep(df)               │  │  → _prep(df)               │
│  → detect_sample_length()  │  │  → fix_sample_length()     │
│  ← [QualityIssue, ...]     │  │  → save_repair_log()       │
│  ← return [dict, ...]      │  │  ← return dict             │
└────────────────────────────┘  └────────────────────────────┘
  │ tool call result               │ tool call result
  ▼                                ▼
┌─ Agent (LLM) ──────────────────────────────────────────────┐
│ "发现 1 条可修复问题：ZKTEST002 10-12.5m 样长 2.60→2.50。  │
│  确认执行吗？"                                              │
│ 用户: "确认"                                                │
│ → 调用 apply_quality_fix(confirmation_id="xxx")            │
│ → ConfirmationMiddleware 校验 cid → 通过 → 执行            │
│ "修复完成。ZKTEST002 样长已修正为 2.50。"                   │
└────────────────────────────────────────────────────────────┘
```

**关键交互规则**：
- Agent **看不见** operators 和 repositories——只能通过 tools 调用
- Pydantic Schema 在 operators → tools 之间做类型校验，在 tools → Agent 边界转为 dict
- 中间件在 tools 执行前后拦截（ConfirmationMiddleware 在 apply_* 调用时校验 confirmation_id）
- Skills 是"指导手册"，不参与执行链路；Agent 自主决定是否遵循指导

---

## 四、测试覆盖

```text
pytest 测试:     153 个 全部通过
debug 脚本:      4 个  手动验证通过
tool 加载验证:   33 个  全部解析成功
```

---

## 五、架构演进关键决策

| 决策 | 原因 |
|------|------|
| 删除 Services 层 | deer-flow Skills 是 .md 文档，不是可执行代码；编排由细粒度 Tools 承担 |
| Skills 从 .py 改为 SKILL.md | 遵循 deer-flow 规范，放在 `skills/custom/ddprocessing/` |
| Tools 从粗粒度改为细粒度 | Agent 按需组合，节省 token 和计算资源 |
| agent.py 自包含 | 不导入 lead_agent 私有函数，升级零风险 |
| State 继承 ThreadState | 兼容框架中间件（MemoryMiddleware、TitleMiddleware 等） |
| 字段映射+数据清洗交后端 | 确定性操作无需 Agent 决策，后端批量效率更高 |
| 保留 preprocessing tools | 后端未对齐前，Agent 可通过 tools 自行清洗用于测试 |
| plan_mode 替代 stage_tracker | 复用框架 TodoMiddleware，前端可直接渲染进度 |
| 样长加权平均 | 地质行业标准，避免短样高品位异常值扭曲统计结果 |
| 检出限取一半 | `<0.10 → 0.05`，避免人为拔高数据 |

---

## 六、启动流程

```text
1. 确保 config.yaml 中包含:
   - tool_groups: [ddprocessing]
   - tools: 33 个 DDProcessing 工具

2. 确保 backend/langgraph.json 中包含:
   - "ddprocessing_agent": "app.ddprocessing.agents.mineral_agent.agent:make_ddprocessing_agent"

3. 确保 skills/custom/ddprocessing/ 下有 5 个 SKILL.md

4. 启动 deer-flow:
   cd backend && make dev

5. Agent 通过 API 调用:
   POST /api/threads/{id}/runs/stream
   { "assistant_id": "ddprocessing_agent", ... }
```

---

## 七、已知待补充项

| 项目 | 说明 | 优先级 |
|------|------|--------|
| 规则 YAML 动态加载 | `rule_repository.py` 当前返回硬编码默认值，需改为从 config YAML 读取 | 中 |
| 数据库存储 | `repositories/` 当前使用本地 CSV/JSON，生产环境需接数据库 | 中 |
| 图表渲染 | `utils/chart_builder.py` 待实现 ECharts option 构造 | 低 |
| 用户自定义规则上传 | `load_user_rule()` 当前抛 NotImplementedError | 低 |
| 后端数据清洗对齐 | 当前 Agent 仍可自行清洗（preprocessing tools 保留），后端对齐后可注销 | 中 |

---

## 八、启动前修复记录（2026-05-29）

以下问题在 `make dev` 启动前逐个发现并修复。

### 8.1 用户文件上传路径支持

**问题**：`dataset_repository.py` 的 `load_dataset()` 硬编码了本地 fixture 路径，
用户通过 Web UI 上传 CSV 后，Agent 无法加载上传的文件。

**修复**：
- `_resolve_path()` 新增文件路径识别模式：当 `dataset_id` 含路径分隔符或以 `.csv` 结尾时，直接作为文件路径加载
- 同时支持 `/mnt/user-data/uploads/` 前缀自动补全（用户上传时只需传文件名）
- 文件路径不存在时明确报错（不回退到 fixture），避免静默使用错误数据
- 无参数时保持默认 fixture 行为，兼容开发测试

**涉及文件**：`repositories/dataset_repository.py`

### 8.2 Agent 主动提醒导出成果

**问题**：质控、矿化等核心阶段完成后，Agent 没有主动询问用户是否需要导出结果。
用户可能不知道如何触发成果打包流程。

**修复**：
- `prompt.py` 的 `<ddprocessing_workflow>` 和 `<critical_reminders>` 中添加"主动提醒导出"引导
- Agent 在质控或矿化完成后自动询问"是否需要导出处理结果？"
- 先调 `validate_delivery_readiness` 查看可导出内容，再引导用户完成打包

**涉及文件**：`agents/mineral_agent/prompt.py`

### 8.3 文件重复上传处理机制

**问题**：用户手动修复中高风险问题后重新上传文件，Agent 需要知道如何处理——替换旧数据重新分析，还是与旧数据对比。且同名文件可能覆盖旧路径。

**修复**：
- `prompt.py` 的 `<data_context>` 中添加"重新上传处理"引导
- Agent 识别新上传文件后：确认意图 → 切换 dataset_id → 告知旧报告基于旧数据 → 重置 write_todos
- deer-flow 上传同名文件会自动加 `_N` 后缀，避免路径冲突

**涉及文件**：`agents/mineral_agent/prompt.py`

### 8.4 Tracing 回调缺失

**问题**：`make_ddprocessing_agent` 缺少 `build_tracing_callbacks()` 注入，
对比 `make_lead_agent` 发现遗漏。LangSmith/Langfuse 追踪不会生效。

**修复**：
- 在 metadata 注入后、工具加载前添加 tracing callback 注入
- 使用 `deerflow.tracing.build_tracing_callbacks()` 统一入口
- 与 `make_lead_agent` 保持一致的注入时机和格式

**涉及文件**：`agents/mineral_agent/agent.py`

### 8.5 .env 文件误覆写

**问题**：为 VS Code 配置 PYTHONPATH 时，使用 `echo "PYTHONPATH=backend" > .env` 覆写了项目根目录的 `.env`，
导致用户原有的 LangSmith API Key 等配置丢失。

**修复**：
- 从 `.env.example` 恢复完整模板，追加 `PYTHONPATH=backend` 于首行
- 用户需重新填入 API Key

**教训**：追加内容应使用 `>>` 而非 `>`；修改系统级配置文件前必须先读取备份。

**涉及文件**：`.env`（项目根目录）

### 8.6 启动前全量检查

`make dev` 前的最终验证结果：

```text
✅ 所有 Python 模块导入正常（schemas/operators/repositories/tools/agent/middlewares）
✅ 33 个 DDProcessing 工具使用 resolve_variable 全部解析成功
✅ config.yaml YAML 语法正确，ddprocessing group 包含 33 个工具
✅ langgraph.json 已注册 ddprocessing_agent 入口
✅ Agent 工厂函数 make_ddprocessing_agent 可被 LangGraph Server 加载
✅ Prompt 生成正常（4986 chars）
✅ Skills 目录 5 个 SKILL.md 均存在
✅ SOUL.md 存在
✅ Tracing 回调已注入
```

### 8.7 前端 Agent 选择问题——DDProcessing Agent 未被调用

**现象**：`make dev` 启动后，前端 Web UI 始终调用 `lead_agent`，
DDProcessing 的专属 prompt/state/middleware/skills 全部未生效。
Agent 自我介绍为"DeerFlow 2.0 超级智能体"而非"矿产数据处理专家"。

**根因排查（逐层深入）**：

| 排查步骤 | 发现 | 结论 |
|---------|------|------|
| 1. 检查 `langgraph.json` | `ddprocessing_agent` graph 已注册 | graph 层正常 |
| 2. 检查前端 Network | 请求的 assistant_id 是 `lead_agent` | **前端没在调用 DDProcessing** |
| 3. 搜索前端源码 | `hooks.ts:238` 硬编码 `assistantId: "lead_agent"` | 前端永远只用 lead_agent |
| 4. 修改为 `"ddprocessing_agent"` 后报错 | "All your agents disappeared" | **assistants API 没有 DDProcessing 条目** |
| 5. 检查 `assistants_compat.py` | `_list_assistants()` 只返回 lead_agent + custom agents | DDProcessing 不在列表中 |
| 6. 加上 DDProcessing 后仍报错 | "Agent directory not found: users/{真实uuid}/agents/ddprocessing-agent" | **deer-flow 要求每个 assistant 都有对应的 agent 目录（含 config.yaml）** |
| 7. 目录创建到 `default` 用户下 | 仍然报错 | **deer-flow 使用 auth 中间件返回的真实用户 ID（uuid），不是 "default"** |

**根因**：deer-flow 的 Agent 选择机制有三层校验：
1. `assistants_compat.py::_list_assistants()` 返回的 assistant 列表（前端通过 `assistants.search()` 获取）
2. 前端 `hooks.ts` 中硬编码的 `assistantId`
3. deer-flow 中间件链在运行时根据 `agent_name` 查找 agent 目录（`resolve_agent_dir()`），
   目录不存在时报 `FileNotFoundError`

**处理方法**：

1. **修改 `assistants_compat.py`**：在 `_list_assistants()` 中新增 DDProcessing assistant 条目，
   `assistant_id="ddprocessing_agent"`，`graph_id="ddprocessing_agent"`

2. **修改 `hooks.ts`**：将硬编码的 `assistantId` 从 `"lead_agent"` 改为 `"ddprocessing_agent"`

3. **创建 Agent 配置目录**（关键）：deer-flow 运行时会在多个中间件中调用
   `resolve_agent_dir(agent_name)`，agent_name 由 `assistant_id` 推导（下划线转连字符：
   `ddprocessing_agent` → `ddprocessing-agent`）。需要为**真实用户 ID**（非 `default`）
   创建两个目录：
   - `.deer-flow/users/{真实uuid}/agents/DDProcessing/`  ← config.yaml + SOUL.md
   - `.deer-flow/users/{真实uuid}/agents/ddprocessing-agent/` ← 同上

4. **保留 `langgraph.json` 中两个 graph**：`ddprocessing_agent`（矿产专家）+
   `lead_agent`（通用回退）

**涉及修改的文件**：
- `backend/app/gateway/routers/assistants_compat.py` — 新增 DDProcessing assistant
- `frontend/src/core/threads/hooks.ts` — 修改 assistantId
- `backend/.deer-flow/users/{user_id}/agents/DDProcessing/config.yaml` — Agent 配置
- `backend/.deer-flow/users/{user_id}/agents/DDProcessing/SOUL.md` — Agent 个性
- `backend/.deer-flow/users/{user_id}/agents/ddprocessing-agent/config.yaml` — 连字符别名
- `backend/.deer-flow/users/{user_id}/agents/ddprocessing-agent/SOUL.md` — 同上

**架构认知纠正**：
- deer-flow 的 Agent 选择**不是**通过在 `langgraph.json` 注册多个 graph 实现的
- 前端始终使用硬编码的单一 `assistantId`；新建对话时，`agent_name` 通过 URL 路径
  `/workspace/agents/{name}/chats/...` 或运行时上下文传递
- 自定义 Agent 必须在 `.deer-flow/users/{user_id}/agents/{name}/` 下同时有
  `config.yaml` 和 `SOUL.md`，否则中间件链中的 `load_agent_config()` 会报错
- `assistants_compat.py` 是 LangGraph SDK `assistants.search()` 的数据源，
  不在其中的 assistant 前端无法发现

#### 8.7.1 补充修复：`services.py:resolve_agent_factory()` 硬编码路由（2026-06-04）

**现象**：修复 8.7 后，`assistants_compat.py` 正确注册了 `ddprocessing_agent`，
`langgraph.json` 也正确注册了 `ddprocessing_agent` graph，但运行时日志始终显示
`deerflow.agents.lead_agent.agent - Create Agent(ddprocessing-agent)`，
而非 `app.ddprocessing.agents.mineral_agent.agent - Create DDProcessing Agent`。
`BoundaryGuardMiddleware` 完全不生效。

**根因**：`backend/app/gateway/services.py:174-185` 中的 `resolve_agent_factory()`
**硬编码返回 `make_lead_agent`**，无视 `assistant_id` 参数：

```python
def resolve_agent_factory(assistant_id: str | None):
    """...All assistant_id values therefore map to the same factory..."""
    from deerflow.agents.lead_agent.agent import make_lead_agent
    return make_lead_agent  # ← 永远返回 lead_agent，不管 assistant_id 是什么
```

这是框架的设计意图：所有自定义 agent 都通过 `agent_name` + `agent_config`
在 lead_agent 内部做差异化（加载不同的 SOUL.md、prompt、tool_groups），
而不是作为独立 graph 运行。但 DDProcessing Agent 有自己的 prompt、state、
middleware 链和 tool groups，必须作为独立 graph 运行。

**修复**：

```python
def resolve_agent_factory(assistant_id: str | None):
    if assistant_id == "ddprocessing_agent":
        from app.ddprocessing.agents.mineral_agent.agent import make_ddprocessing_agent
        return make_ddprocessing_agent
    from deerflow.agents.lead_agent.agent import make_lead_agent
    return make_lead_agent
```

同时修复 `assistants_compat.py` 中 `/{assistant_id}/graph` 和 `/{assistant_id}/schemas`
两个端点硬编码返回 `"graph_id": "lead_agent"` 的问题，改为根据 `assistant_id` 返回正确的 `graph_id`。

**影响**：此前所有自定义功能（BoundaryGuardMiddleware、DDProcessing 专属 prompt、
ConfirmationMiddleware）实际上从未运行——Agent 一直是 lead_agent，只是通过
`agent_config.tool_groups: [ddprocessing, file:read]` 加载了 DDProcessing 工具。
这解释了一些测试异常：Agent 能使用 DDProcessing 工具，却没有边界守卫和确认机制。

**涉及文件**：
- `backend/app/gateway/services.py` — `resolve_agent_factory()` 增加条件路由
- `backend/app/gateway/routers/assistants_compat.py` — `/graph` 和 `/schemas` 端点返回正确 graph_id，跳过显式注册 agent 的重复条目

### 8.8 Skills 未被 Agent 加载——Agent 直接调工具而不读 SKILL.md

**现象**：Agent 在对话中直接调用 `run_wallrock_analysis` 等工具，
没有先通过 `read_file` 加载对应的 SKILL.md。
Agent 的思考过程中没有出现 Skill 相关的加载步骤。

**根因**：`prompt.py` 中调用 `get_skills_prompt_section()` 时未传入 `app_config` 参数。
该函数签名 `get_skills_prompt_section(available_skills, *, app_config=None)`，
无 `app_config` 时无法解析 skills 路径（`skills.path` 和 `skills.container_path`），
返回空字符串，导致 `<skill_system>` XML 块没有出现在 system prompt 中。
Agent 根本不知道有 Skills 可用，自然不会去加载。

**验证方法**：
```python
prompt = build_system_prompt()  # 不传 app_config
"<skill_system>" in prompt      # → False（修复前）
prompt = build_system_prompt(app_config=get_app_config())
"<skill_system>" in prompt      # → True（修复后）
```

**修复**：
1. `prompt.py`：`build_system_prompt()` 新增 `app_config` 参数
2. `prompt.py`：`get_skills_prompt_section()` 调用时传入 `app_config=app_config`
3. `agent.py`：`build_system_prompt()` 调用时传入 `app_config=app_config`

**涉及文件**：`agents/mineral_agent/prompt.py`、`agents/mineral_agent/agent.py`

**注意要点**：
- `get_skills_prompt_section()` 是 deer-flow 框架函数，复用框架的 Skills 后台线程缓存机制，
  不需要在项目代码中重复实现 `_load_enabled_skills_sync` 等缓存函数
- 该函数需要 `app_config` 来解析 `skills.path`（默认 `<project_root>/skills/`）
  和 `skills.container_path`（默认 `/mnt/skills`）
- 传入 `app_config` 后，框架自动扫描 `skills/custom/ddprocessing/` 下的 5 个 SKILL.md，
  生成 `<skill_system>` → `<available_skills>` XML 块注入 system prompt
- Agent 采用 Progressive Loading 模式：先看到 name + description 摘要，
  匹配场景时通过 `read_file` 按需加载完整 SKILL.md 内容

### 8.9 Agent 跳过 SKILL.md 直接调用工具（Skills 已可见但 Agent 仍跳过）

**现象**：修复 8.8 后，`<skill_system>` XML 块已正确注入 System Prompt，
Skills 在 Agent 对话中可见，但 Agent 仍然经常跳过 `read_file` 加载 SKILL.md 这一步，
直接调用业务工具（如 `run_mineralization`、`check_depth_overlap`、`run_wallrock_analysis` 等）
完成用户请求。

**根因分析**：两层信息泄漏导致 Agent "自认为懂了，不需要读 SOP"。

**第一层：SKILL.md 的 `description` 过于详尽**。原 description 对 Skill 的功能描述和触发场景
写得非常完整（如 `矿化段识别与规则调优。当用户要求识别疑似矿化段、对比保守/宽松规则...`），
Agent 读完 description 就知道这个 Skill 是做什么的、什么时候触发，不需要加载完整的 SKILL.md。

**第二层：`@tool` 装饰函数的 docstring 过于全面**。以 `run_mineralization` 为例，原 docstring：

```python
"""完整矿化识别流程：品位筛选 → 合并 → 岩性/蚀变/描述加权 → 置信评分 → 质量降级。

当需要完整结果时使用。如果只需要单步骤分析，请使用对应的独立工具。
输出约束：只能返回疑似矿化段/疑似异常段/重点复核段，禁止确定矿体结论。
"""
```

这个 docstring 把：
(a) 完整执行链路 (b) 工具选择策略 (c) 硬性输出约束

全部暴露给了 Agent。Agent 读完 tool 列表就已经获得了所有必要信息，自然不会再去读 SKILL.md。

**核心矛盾**：Skill 的分层设计本意是"Agent 先读 SKILL.md（SOP），再按 SOP 调用工具"，
但如果 SKILL.md 的 description 和 Tool 的 docstring 已经包含了 SOP 的全部关键信息，
Agent 的推理逻辑就会优化掉"读 SKILL.md"这一看似多余的步骤。

**信息流对比**：

```
原架构（信息过载）：
  System Prompt 中的 skill description（功能概述+触发条件+使用提示）
      + Tool list（详细 docstring：链路+策略+约束）
          → Agent 已有足够上下文
              → 跳过 SKILL.md，直接调工具

优化后（信息分层）：
  System Prompt 中的 skill description（仅触发条件 + 强制 read_file 指令 + 风险提示）
      + Tool list（简化的 docstring，仅声明功能）
          → Agent 匹配了 skill，但 tool 信息不足以完成任务
              → 被迫 read_file 读取完整 SKILL.md
                  → 按 SOP 逐步执行
```

**修复方案**：方案1（SKILL.md description 改为触发钩子）+ 方案3（精简 Tool docstring）。

**方案1 — SKILL.md description 改造**：

将 5 个 SKILL.md 的 description 从"功能概述"改为"触发条件 + 强制 read_file 指令 + 不读的风险提示"。

修改前 vs 修改后示例（mineralization skill）：

```yaml
# 改前
description: >-
  矿化段识别与规则调优。当用户要求识别疑似矿化段、对比保守/宽松规则、
  分析单孔或某段深度的矿化情况，或上传自定义规则时触发此技能。

# 改后
description: >-
  触发条件：用户要求识别疑似矿化段、对比保守/宽松规则、分析单孔矿化情况。
  你必须先 read_file 读取本 SKILL.md 获取粒度选择指南（仅筛选/合并/置信评分/完整流程）、
  参数阈值规范和硬性输出约束（严禁使用"确定矿体""矿体圈定""资源储量"等确定性词汇）。
  不读本文件直接调用工具遗漏硬性约束，可能导致严重合规风险。
```

各 Skill description 改造要点：

| Skill | 改造要点 |
|---|---|
| data-profile | 要求 read_file，强调"按需选择性调用，不要一次性执行全部" |
| quality-check | 提示 SKILL.md 包含风险分级规则（fatal/high/medium/low）和修复确认机制（preview→confirmation_id→apply），否则可能遗漏安全校验链路 |
| mineralization | 提示 SKILL.md 包含粒度选择、阈值规范和"严禁确定矿体结论"等硬性约束，不读有合规风险 |
| statistics | 提示 SKILL.md 包含维度参数选择指南和工具组合策略，按需调用不一次性执行 |
| delivery | 提示 SKILL.md 包含完整工作流（validate→补齐→preview→confirmation_id→build）和前置依赖关系，跳过就绪检查会导致打包失败 |

**方案3 — Tool docstring 精简**：

将 33 个 `@tool` 函数的 docstring 从多行详细描述精简为单行功能声明，
移除详细的参数说明、工作流步骤、风险分级和约束规则。

修改前 vs 修改后示例：

```python
# 改前（Agent 看到完整执行链路+选择策略+输出约束，跳过 SKILL.md）
@tool
def run_mineralization(...) -> list[dict]:
    """完整矿化识别流程：品位筛选 → 合并 → 岩性/蚀变/描述加权 → 置信评分 → 质量降级。

    当需要完整结果时使用。如果只需要单步骤分析，请使用对应的独立工具。
    输出约束：只能返回疑似矿化段/疑似异常段/重点复核段，禁止确定矿体结论。
    """

# 改后（Agent 只知道功能名，关键信息只在 SKILL.md，被迫去读）
@tool
def run_mineralization(...) -> list[dict]:
    """执行矿化识别完整流程（含质量降级）。调用前请先阅读 mineralization SKILL.md 获取参数规范和输出约束。"""
```

```python
# 改前（Agent 知道风险等级和修复规则）
@tool
def check_invalid_depth_order(dataset_id=None) -> list[dict]:
    """检测起始深度 >= 终止深度的逻辑硬错误（fatal 级，禁止自动修复）。"""

# 改后（Agent 只知道检测类型，风险等级在 SKILL.md）
@tool
def check_invalid_depth_order(dataset_id=None) -> list[dict]:
    """检测起始深度 >= 终止深度的逻辑错误。"""
```

**关键区分**：
- `@tool` 函数的 docstring 是 LangChain 发送给 LLM 的 tool description，Agent 可见 → 需要精简
- `#` 注释和模块级 `"""..."""` docstring 是给开发人员看的，Agent 不可见 → 不做修改
- 修改原则：保留足够的功能标识让 Agent 知道何时该调用此工具，核心流程和约束只写在 SKILL.md 中

**修改范围**：

| 层级 | 文件 | 修改数量 |
|---|---|---|
| SKILL.md description | 5 个文件 | 5 处 |
| Tool docstring | 6 个文件 | 33 个 tool |
| **合计** | **11 个文件** | **38 处** |

```
skills/custom/ddprocessing/data-profile/SKILL.md
skills/custom/ddprocessing/quality-check/SKILL.md
skills/custom/ddprocessing/mineralization/SKILL.md
skills/custom/ddprocessing/statistics/SKILL.md
skills/custom/ddprocessing/delivery/SKILL.md
backend/app/ddprocessing/tools/data_profile.py        # 5 tools
backend/app/ddprocessing/tools/quality_check.py        # 10 tools
backend/app/ddprocessing/tools/mineralization.py       # 4 tools
backend/app/ddprocessing/tools/feature_extract.py      # 5 tools
backend/app/ddprocessing/tools/statistics.py           # 6 tools
backend/app/ddprocessing/tools/delivery.py             # 3 tools
```

**预期效果**：

修改后，当用户提出"帮我识别一下矿化段"时：
1. Agent 在 System Prompt 中看到 `mineralization` skill 的 description："你必须先 read_file..."
2. Agent 查看 tool 列表：`run_mineralization` 的 docstring 只有一行，且明确说"调用前请先阅读 mineralization SKILL.md"
3. 其他 tool 的 docstring 信息有限，Agent 无法拼出完整工作流
4. Agent 先调用 `read_file("/mnt/skills/custom/ddprocessing/mineralization/SKILL.md")`
5. 获取完整 SOP 后再按指导逐步执行工具

**验证方法**：观察 Agent 在对话中是否先出现 `read_file` 调用（读取对应 SKILL.md），
再出现业务工具的调用。如果 Agent 仍然跳过，可能需要进一步考虑方案2（修改框架 `prompt.py`
中 Progressive Loading 的语气从建议性改为强制性）。

**涉及文件**：
- `skills/custom/ddprocessing/*/SKILL.md`（5 个）
- `backend/app/ddprocessing/tools/*.py`（6 个）

### 8.10 方案修正：区分简单场景和复杂场景，避免矫枉过正

**反馈问题**：8.9 的修改将所有 skill description 都设为无条件强制 `read_file`，
可能导致 Agent 在处理简单查询时也先加载 SKILL.md，徒增一次 API 往返和数百 token 消耗。
例如用户问"这个数据集有多少个钻孔？"，Agent 只需调一次 `profile_dataset` 即可，
不应该被强制先去读 SKILL.md。

**分析**：不同 Skill 的复杂度和风险等级不同，应区别对待：

| Skill | 简单场景示例 | 复杂场景示例 | 合规/安全风险 |
|---|---|---|---|
| data-profile | "有多少钻孔" → `profile_dataset` | 完整数据预处理（多 tool 组合） | 低 |
| quality-check | "检查样长偏差" → `check_sample_length` | 修复操作需 preview→confirmation_id→apply 链路 | 中（修复涉及数据修改） |
| mineralization | — | 任何矿化识别任务 | **高**（"严禁确定矿体结论"是硬性约束） |
| statistics | "按孔号统计行数" → `run_group_count` | 多阈值对比（T006）、围岩分析（T007） | 低 |
| delivery | — | 任何打包操作 | **高**（跳过就绪检查会打包失败） |

**修正方案**：将 skill description 从"无条件强制"改为"条件触发"：

- **低风险 skill（data-profile、statistics）**：简单查询可直接调用工具，多步骤复杂任务提示 read_file
- **中风险 skill（quality-check）**：简单单类检测可直接调用，涉及修复或不确定分级时提示 read_file
- **高风险 skill（mineralization、delivery）**：继续强制 read_file，因为存在硬性约束或严格依赖链

**修正后各 Skill description**：

```yaml
# data-profile — 简单查询可直接调工具
description: >-
  触发条件：用户询问数据规模、缺失情况，或要求规范 Au 品位格式、填充缺失值、对齐岩性。
  简单查询（如"有多少钻孔"）可直接调用对应工具。涉及多步骤预处理或不确定工具选择策略时，
  请先 read_file 读取本 SKILL.md 获取完整工作流程。

# quality-check — 简单检测可直接调，修复操作需读 SKILL.md
description: >-
  触发条件：用户要求检查数据质量、查找逻辑错误或修复轻微问题。
  简单单类检测可直接调用对应 check_* 工具。涉及修复操作或不确定风险分级
  （fatal/high/medium/low）和修复确认机制（preview→confirmation_id→apply）时，
  请先 read_file 读取本 SKILL.md 以免遗漏安全校验链路。

# mineralization — 始终建议读（硬性约束有合规风险）
description: >-
  触发条件：用户要求识别疑似矿化段、对比保守/宽松规则、分析单孔矿化情况。
  由于涉及硬性输出约束（严禁使用"确定矿体""矿体圈定""资源储量"等确定性词汇），
  调用前请先 read_file 读取本 SKILL.md 获取粒度选择指南和参数阈值规范，避免合规风险。

# statistics — 简单统计可直接调，复杂分析需读 SKILL.md
description: >-
  触发条件：用户要求分组统计、厚度分箱、成矿有利度评分、多阈值特征强度对比（T006）、
  围岩岩性分布分析（T007）等。简单统计（如"按孔号统计行数"）可直接调用对应工具。
  复杂分析（如多阈值对比、围岩分析）或不确定维度参数时，请先 read_file 读取本 SKILL.md
  获取工具组合策略和输出规范。

# delivery — 始终建议读（严格的前置依赖链）
description: >-
  触发条件：用户要求导出处理结果、检查成果完整性或下载成果包。成果打包涉及严格的前置依赖关系
  （validate→补齐缺失→preview→confirmation_id→build），请先 read_file 读取本 SKILL.md
  获取完整工作流，跳过就绪检查可能导致打包失败或遗漏关键文件。
```

**最终原则**：

```
有硬性约束（合规风险）或严格依赖链 → 始终建议 read_file
纯查询/计算、无副作用             → Agent 自行判断，简单直接调 tool，复杂先读 SOP
```

### 8.11 Agent 找不到 read_file 工具 & 无法读取上传文件路径

#### 问题一：read_file 工具始终不可用

**现象**：Agent 在思考中说 "read_file tool is not available"，无法读取 SKILL.md 和上传的 CSV 文件。

**排查过程**：

1. **第一层怀疑：SKILL.md 的 `allowed-tools` 白名单拦截** → 给 5 个 SKILL.md 的 `allowed-tools` 都加了 `read_file`。但测试后发现无效。

2. **第二层怀疑：DDProcessing Agent 未调用 `filter_tools_by_skill_allowed_tools`** → 检查代码发现 DDProcessing agent 确实没有调用此函数（只有 lead_agent 调用）。这意味着 SKILL.md 的 `allowed-tools` 对 DDProcessing Agent 完全不起作用，工具集由 `get_available_tools(groups=...)` 决定。

3. **第三层怀疑：`groups=["ddprocessing"]` 不包含 `read_file`** → 检查 `config.yaml` 发现 `read_file` 属于 `file:read` 组而非 `ddprocessing` 组。修改 `agent.py` 的 `groups` 参数为 `["ddprocessing", "file:read"]`。

4. **第四层验证：工具加载确认** → `get_available_tools(groups=["ddprocessing", "file:read"])` 返回 40 个工具，包含 `read_file`。端到端测试也确认 Agent 创建成功。

5. **第五层排查：Agent 配置文件** → `.deer-flow/users/{user_id}/agents/DDProcessing/config.yaml` 和 `ddprocessing-agent/config.yaml` 中的 `tool_groups` 只有 `ddprocessing`，同步加上 `file:read`。

6. **第六层排查：Python 缓存** → 清理了 `__pycache__` 目录。

7. **第七层排查：框架 API 变更** → `build_lead_runtime_middlewares()` 新增了必填的 `app_config` 参数，但 `_build_middlewares()` 未传入。修复了此兼容性问题。

8. **第八层：System Prompt 未提及 `read_file`** → 旧的 `<domain_tools>` 只列出了 DDProcessing 业务工具，未提及 `read_file`。LLM 面对 40 个 function definitions 时没有仔细扫描，而是凭 Prompt 中的工具列表推断可用工具。修复：在 `<domain_tools>` 和 `<role>` 标签中显式声明 `read_file` 可用。

**根因总结**：

```
问题层层叠加:
  1. groups 不含 file:read        → read_file 不在工具列表中
  2. agent config YAML 未同步      → 框架层面可能再次过滤
  3. __pycache__ 缓存旧代码         → 修改未生效
  4. build_lead_runtime_middlewares → 缺少 app_config 参数
  5. System Prompt 未提及 read_file → LLM 凭 prompt 推断，产生幻觉
```

**涉及修改的文件**：
- `agents/mineral_agent/agent.py`：`groups=["ddprocessing", "file:read"]`，`app_config=app_config`
- `agents/mineral_agent/prompt.py`：`<domain_tools>` 和 `<role>` 显式列出 `read_file`
- `.deer-flow/users/{user_id}/agents/DDProcessing/config.yaml`：`tool_groups` 加 `file:read`
- `.deer-flow/users/{user_id}/agents/ddprocessing-agent/config.yaml`：同上
- `.deer-flow/users/default/agents/DDProcessing/config.yaml`：同上

#### 问题二：Agent 传入的虚拟路径无法被 DDProcessing 工具识别

**现象**：Agent 通过 `read_file("/mnt/user-data/uploads/merged_test_data.csv")` 成功读取了文件内容，但将同一路径传给 `profile_dataset(dataset_id="/mnt/user-data/uploads/merged_test_data.csv")` 时报 `FileNotFoundError`。

**根因分析**：

sandbox 工具和 DDProcessing 工具对路径的处理不同：

```
read_file 工具 (sandbox):
  虚拟路径 → ensure_sandbox_initialized()
          → replace_virtual_path()  // 用 thread_data 翻译虚拟路径
          → /mnt/user-data/uploads/ → .deer-flow/users/{uid}/threads/{tid}/user-data/uploads/
          → sandbox.read_file(真实路径) ✅

DDProcessing 工具 (dataset_repository):
  虚拟路径 → _resolve_path()
          → pathlib.Path("/mnt/user-data/uploads/merged_test_data.csv")
          → .exists() → False  // Windows 上 /mnt/user-data/ 不是真实文件系统路径 ❌
```

sandbox 的路径映射机制：`LocalSandboxProvider._build_thread_path_mappings()` 为每个线程创建 `PathMapping`，将虚拟路径 `/mnt/user-data/uploads/` 映射到真实路径 `paths.sandbox_uploads_dir(thread_id, user_id)`。sandbox 工具通过 `replace_virtual_path()` 使用 `thread_data` 中的映射信息进行翻译。但 DDProcessing 工具的 `dataset_repository._resolve_path()` 直接使用 `pathlib.Path` 访问文件系统，不经过 sandbox 路径翻译。

**修复**：在 `_resolve_path()` 中增加对 sandbox 虚拟路径的兜底处理——当 `pathlib.Path` 直接访问和 `/mnt/user-data/uploads/` 前缀拼接都失败后，提取文件名并在 `.deer-flow/users/*/threads/*/user-data/uploads/` 目录树中搜索，找到文件后返回真实路径。

新增辅助函数：
```python
def _find_in_user_uploads(filename: str) -> pathlib.Path | None:
    base = pathlib.Path(".deer-flow/users")
    if not base.exists():
        return None
    for uploads_dir in base.glob("*/threads/*/user-data/uploads/"):
        candidate = uploads_dir / filename
        if candidate.exists():
            return candidate
    return None
```

在 `_resolve_path()` 的路径解析兜底链中增加调用：
```python
filename = pathlib.Path(dataset_id).name
found = _find_in_user_uploads(filename)
if found:
    return found
```

**涉及修改的文件**：
- `repositories/dataset_repository.py`：新增 `_find_in_user_uploads()` 函数，在 `_resolve_path()` 中增加虚拟路径兜底搜索

**注意**：此方案通过文件系统搜索而非 sandbox API 来解析路径，避免了对 `thread_data` 的依赖（`_resolve_path` 是静态函数，无法获取线程上下文）。如果未来用户数量增长导致搜索开销增大，可改为直接使用 sandbox path_mappings 进行翻译。

### 8.12 运行时 Bug 修复：`before_agent` 参数命名 + `awrap_tool_call` 协程未 await（2026-06-04）

#### Bug 1：`BoundaryGuardMiddleware.before_agent() missing 1 required positional argument: '_runtime'`

**现象**：`resolve_agent_factory()` 路由到 `make_ddprocessing_agent` 后首次对话报错，
Agent 无法启动，前端显示 `BoundaryGuardMiddleware.before_agent() missing 1 required positional argument: '_runtime'`。

**根因**：LangGraph 的 `RunnableCallable`（`langgraph/_internal/_runnable.py:293-296`）
通过**参数名匹配**来注入 `runtime`——它在 `KWARGS_CONFIG_KEYS` 中查找参数名 `"runtime"`，
然后调用 `params.get("runtime")` 检查函数是否接受此参数。

`BoundaryGuardMiddleware.before_agent` 将第二个参数命名为 `_runtime`（前缀下划线）：

```python
# 改前（命名不匹配 → LangGraph 无法识别 → runtime 未注入 → 缺少位置参数）
def before_agent(self, state: dict, _runtime: Runtime) -> dict | None:
```

`_runtime` 不匹配 LangGraph 查找的 `"runtime"` 键名 → `RunnableCallable` 跳过 runtime 注入
→ 函数调用时只有 `state` 被传入 → 第二个位置参数缺失 → `TypeError`。

注：`AgentMiddleware` 基类的签名是 `before_agent(self, state, runtime)`，
但 `@override` 装饰器只检查方法名和父类对应关系，不校验参数名。
下划线前缀是 Python 中"未使用参数"的惯例写法，在此处适得其反。

**修复**：重命名 `_runtime` → `runtime`：

```python
# 改后
def before_agent(self, state: dict, runtime: Runtime) -> dict | None:
```

**涉及文件**：`agents/mineral_agent/middlewares/boundary_guard.py:242`

**教训**：在 LangGraph 中间件中覆写 hook 方法时，参数名必须与
`KWARGS_CONFIG_KEYS`（`langgraph/_internal/_runnable.py:132-184`）中定义的名称
**完全一致**。该列表目前包括：`config`、`writer`、`store`、`previous`、`runtime`。
使用 `_` 前缀或任何其他变体都会导致依赖注入静默失败。

---

#### Bug 2：`Unsupported message type: <class 'coroutine'>`

**现象**：修复 Bug 1 后，Agent 可以启动并接收对话，但在执行工具调用时报错：
`Unsupported message type: <class 'coroutine'>`。
错误发生在 `tools` 节点 → `add_messages` 合并 messages 时 → `convert_to_messages`
发现一个协程对象（而非 `ToolMessage`）混入了消息列表。

**根因**：`ConfirmationMiddleware.awrap_tool_call` 委托给了同步版本：

```python
# 改前（有 bug 的版本）
def wrap_tool_call(self, request: ToolCallRequest, handler):
    ...
    return handler(request)       # handler 是同步的 → 直接返回结果 ✅

async def awrap_tool_call(self, request: ToolCallRequest, handler):
    return self.wrap_tool_call(request, handler)
    #     ↑ 调用了 sync 版本 → handler(request) 未 await → 返回协程对象 ❌
```

- 在异步执行路径（`agent.astream`）中，LangGraph 调用 `awrap_tool_call`
- `awrap_tool_call` 将**异步** `handler` 传给同步的 `wrap_tool_call`
- `wrap_tool_call` 调用 `handler(request)` 时，由于 `handler` 是异步函数，
  它返回的是一个协程对象（coroutine），而不是 `ToolMessage`
- 该协程对象被当作工具结果返回，最终进入消息流，在 `convert_to_messages` 时触发错误

正确模式参考 `SandboxAuditMiddleware`（`packages/harness/deerflow/agents/middlewares/sandbox_audit_middleware.py:348-363`）：
sync 和 async 版本应独立实现，sync 直接调用 handler，async 需 `await handler(request)`。

**修复**：提取共享的 `_validate_confirmation()` 验证逻辑，sync 和 async 路径各自独立实现：

```python
# 改后
def _validate_confirmation(self, request: ToolCallRequest) -> ToolMessage | None:
    """共享验证逻辑；未通过时返回错误 ToolMessage，通过时返回 None。"""
    ...

def wrap_tool_call(self, request: ToolCallRequest, handler):
    error = self._validate_confirmation(request)
    if error is not None:
        return error
    return handler(request)        # sync handler → 直接返回

async def awrap_tool_call(self, request: ToolCallRequest, handler):
    error = self._validate_confirmation(request)
    if error is not None:
        return error
    return await handler(request)  # async handler → await ✅
```

**涉及文件**：`agents/mineral_agent/middlewares/confirmation.py:31-58`

**教训**：永远不要在中间件的 async hook 方法中将异步 `handler` 直接委托给同步版本。
LangGraph 在执行 async graph 时，`handler` 是一个返回 awaitable 的可调用对象——
直接调用它（不 await）会返回一个协程，该协程将作为普通对象而非实际结果在消息流中传播。
正确做法是像 `SandboxAuditMiddleware` 那样，sync 和 async 路径各自独立实现。

### 8.13 YAML 配置语法错误——`config.yaml` 行被意外截断（2026-06-04）

**现象**：`make dev` 启动时 `config-upgrade.sh` 解析 `config.yaml` 报错：
`yaml.scanner.ScannerError: while scanning a simple key ... could not find expected ':'`

**根因**：`config.yaml` 第 133-134 行 `use:` 的值被意外换行截断：
```yaml
# 改前（有问题）
use: app.ddprocessing.tools.mineraliza
tion:identify_by_grade_tool
```
第二行被 YAML 解析为 `tion: identify_by_grade_tool`（冒号后缺空格），导致键值对格式错误。

**修复**：将两行合并为一行 `use: app.ddprocessing.tools.mineralization:identify_by_grade_tool`。

**涉及文件**：`config.yaml:133-134`

---

### 8.14 `delivery.py` 函数签名括号错位（2026-06-16）

**现象**：前端报 `SyntaxError: unmatched ')' (delivery.py, line 168)`，工具加载失败。

**根因**：`build_delivery_package` 函数签名中 `runtime` 参数被错误的右括号排除在外：
```python
# 改前
def build_delivery_package(..., confirmation_id: str = ""), runtime: Runtime = None) -> dict:
#                                                  ↑ 括号提前关闭，runtime 被排除
# 改后
def build_delivery_package(..., confirmation_id: str = "", runtime: Runtime = None) -> dict:
```

**涉及文件**：`tools/delivery.py:168`

---

### 8.15 隔离操作缺少预览工具——confirmation 链不完整（2026-06-16）

**现象**：Agent 尝试调用 `quarantine_selected_rows_tool` 时，`ConfirmationMiddleware` 始终报"没有待确认的操作"。Agent 无法完成数据行隔离。

**根因**：`quarantine_selected_rows_tool` 需要 confirmation_id，但不存在对应的 `preview_*` 工具来创建 `action_type="quarantine_selected_rows_tool"` 的确认记录。三条修复路线中，patch 路线有完整的 `preview_auto_fix_tool` → `apply_auto_fix_tool`，但 quarantine 路线只有执行工具，缺预览工具。

**修复**：新增 `preview_quarantine_selected_rows_tool`：
- 接收 `row_ids` 和 `dataset_id`
- 展示将被隔离的行预览（孔号、深度范围）
- 创建 `PendingConfirmation(action_type="quarantine_selected_rows_tool")`
- 返回 `confirmation_id` 供 `quarantine_selected_rows_tool` 使用

同时在 `config.yaml` 注册该工具。

**涉及文件**：
- `tools/qc_repair.py` — 新增 `preview_quarantine_selected_rows_tool`（+80行）
- `config.yaml` — 注册工具

---

### 8.16 Windows 上 sandbox 虚拟路径被误判为文件（2026-06-16）

**现象**：`scan_unmapped_terms_tool` 和 `apply_lexicon_mapping_tool` 报 `PermissionError: \mnt\user-data\uploads\merged_test_data.csv`。其他工具（profile_dataset、check_*）正常。

**根因**：`save_dataset_snapshot` 在存版本快照时，路径拼接错误——Windows 上 `pathlib.Path(".deer-flow/...") / "/mnt/user-data/uploads/merged_test_data.csv"` 将绝对路径作为右操作数，导致快照写到 `D:\mnt\user-data\uploads\merged_test_data.csv\v{n}.csv`（盘根目录），在盘根创建了一个与 CSV 同名的**目录**。

之后 `_resolve_path` 的 `p.exists()` 检查对目录也返回 `True`，直接把这个目录路径当作 CSV 文件传给 `pd.read_csv()`，`PermissionError`。

**修复**：`_resolve_path` 中 `p.exists()` → `p.is_file()` 和 `alt.exists()` → `alt.is_file()`，确保只有真正的文件才被接受为合法路径。

**涉及文件**：`repositories/dataset_repository.py:91-97`

---

### 8.17 数据集版本快照路径修复 + 读取最新版本（2026-06-16）

**问题 A**：`save_dataset_snapshot` 版本快照存错位置（见 8.16），导致修改后的数据无法被后续工具读取。

**问题 B**：`_find_in_user_uploads` 兜底返回的是用户**原始上传文件**，而非修复/隔离/词典映射后的**最新版本**。

**修复**：

1. **新增 `_safe_dataset_name()` 辅助函数**：将 `/mnt/user-data/uploads/merged_test_data.csv` 归一化为 `merged_test_data`，避免路径拼接问题。

2. **`save_dataset_snapshot` 路径归一化**：`_DATASETS_DIR / _safe_dataset_name(dataset_id)` 替代 `_DATASETS_DIR / dataset_id`。

3. **`_resolve_path` 优先返回版本快照**：当 `_find_in_user_uploads` 找到原始上传文件后，检查 `_DATASETS_DIR / safe_name` 下是否有版本快照（v*.csv），有则返回最新版本。

4. **`load_dataset_version` 同样归一化**：`_DATASETS_DIR / _safe_dataset_name(dataset_id)`。

**修复后的数据流**：

```
Agent 调 apply_auto_fix_tool → save_dataset_snapshot → safe_name="merged_test_data"
→ 写入 .deer-flow/ddprocessing/datasets/merged_test_data/v2.csv ✅

下一轮 Agent 调 profile_dataset("/mnt/user-data/uploads/merged_test_data.csv")
→ _resolve_path → _find_in_user_uploads → 找到原始文件
→ 检查 merged_test_data 有无 v*.csv → 有 v2.csv → 返回最新版本 ✅
```

**涉及文件**：`repositories/dataset_repository.py`

---

### 8.18 Prompt 规则修复——反冒充用户 + 阶段切换控制（2026-06-04 ~ 2026-06-16）

**问题 A**：Agent 在阶段末尾等待用户回复时，自行生成"好的，直接推进修复流程——先预览方案，你确认后再执行。"冒充用户指令，然后据此继续执行。

**问题 B**：Agent 在质控阶段完成后，不等用户回复就自动加载矿化识别 SKILL.md 并推进工作流。

**问题 C**：`TodoMiddleware` 注入的 `<system-reminder>`（"You have incomplete todo items...Please continue working..."）被 Agent 误解为用户的推进指令。

**修复**（`prompt.py` 的 `<critical_reminders>` 新增三条规则）：

1. **严禁冒充用户**：不允许输出"好的"、"继续"、"确认"等用户口吻文字；用户不说话就是还没决定。

2. **阶段切换必须由用户触发**：阶段完成后等待明确用户指令（"继续"/"下一步"等）；`<system-reminder>` 不是用户指令。

3. **区分简单/复杂场景**：简单查询可直接调用工具，高风险或复杂操作强制先 `read_file` 加载 SKILL.md。

**涉及文件**：`agents/mineral_agent/prompt.py`

---

### 8.19 `feature_lexicon` 词典工具因路径问题全部失败（2026-06-16）

**现象**：`scan_unmapped_terms_tool`、`apply_lexicon_mapping_tool`、`extract_indicator_keywords_tool` 三个词典相关工具全部报 `PermissionError`，Agent 无法完成地质术语扫描和词典映射。

**根因**：与 8.16 同一根因——`_resolve_path` 将 `D:\mnt\user-data\uploads\merged_test_data.csv` 目录误判为文件。修复 8.16 后此问题同步解决。

**涉及文件**：同 8.16（`repositories/dataset_repository.py`）

---

### 8.20 模型英文推理泄露到中文对话中（2026-06-17）

**现象**：Agent 在中文对话中突然输出一段结构化英文总结（包含 "SESSION INTENT"、"SUMMARY"、"ARTIFACTS"、"NEXT STEPS"），然后继续执行工具调用。用户看到的对话被英文段落打断。

**根因**：DeepSeek 模型的原生推理语言是英语，内部 thinking 有时会泄漏到可见回答中。Prompt 中 `"专业但不晦涩的中文"` 约束力度不够。

**修复**：`<response_style>` 第一条从建议升级为硬性约束：
```
始终使用中文回复。内部思考可以是其他语言，但输出给用户的文字必须是中文。
禁止在回答中输出英文段落、总结、计划或结构化的英文报告。
字段名和代码除外（hole_id、au_grade_numeric 等保持英文）。
```

**涉及文件**：`agents/mineral_agent/prompt.py:276-280`

---

### 8.21 矿化识别结果未持久化——打包就绪检查永久失败（2026-06-17）

**现象**：`validate_delivery_readiness` 始终报告"矿化段清单缺失"，即使已经运行过完整的三步矿化识别流程。

**根因**：矿化识别三个工具（`merge_adjacent_intervals_tool`、`score_mineralization_confidence_tool`、`apply_quality_penalty_tool`）只将结果作为 dict 返回给 Agent，从未调用 `_save_json` 持久化。而打包就绪检查 `_has_saved_report("mineralization")` 查找 `.deer-flow/ddprocessing/results/mineralization_*.json`，文件永不存在。

对比质控流程：`run_drillhole_qc_summary_tool` 会调用 `save_quality_report()` 写入 `quality_*.json`，矿化侧对应缺失。

**修复**：在 `apply_quality_penalty_tool`（三步工作流最后一步）末尾调用 `_save_json("mineralization", {...})` 持久化结果。

**涉及文件**：`tools/mineralization.py:134-144`

---

### 8.22 3D 瀑布图坐标轴标签在深色背景下不可见（2026-06-17）

**现象**：前端预览的 3D 岩性-深度分布图（bar3D）背景为深色（`#1a2a2e`），但 X/Y/Z 三轴刻度标签和轴名称使用 ECharts 默认深色（`#333`），几乎不可见。

**根因**：`build_echarts_waterfall_option` 生成的 ECharts option 中，`axisLabel` 和 `nameTextStyle` 未设置 `color` 属性。HTML 模板 `body { background: #1a2a2e }` 渲染深色背景，但图表文字默认深色。

**修复**：三个坐标轴的 `axisLabel` 和 `nameTextStyle` 增加浅色（`#b0b0b0` / `#d0d0d0`），title/subtitle 同样设置浅色：

```python
"axisLabel": {"color": "#b0b0b0"},       # 刻度标签 → 浅灰
"nameTextStyle": {"color": "#d0d0d0"},    # 轴名称   → 较亮灰
```

**涉及文件**：`operators/charting.py:99-120`

---

### 8.23 Todo 列表跨阶段不更新——Prompt 缺少强制触发（2026-06-17）

**现象**：Agent 在多轮对话中依次执行质控、矿化、特征提取等阶段，但前端思考链中的 Todo 列表始终不更新。`write_todos` 调用时有时无。

**根因**：Prompt 说了"使用 write_todos 跟踪进度"但只是建议性描述，没有强制触发条件。模型在跨阶段工作时经常忘记主动调 `write_todos`。

**修复**：`<ddprocessing_workflow>` 中加入硬性规则和具体示例：
```
write_todos 强制规则（必须严格遵守）：
  - 进入新阶段的第一个工具调用必须是 write_todos（标记 in_progress）
  - 完成阶段的最后一个工具调用必须是 write_todos（标记 completed）
  - 调用任何业务工具之前，必须先更新 todo 状态

示例：
  用户: "做质控" → write_todos(S1=in_progress) → check_* → write_todos(S1=completed) → 等待
  用户: "继续矿化" → write_todos(S5=in_progress) → merge_* → apply_* → write_todos(S5=completed) → 等待
```

**涉及文件**：`agents/mineral_agent/prompt.py:45-66`

---

### 8.24 Agent 冒充用户问题持续出现——升级为最高优先级规则（2026-06-17）

**现象**：8.18 加入"严禁冒充用户"规则后，Agent 仍然在阶段末尾生成用户口吻的回复并据此继续执行。例如 Agent 问"S3 还有术语扫描...要一并跑吗？"后，自行生成"继续推进，标记 S3 完成，进入 S4 品位对比"然后调用工具。

**根因**：之前的"严禁冒充用户"只是列表中普通一条，优先级不够高。同时 `write_todos` 规则中"看到用户说继续...直接调用"与反冒充规则未关联——模型可能为了满足 todo 更新规则而模拟用户指令。

**修复**：

1. **升级反冒充规则为最高优先级**（`<critical_reminders>` 第一条），加 `🚨` 标记和具体反例：
```
🚨 严禁冒充用户（最高优先级）：
  以下行为全部禁止：
    ❌ 输出"继续推进，标记 S3 完成，进入 S4"
    ❌ 输出"好的，直接推进修复流程"
    ❌ 在用户沉默时生成任何形式的用户指令
```

2. **联动 `write_todos` 规则**：明确"write_todos 只在真实用户消息后调用，自己绝对不能先说继续再调 write_todos"

3. **修复重复确认问题**：加"每个问题只问一次"规则，防止 Agent 在同一个回复中重复确认语句。

**涉及文件**：`agents/mineral_agent/prompt.py:298-325`

---

### 8.25 矿化识别评分工具 KeyError / HitEvidence 序列化崩溃（2026-06-17）

**现象**：`score_mineralization_confidence_tool` 在处理 merge 步骤产出的 intervals 时抛 `KeyError: 'hit_evidence'`。Agent 重试后出现 `Object of type HitEvidence is not JSON serializable`。

**根因**：

1. **KeyError**：`merge_adjacent_intervals_tool` 返回的 interval dict 不含 `hit_evidence`、`lithology_score`、`alteration_score`、`description_score` 等键。`apply_lithology_weight` 做 `iv["hit_evidence"].append(HitEvidence(...))` 时直接崩溃。

2. **序列化**：`apply_lithology_weight` 等函数将 `HitEvidence` Pydantic 对象直接 append 到 `iv["hit_evidence"]`。虽然 `build_score_explanation` 过滤掉了 `hit_evidence` 键，但如果评分循环在中途崩溃，部分 intervals 可能已包含 `HitEvidence` 对象。

**修复**：在 `score_mineralization_confidence_tool` 的评分循环前，对每个 interval 初始化缺失字段：
```python
iv.setdefault("hit_evidence", [])
iv.setdefault("lithology_score", 0.0)
iv.setdefault("alteration_score", 0.0)
iv.setdefault("description_score", 0.0)
```

**涉及文件**：`tools/mineralization.py:81-85`

---

### 8.26 数据集版本快照不区分会话——多对话版本号全局混用（2026-06-17）

**现象**：不同对话的 `save_dataset_snapshot` 写入同一个 `datasets/merged_test_data/` 目录，版本号全局递增（v1, v2, v3...），无法区分哪个版本属于哪个对话。

**根因**：`save_dataset_snapshot` 只按 `safe_name` 存储，没有会话隔离。即使之前的修复加了 `_safe_dataset_name` 路径归一化，仍然所有对话共用同一命名空间。

**修复**：

1. **`save_dataset_snapshot` 加 `thread_id` 参数**：当提供时，写入 `datasets/{safe_name}/{thread_id}/v{n}.csv`
2. **`_resolve_path` 模式 0.5 + 模式 1 版本查找**：仅查当前 thread_id 子目录，不跨会话
3. **`resolve_dataset_id` 自动注入 `set_thread_id()`**：利用 `threading.local` 透传，无需逐个修改 33 个工具调用点

**涉及文件**：
- `repositories/dataset_repository.py` — `save_dataset_snapshot` 签名、`_resolve_path` 版本查找、`set_thread_id` / `_get_thread_id`
- `utils/dataset_utils.py` — `resolve_dataset_id` 中调用 `set_thread_id`

---

### 8.27 数据管线缺陷——`resolve_dataset_id` 硬编码 fallback 导致 fixture 替代真实数据（2026-06-17）

**现象 A**：`resolve_dataset_id` 在没有显式 `dataset_id` 且 state 无 `active_dataset_id` 时，返回硬编码字符串 `"merged_test_data"`。该字符串进入 `_resolve_path` 后不匹配任何模式，直接返回到 fixture CSV。Agent 在数据接入后继续使用 fixture 而非处理后的数据。

**现象 B**：`_resolve_path` 的 Mode 2（默认 fixture）对任何非 None 的 `dataset_id` 解析失败时都静默回退到 fixture。一个有值的 `dataset_id` 解析失败意味着管线出了问题，应该报错而非掩盖。

**修复 A**：`resolve_dataset_id` 将硬编码 `"merged_test_data"` 改为返回 `None`。`None` 明确表示"未指定数据集"，由 `_resolve_path` 在 Mode 2 中可靠地返回 fixture。

**修复 B**：`_resolve_path` Mode 2 增加判断——`dataset_id is None` 才返回 fixture，非 None 值到达 Mode 2 说明前面所有模式都解析失败，抛 `FileNotFoundError`。

**修复后的行为矩阵**：

| `dataset_id` | 有版本快照 | 无版本快照 |
|---|---|---|
| 显式路径 (Agent 传入) | 返回当前会话最新版本 | 返回原始上传文件 |
| UUID (来自 state) | 返回最新版本 | 报错 |
| `None`（首次/开发） | — | 返回 fixture |
| 无法解析的非 None 值 | — | **报错** `FileNotFoundError` |

**涉及文件**：
- `utils/dataset_utils.py` — `resolve_dataset_id` 返回值
- `repositories/dataset_repository.py` — `_resolve_path` Mode 2

---

### 8.28 数据管线缺陷——跨会话版本快照污染（2026-06-17）

**现象**：`_resolve_path` 的模式 0.5 和模式 1 使用 `**/v*.csv` 递归 glob，将不同会话的版本快照混在一起按版本号排序，当前会话可能读到另一个会话的修改数据。

**根因**：版本查找没有限定到当前线程/会话。如果会话 A 修改了 2 次（v1, v2），会话 B 修改了 1 次（v1），会话 B 的 `_resolve_path` 会读到会话 A 的 v2。

**修复**：所有版本查找限定到 `_get_thread_id()` 对应的子目录。`thread_id` 由 `resolve_dataset_id` 通过 `set_thread_id()` 自动注入。仅当 `thread_id` 可用时才查版本快照；查不到版本就返回原始文件（说明当前会话还没做过修改），绝不跨会话读取。

**涉及文件**：同 8.26（`repositories/dataset_repository.py`、`utils/dataset_utils.py`）