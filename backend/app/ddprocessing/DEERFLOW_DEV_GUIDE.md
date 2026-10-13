# 基于 DeerFlow 框架开发自定义 Agent 实践指南

> 本文档总结 DDProcessing Agent 开发过程中遇到的问题、解决方案和最佳实践。
> 适用于后续基于 deer-flow 框架进行自定义 Agent 开发时参考。

---

## 目录

1. [架构演变：从 V1 到 V2](#一架构演变从-v1-到-v2)
2. [项目结构：哪些保留、哪些废弃、哪些自定义](#二项目结构哪些保留哪些废弃哪些自定义)
3. [Agent 开发：state / prompt / agent 的标准模式](#三agent-开发state--prompt--agent-的标准模式)
4. [Tools 开发：注册粒度与 @tool 装饰器](#四tools-开发注册粒度与-tool-装饰器)
5. [Skills 开发：SKILL.md 格式与存放位置](#五skills-开发skillmd-格式与存放位置)
6. [中间件：框架复用与自定义](#六中间件框架复用与自定义)
7. [数据处理管线：字段映射、数据清洗的归属](#七数据处理管线字段映射数据清洗的归属)
8. [config.yaml 注册规范](#八configyaml-注册规范)
9. [开发步骤 V2 最终版](#九开发步骤-v2-最终版)
10. [常见错误与避坑指南](#十常见错误与避坑指南)

---

## 一、架构演变：从 V1 到 V2

### 1.1 V1 原始架构（被废弃）

```text
backend/app/ddprocessing/
├── agents/mineral_agent/      # Agent 入口
├── skills/*.py                # ❌ Python 流程模板文件
├── tools/*.py                 # ✅ Agent 工具
├── services/*.py              # ❌ 硬编码业务流程编排
├── operators/*.py             # ✅ 纯计算函数
├── schemas/*.py               # ✅ 数据结构
├── repositories/*.py          # ✅ 数据读写
├── config/                    # 规则 YAML
└── utils/                     # 辅助函数
```

### 1.2 V1 的四个致命问题

#### 问题 1：Services 层与 Skills 层职责冲突

**现象**：V1 设计 Services 硬编码了完整的业务流程（如 `QualityService.run_check()` 依次执行 8 个检测器），Skills 定义为 `.py` 流程模板文件。

**根因**：误读了 deer-flow 框架。经过源码分析发现：
- deer-flow 的 **Skills 是 Markdown 文档**（SKILL.md + YAML frontmatter），通过 system prompt 注入给 Agent
- Agent 通过 `read_file` 渐进式加载 Skills，Skills 不是可执行代码
- Services 硬编码执行顺序后，Agent 失去了灵活组合的能力

**解决**：删除 Services 层，Skills 改为 SKILL.md 格式。

#### 问题 2：Tools 粒度过粗

**现象**：V1 的 Tools 暴露的是粗粒度业务入口（如 `run_quality_check` 一次跑全部质控）。

**根因**：粗粒度工具导致 Agent 无法按需组合：
- 用户只看一段深度重叠，也必须跑完 8 个检测器
- 浪费计算资源、token 和响应时间
- Agent 看不到底层算子，缺少灵活性

**解决**：Tools 改为细粒度，每个 operator 独立暴露为 `@tool` 函数：
```text
之前: run_quality_check()         ← 一个工具跑完 8 个检测器
现在: check_sample_length()       ← 每个检测器独立暴露
      check_depth_overlap()
      check_depth_gap()
      check_invalid_depth_order()
      ...
      run_mineralization()        ← 保留完整流程作为快捷入口
```

#### 问题 3：Skills 存放位置和格式不符合规范

**现象**：V1 的 Skills 放在 `backend/app/ddprocessing/skills/` 下，使用 `.py` 文件。

**根因**：未查阅 deer-flow 源码。实际规范是：
- 自定义 Skills 必须放在 `skills/custom/` 目录下（项目根目录）
- Skills 必须是 SKILL.md 格式（YAML frontmatter + Markdown body）
- Skills 支持嵌套目录，通过 `os.walk` 递归扫描
- 支持 `references/`、`templates/`、`scripts/`、`assets/` 四个子目录

**解决**：删除 `backend/app/ddprocessing/skills/`，Skills 迁移到 `skills/custom/ddprocessing/`。

#### 问题 4：Services 层最终冗余

**现象**：Tools 改为细粒度直接调 operators + repositories 后，Services 只剩下 `load_and_prep()` 样板代码。

**解决**：删除整个 `services/` 目录。

### 1.3 V2 最终架构

```text
┌─────────────────────────────────────────────────┐
│ config.yaml              Agent 注册层             │
│  tools: 33 个 DDProcessing 工具                   │
│  tool_groups: [ddprocessing]                     │
└─────────────────┬───────────────────────────────┘
                  │ function call
┌─────────────────▼───────────────────────────────┐
│ tools/  (6 文件, 33 个 @tool 函数)               │
│  Agent 可见，可单独调用，按需组合                  │
└────────┬──────────────────────┬─────────────────┘
         │                      │
┌────────▼────────┐  ┌──────────▼──────────────────┐
│ repositories/   │  │ operators/                   │
│  数据读写        │  │  纯计算函数                   │
│  Agent 不可见    │  │  Agent 不可见                 │
└─────────────────┘  └─────────────────────────────┘

┌─────────────────────────────────────────────────┐
│ skills/custom/ddprocessing/  (5个 SKILL.md)      │
│  通过 system prompt 注入                          │
│  指导 Agent 在什么场景下调用哪些 tools             │
└─────────────────────────────────────────────────┘
```

### 1.4 V1 → V2 变更总览

| 层级 | V1 | V2 | 原因 |
|------|----|----|------|
| **Tools** | 粗粒度业务入口（~10 个） | 细粒度 @tool 函数（33 个） | Agent 按需组合，节省计算和 token |
| **Services** | 6 个 Service 类，硬编码流程 | **删除整个目录** | 编排职责由 Tools 承担 |
| **Skills** | `.py` 文件，放在 `backend/app/ddprocessing/skills/` | `SKILL.md`，放在 `skills/custom/ddprocessing/` | 遵循 deer-flow 规范 |
| **数据清洗** | Agent 负责 | **后端负责** | 与字段映射一致，Agent 从清洗后数据起步 |

---

## 二、项目结构：哪些保留、哪些废弃、哪些自定义

### 2.1 最终文件结构

```text
backend/app/ddprocessing/              ← 业务代码（在 app 层，符合 harness→app 隔离规则）
├── agents/mineral_agent/
│   ├── agent.py                      ← 自定义: Agent 工厂（自包含）
│   ├── prompt.py                     ← 自定义: 系统提示词（模板+拼接）
│   ├── state.py                      ← 自定义: 状态定义（继承 ThreadState）
│   └── middlewares/
│       └── confirmation.py           ← 自定义: 写操作确认拦截
├── config/                           ← 待阶段8: 规则 YAML
├── operators/                        ← 自定义: 纯计算函数（6 文件）
├── repositories/                     ← 自定义: 数据读写（4 文件）
├── schemas/                          ← 自定义: Pydantic 数据结构（6 文件）
├── tools/                            ← 自定义: @tool 函数（6 文件，33 工具）
├── utils/                            ← 自定义: 图表、导出、文本摘要
├── tests/                            ← 测试 + debug 脚本
├── DATA_PIPELINE.md                  ← 文档: 数据管线
├── DEV_PLAN.md                       ← 文档: 开发计划（含 V1→V2 迭代）
└── DEERFLOW_DEV_GUIDE.md             ← 本文档

skills/custom/ddprocessing/            ← 框架约定位置
├── data-profile/SKILL.md
├── quality-check/SKILL.md
├── mineralization/SKILL.md
├── statistics/SKILL.md
└── delivery/SKILL.md
```

### 2.2 不需要实现的文件（框架已有）

| 框架模块 | 说明 |
|---------|------|
| 沙箱工具 (bash, read_file, write_file) | 框架内置，Agent 读 SKILL.md 时需要 |
| ask_clarification | 框架内置，提示词中的澄清机制依赖它 |
| write_todos | 框架内置，plan_mode 启用 |
| build_lead_runtime_middlewares() | 框架提供的基础设施中间件链 |
| get_available_tools() | 框架提供的工具加载器 |
| create_chat_model() | 框架提供的模型工厂 |
| get_skills_prompt_section() | 框架提供的 Skills 注入函数 |

### 2.3 必须自定义的内容

| 内容 | 原因 |
|------|------|
| **prompt.py** | 每个 Agent 业务领域不同，必须定制角色、工作流、工具说明、规则约束 |
| **agent.py 中间件链** | 需要挑选适用的框架中间件 + 注入领域专有中间件 |
| **state.py** | 扩展 ThreadState，添加领域专用字段 |
| **tools** | 每个 Agent 的业务工具不同，需用 @tool 装饰器实现 |
| **operators** | 领域算法逻辑，框架不提供 |
| **schemas** | 领域数据结构，框架不提供 |
| **SKILL.md** | 指导 Agent 使用工具的文档，每个 Agent 场景不同 |

---

## 二-D、Operators 与 Repositories 层设计深度解析

### 为什么不把逻辑直接写在 tools 函数里？

以 `check_depth_overlap`（检测深度重叠）为例，如果把全部逻辑塞进一个 `@tool` 函数：

```python
# ❌ 反模式：200 行全部塞在一个 @tool 里
@tool
def check_depth_overlap(dataset_id=None, tolerance_m=0.01):
    # ── 加载（10行）──
    df = pd.read_csv(CSV_PATH, dtype=str)
    df["from_depth"] = pd.to_numeric(df["from_depth"], errors="coerce")
    df["to_depth"] = pd.to_numeric(df["to_depth"], errors="coerce")
    df = df.dropna(subset=["from_depth", "to_depth"]).copy()
    # ... 深度类型标准化代码 ...

    # ── 检测算法（50行）──
    df = df.sort_values(["hole_id", "from_depth"])
    issues = []
    for hole_id, group in df.groupby("hole_id"):
        group = group.reset_index(drop=True)
        for i in range(len(group) - 1):
            prev_to = float(group.loc[i, "to_depth"])
            curr_from = float(group.loc[i + 1, "from_depth"])
            overlap = prev_to - curr_from
            if overlap <= 0:
                continue
            # ... 分级逻辑 ...
            issues.append({
                "rule_id": "INTERVAL_CONTINUITY_001",
                "hole_id": str(hole_id),
                "level": "medium" if overlap <= 1.0 else "high",
                # ...
            })
    # ── 返回（10行）──
    return [
        {"rule_id": i["rule_id"], "hole_id": i["hole_id"], ...}
        for i in issues
    ]
```

这个反模式带来的四个问题：

### 问题 1：无法被 debug 脚本或 pytest 独立调用

```python
# ❌ 反模式：debug 脚本里得用 .invoke() 模拟 Agent
issues = check_depth_overlap.invoke({"dataset_id": None})
# 返回的是 dict 列表，不是 Pydantic 对象 → 丢失了类型安全

# ✅ 拆分后：debug 脚本直接调 operator
from app.ddprocessing.operators.quality_rules import detect_depth_overlap
df = pd.DataFrame({"hole_id": ["ZK1","ZK1"], "from_depth": [0,1.8], "to_depth": [2,4]})
issues = detect_depth_overlap(df)
# 返回 list[QualityIssue] Pydantic 对象 → IDE 有补全、类型安全
assert len(issues) == 1
assert issues[0].level.value == "low"
assert issues[0].machine_fixable == True
```

### 问题 2：内部聚合场景产生 N 倍开销

```python
# preview_quality_fix 需要同时收集三个检测器的结果

# ❌ 反模式：3 次 .invoke()，3 次 pd.read_csv + depth standardization + sample_length compute
issues1 = check_sample_length.invoke({"dataset_id": dataset_id})   # load+prep 第1次
issues2 = check_depth_overlap.invoke({"dataset_id": dataset_id})   # load+prep 第2次（完全重复）
issues3 = check_depth_gap.invoke({"dataset_id": dataset_id})       # load+prep 第3次（完全重复）

# ✅ 拆分后：一次加载，三次函数调用
df = load_dataset(dataset_id)
df = _prep(df)
all_issues = (
    detect_sample_length_mismatch(df)  # 函数调用，直接用同一个 df
    + detect_depth_overlap(df)         # 同一份预处理结果
    + detect_depth_gap(df)             # 零额外开销
)
```

三次 `invoke` → 三次 `pd.read_csv + standardize_depth_types + compute_sample_length`。拆分后只一次。

### 问题 3：逻辑与框架绑定

```python
# ❌ 反模式：逻辑写死依赖 langchain @tool 和 BaseTool
# 换框架（llamaindex、FastAPI、Celery 定时任务） → 全部重写

# ✅ 拆分后：operator 零框架依赖
from app.ddprocessing.operators.quality_rules import detect_depth_overlap
# 只依赖 pandas。换任何框架，operator 一行不动
```

### operators 和 repositories 的职责划分

```text
preview_quality_fix 启动时的三条指令:

┌──────────────────────────────────────────────────────────────┐
│ tools/quality_check.py (Agent 接口层)                          │
│   df = load_dataset(dataset_id)          ← repository: 数据从哪来│
│   df = standardize_depth_types(df)       ← operator: 怎么做     │
│   df = compute_sample_length(df)         ← operator: 怎么做     │
│   issues = detect_sample_length(df)      ← operator: 纯函数     │
│   return [i.model_dump() for i in issues]  ← 边界: object→JSON │
├──────────────────────────────────────────────────────────────┤
│ repositories/dataset_repository.py (数据访问层)                  │
│   def load_dataset(dataset_id):                               │
│       path = _resolve_path(dataset_id)  ← 文件? 数据库? 缓存?  │
│       return pd.read_csv(path, dtype=str)  ← 隔离存储细节     │
├──────────────────────────────────────────────────────────────┤
│ operators/quality_rules.py (纯计算层)                           │
│   def detect_depth_overlap(df):                               │
│       # 150 行纯 pandas 逻辑                                   │
│       return [QualityIssue(...), ...]                          │
└──────────────────────────────────────────────────────────────┘
```

### operators 层详细设计

**定位**：纯函数，输入 DataFrame/列表，输出 Pydantic 对象/DataFrame。

**原则**：
- 不读文件、不写文件、不调 Agent、不依赖 langchain/deer-flow
- 一个函数只做一件事（`identify_by_grade` 只标记候选、`merge_continuous_intervals` 只合并段）
- 返回 Pydantic 对象（有 validator 校验），不是裸 dict
- 可被 tools、debug 脚本、pytest、未来 API 端点等多处复用

**当前 6 文件，36 个算子**：

| 文件 | 算子数 | 典型函数 |
|------|--------|---------|
| `preprocessing.py` | 5 | `normalize_au_grade`, `compute_sample_length` |
| `quality_rules.py` | 8 | `detect_depth_overlap`, `detect_coord_anomaly` |
| `repair.py` | 4 | `fix_sample_length`, `generate_repair_diff` |
| `mineral_rules.py` | 8 | `identify_by_grade`, `downgrade_for_quality_issues` |
| `feature_scoring.py` | 5 | `analyze_feature_strength`, `analyze_wallrock_distribution` |
| `aggregation.py` | 7 | `calculate_count`, `build_thickness_bins` |

**关键设计决策**：

- **样长加权平均**：`avg_au = Σ(Au × sample_length) / Σ(sample_length)`。5m 段的贡献是 0.5m 段的 10 倍。这是地质行业标准——钻孔品位必须按样长加权，不能简单算术平均
- **检出限取半值**：`<0.10 → 0.05`，而非取上限 0.10。防止在储量计算中系统性高估品位
- **质量降级机制**：矿化段的置信等级会因所在区段存在未确认的质控问题而降级为 `review_required`。这保证了"数据质量存疑 → 矿化结论必须标注需复核"的安全链路
- **所有修改返回副本**：`fix_sample_length` 第一行就是 `result = df.copy()`，绝不修改传入的 DataFrame

### repositories 层详细设计

**定位**：隔离数据"从哪来、存到哪"。上层 tools 和 operators 不感知存储实现。

**当前 4 文件**：

| 文件 | 职责 |
|------|------|
| `dataset_repository.py` | 宽表加载（支持文件路径/版本ID/默认fixture）、按孔筛选、版本保存 |
| `rule_repository.py` | 质控规则、矿化规则、默认参数加载（当前硬编码，阶段8 切换 YAML） |
| `result_repository.py` | 报告 JSON 保存/读取（画像、质控、矿化、统计、修复日志） |
| `artifact_repository.py` | 图表/CSV/MD/ZIP 文件管理、下载引用 |

**关键设计决策**：

- **load_dataset 三模式**：`dataset_id=None`→默认fixture、`dataset_id=文件路径`→直接加载、`dataset_id="v2"`→版本快照。Agent 传用户上传的文件路径，repository 自动适配
- **差异日志 vs 全量快照**：日常修复用 `save_repair_log()` 存几十字节的差异（before/after 对），而非每次修复都 `save_dataset_version()` 存 180 行全量 CSV。十个并发会话不会产生十份全量副本
- **实现可替换**：当前用本地 CSV/JSON，未来接 PostgreSQL → 只改 repository 内部实现，上层 tools 一行不动

### 完整交互链路示例

用户说"帮我检查一下这批钻孔数据有什么深度重叠问题"：

```text
1. Agent 决定调用 check_depth_overlap(dataset_id="/mnt/user-data/uploads/钻孔.csv")
                                    ↓
2. tools/quality_check.py::check_depth_overlap  (Agent 接口层)
   ├─ dataset_repository.load_dataset("/mnt/user-data/uploads/钻孔.csv")  ← 读上传文件
   ├─ operators.preprocessing.standardize_depth_types(df)    ← 转 float64
   ├─ operators.preprocessing.compute_sample_length(df)      ← 计算样长偏差
   └─ operators.quality_rules.detect_depth_overlap(df)        ← 核心检测
        ↓
3. operators/quality_rules.py::detect_depth_overlap  (纯计算层)
   输入: 180行 DataFrame (hole_id, from_depth, to_depth, ...)
   输出: list[QualityIssue(level="medium", hole_id="ZKTEST003", detail="重叠0.20m"), ...]
        ↓
4. 回到 tools/quality_check.py
   将 Pydantic 对象转为 JSON → return [issue.model_dump(mode="json"), ...]
        ↓
5. Agent 收到结构化 JSON
   组织语言 → "发现 3 处深度重叠: ZKTEST003 20-22m 与 21.8-24m 重叠 0.20m(中等),
              ZKTEST010 0-5m 与 4.5-20m 重叠 0.50m(中等), 
              ZKTEST010 4.5-20m 与 5.0-4.5m 重叠 15m(严重)"
```

---

## 三、Agent 开发：state / prompt / agent 的标准模式

### 3.1 State 设计

**必须继承 `ThreadState`，不能直接继承 `AgentState`。**

```python
# ✅ 正确
from deerflow.agents.thread_state import ThreadState as BaseThreadState

class DDProcessingState(BaseThreadState):
    dataset_id: NotRequired[str | None]
    current_stage: NotRequired[str]
    # ... 领域字段

# ❌ 错误
from langchain.agents import AgentState

class DDProcessingState(AgentState):   # 丢失 ThreadState 字段
    ...                                 # 框架中间件可能失败
```

**原因**：deer-flow 的中间件（如 MemoryMiddleware、TitleMiddleware）期望 State 中存在 ThreadState 的字段（如 `sandbox`、`thread_data`、`todos` 等）。直接继承 AgentState 会导致这些中间件读取不存在的字段。

**模式**：使用 `TypedDict` + `NotRequired`：

```python
from typing import NotRequired
from deerflow.agents.thread_state import ThreadState as BaseThreadState

class DDProcessingState(BaseThreadState):
    """只保存 ID、摘要和流程状态，不保存大型 DataFrame。"""
    dataset_id: NotRequired[str | None]
    current_stage: NotRequired[str]
    pending_confirmation: NotRequired[dict | None]
    # ...
```

### 3.2 System Prompt 设计

**模式**：静态模板字符串 + `{placeholder}` 占位符 + `.format()` 组装。

```python
# 模板保持静态，利用 LLM prefix-cache
SYSTEM_PROMPT_TEMPLATE = """\
<role>你是 {agent_name}，...</role>
{soul}
<thinking_style>...</thinking_style>
<clarification_system>...</clarification_system>
{skills_section}
{domain_tools}
{repair_rules}
<critical_reminders>...</critical_reminders>"""

# 组装函数
def build_system_prompt(agent_name="DDProcessing", subagent_enabled=False, ...):
    return SYSTEM_PROMPT_TEMPLATE.format(
        agent_name=agent_name,
        soul=_get_agent_soul(agent_name),
        skills_section=get_skills_prompt_section(available_skills),  # 框架函数
        domain_tools=_build_domain_tools(),
        repair_rules=_build_repair_rules(),
        ...
    )
```

**关键原则**：
- **Memory 不在模板中**：由 MemoryMiddleware 在运行时以 `<system-reminder>` 注入到第一条 HumanMessage
- **日期不在模板中**：由 DynamicContextMiddleware 注入
- **Skills 由框架注入**：通过 `get_skills_prompt_section()` 获取
- **模板保持静态**：所有动态内容通过 middleware 注入，最大化 prefix-cache 利用率

**DDProcessing 特有的 prompt 模块**：

| 模块 | 来源 | 说明 |
|------|------|------|
| `<role>` | 自定义 | 矿产数据处理专家角色 |
| `{soul}` | `load_agent_soul()` | 从 SOUL.md 加载 |
| `<thinking_style>` | 保留框架 | 思考模式引导 |
| `<clarification_system>` | 保留框架 + 领域示例 | 加入 DDProcessing 的具体澄清场景 |
| `<data_context>` | **领域新增** | 说明数据已清洗、从质控起步 |
| `<workflow>` | **领域新增** | 六阶段工作流描述 |
| `{skills_section}` | 框架函数 | `get_skills_prompt_section()` |
| `{subagent_section}` | 领域新增 | 含 DDProcessing 场景的 subagent 示例 |
| `<domain_tools>` | **领域新增** | 33 个工具按阶段分类 |
| `<repair_rules>` | **领域新增** | 异常分级处理策略 + 输出约束 |
| `<response_style>` | 保留框架 | 交互风格 |
| `<critical_reminders>` | 保留框架 + 领域补充 | 加入修复先预览等 |

### 3.3 Agent 工厂函数

**关键决策：agent.py 必须自包含，不要导入 lead_agent 的私有函数。**

```python
# ✅ 正确：自己写 _resolve_model_name、_build_middlewares、_create_xxx
# ❌ 错误：from deerflow.agents.lead_agent.agent import _build_middlewares
```

**原因**：
1. `_` 前缀表示私有函数，框架升级可能随时改签名或删除
2. lead_agent 的中间件链里有一部分 DDProcessing 不需要（如 ViewImageMiddleware）
3. 需要定制 `_create_todo_list_middleware` 的 prompt（DDProcessing 六阶段工作流）
4. 所有基于 deer-flow 的第三方 Agent 都走自包含模式

**标准 agent.py 结构**：

```python
# ── 1. 模型解析 ──
def _resolve_model_name(requested_model_name=None) -> str:
    """解析模型名，带默认回退。"""

# ── 2. 摘要中间件 ──
def _create_summarization_middleware() -> SummarizationMiddleware | None:
    """根据 config.yaml 按需创建。"""

# ── 3. Todo 中间件 ──
def _create_todo_list_middleware(is_plan_mode: bool) -> TodoMiddleware | None:
    """领域定制的 TodoMiddleware prompt。"""

# ── 4. 中间件链组装 ──
def _build_middlewares(config, model_name, agent_name, custom_middlewares):
    """组装完整中间件链：
    1. build_lead_runtime_middlewares()  ← 框架基础设施
    2. _create_summarization_middleware() （按 config）
    3. _create_todo_list_middleware()     （按 plan_mode）
    4. TokenUsageMiddleware               （按 config）
    5. TitleMiddleware
    6. MemoryMiddleware
    7. SubagentLimitMiddleware            （按 subagent_enabled）
    8. LoopDetectionMiddleware            （按 config）
    9. custom_middlewares                 （DDProcessing 专有）
    10. ClarificationMiddleware           （始终最后）
    """

# ── 5. Agent 工厂入口 ──
def make_ddprocessing_agent(config: RunnableConfig):
    """LangGraph Server 兼容的函数签名。
    从 config.yaml 的 ddprocessing group 加载工具。
    组装 prompt + middlewares + tools 后调用 create_agent()。
    """
```

**deer-flow 中间件的选用决策**：

| 中间件 | 是否保留 | 原因 |
|--------|---------|------|
| `build_lead_runtime_middlewares` | ✅ | 基础设施（ThreadData、Sandbox、DanglingToolCall、ToolErrorHandling） |
| `SummarizationMiddleware` | ✅ 按 config | 长对话上下文摘要 |
| `TodoMiddleware` | ✅ DDProcessing 默认启用 | 六阶段工作流需要 plan_mode |
| `TokenUsageMiddleware` | ✅ 按 config | Token 用量追踪 |
| `TitleMiddleware` | ✅ | 自动生成会话标题 |
| `MemoryMiddleware` | ✅ | 长短期记忆管理 |
| `SubagentLimitMiddleware` | 按 subagent_enabled | 多孔并行分析时启用 |
| `LoopDetectionMiddleware` | 按 config | 防止工具调用死循环 |
| `ClarificationMiddleware` | ✅ 始终最后 | 澄清拦截 |
| `ConfirmationMiddleware` | ✅ **DDProcessing 自定义** | 写操作确认拦截 |
| `ViewImageMiddleware` | ❌ | DDProcessing 不分析图片 |
| `DeferredToolFilterMiddleware` | ❌ | 不启用 tool_search |
| `SafetyFinishReasonMiddleware` | ❌ | 不需要安全终止检测 |
| `DynamicContextMiddleware` | ❌ | `build_lead_runtime_middlewares` 已包含 |

---

## 四、Tools 开发：注册粒度与 @tool 装饰器

### 4.1 Tool 注册机制

每个 `@tool` 装饰的函数创建一个 `BaseTool` 实例，作为模块级变量。多个工具可以共存于同一个 `.py` 文件中：

```python
# tools/quality_check.py
from langchain_core.tools import tool

@tool
def check_sample_length(dataset_id: str | None = None) -> list[dict]:
    """检测样长与计算值是否一致。"""

@tool
def check_depth_overlap(dataset_id: str | None = None) -> list[dict]:
    """检测相邻采样段深度重叠。"""
```

在 config.yaml 中通过 `package.module:variable_name` 分别注册：

```yaml
tools:
  - name: check_sample_length
    group: ddprocessing
    use: app.ddprocessing.tools.quality_check:check_sample_length
  - name: check_depth_overlap
    group: ddprocessing
    use: app.ddprocessing.tools.quality_check:check_depth_overlap
```

### 4.2 粒度原则

| 粒度 | 适用场景 | Agent 灵活性 |
|------|---------|-------------|
| **细粒度**（推荐） | 每个 operator 独立暴露 | Agent 按需组合，节省 token |
| **粗粒度快捷入口** | 常见完整流程，如 `run_mineralization` | 方便但不应是唯一选项 |

**原则**：细粒度工具让 Agent 拥有最大灵活性。同时保留少量粗粒度快捷入口（如 `run_mineralization`）供常见完整流程使用。

### 4.3 内部调用注意事项

`@tool` 装饰后的函数不能直接调用（返回 `StructuredTool` 对象，不是函数结果）。工具之间的内部调用应直接使用 operators：

```python
@tool
def preview_quality_fix(dataset_id=None) -> dict:
    df = load_dataset(dataset_id)
    # ✅ 直接调用 operator，不经过 @tool
    issues = detect_sample_length_mismatch(df) + detect_depth_overlap(df)
    # ❌ 不要调用 @tool 装饰后的 check_sample_length(dataset_id)
```

### 4.4 返回值格式

Tool 返回给 Agent 的应该是可 JSON 序列化的 dict/list：

```python
# ✅ 正确
return [i.model_dump(mode="json") for i in issues]
return {"status": "failed", "message": "缺少 confirmation_id"}

# ❌ 错误
return issues  # Pydantic 对象，Agent 可能无法解析
return df       # DataFrame 太大，不应返回给 Agent
```

---

## 五、Skills 开发：SKILL.md 格式与存放位置

### 5.1 存放位置（强制约定）

```text
✅ 正确: skills/custom/ddprocessing/data-profile/SKILL.md
✅ 正确: skills/custom/ddprocessing/quality-check/SKILL.md
❌ 错误: backend/app/ddprocessing/skills/data-profile/SKILL.md
❌ 错误: skills/public/ddprocessing/... (public 是只读内置 skill)
```

- `skills/custom/` — 用户自定义 Skills，可编辑/删除
- `skills/public/` — 框架内置 Skills，只读
- 支持嵌套目录，`os.walk` 递归扫描

### 5.2 SKILL.md 格式

```markdown
---
name: quality-check            # 必须: hyphen-case, ≤64字符
description: >-                # 必须: ≤1024字符, 不含 <>
  钻孔数据质控与修复。当用户要求检查数据质量...
allowed-tools:                 # 可选: 限制该 Skill 可用的工具白名单
  - check_sample_length
  - check_depth_overlap
  - preview_quality_fix
  - apply_quality_fix
---

# 数据质控

## Capabilities (能力范围)
- 检测 8 类数据质量问题...

## Instructions / Workflow (工作流)
1. 根据用户关注，选择性调用 check_* 工具
2. 按 fatal > high > medium > low 分级汇报...

## Required Tools (必须工具)
| 工具 | 检测内容 | 风险等级 |
|------|---------|---------|
| check_sample_length | ... | low |

## Output Format (输出规范)
- 按风险等级分组展示异常清单...
```

### 5.3 Skills 的加载和使用方式

1. deer-flow 后台线程扫描 `skills/custom/` 目录
2. `get_skills_prompt_section()` 生成 `<skill_system>` XML 注入 system prompt
3. Agent 看到 Skill 的 name + description 摘要
4. 匹配到场景时，Agent 通过 `read_file` 加载完整 SKILL.md
5. 按照 SKILL.md 的 Instructions 执行对应 tools

---

## 六、中间件：框架复用与自定义

### 6.1 框架必须保留的中间件

`build_lead_runtime_middlewares()` 提供的中间件**不能省略**，它们是 deer-flow 运行时的基础设施：

```text
ThreadDataMiddleware → UploadsMiddleware → SandboxMiddleware
→ DanglingToolCallMiddleware → GuardrailMiddleware(按配置)
→ ToolErrorHandlingMiddleware
```

这些中间件提供了线程数据目录、沙箱环境、工具错误处理等基础功能。缺少任何一个，Agent 可能在运行时报错。

### 6.2 领域专有中间件的开发模式

自定义中间件继承 `AgentMiddleware[StateSchema]`，覆盖相应的 lifecycle hook：

| Hook | 用途 | DDProcessing 使用 |
|------|------|-------------------|
| `wrap_tool_call` | 在工具执行前拦截 | **ConfirmationMiddleware** 校验 confirmation_id |
| `after_model` | 模型返回后处理 | deer-flow TitleMiddleware 用此生成标题 |
| `before_agent` | Agent 开始前注入 | deer-flow DynamicContextMiddleware 注入日期/memory |

```python
# 示例: ConfirmationMiddleware
class ConfirmationMiddleware(AgentMiddleware[DDProcessingState]):
    state_schema = DDProcessingState

    def wrap_tool_call(self, request: ToolCallRequest, handler):
        tool_name = request.tool_call.get("name", "")
        if tool_name not in _CONFIRMATION_REQUIRED_TOOLS:
            return handler(request)

        # 校验 confirmation_id
        pending = request.state.get("pending_confirmation")
        if not pending or pending["confirmation_id"] != given_id:
            return ToolMessage(content="confirmation_id 不匹配...", ...)

        return handler(request)
```

### 6.3 中间件链顺序

中间件的先后顺序至关重要：

1. **基础设施**（build_lead_runtime_middlewares）→ 最前
2. **上下文处理**（Summarization、DynamicContext）→ 早期
3. **业务增强**（Todo、Title、Memory、TokenUsage）→ 中间
4. **自定义业务**（ConfirmationMiddleware）→ 偏后但不最后
5. **ClarificationMiddleware** → **始终最后**（拦截 ask_clarification 调用）

---

## 七、数据处理管线：字段映射、数据清洗的归属

### 7.1 职责分配

```text
后端负责（Agent 不参与）:
  - Excel 解析
  - 四表字段映射 → 宽表
  - 宽表合并（采样 ⊗ 位置 ⊗ 形态 ⊗ 岩性）
  - 5 步数据清洗（品位规范化、缺失填充、岩性对齐、深度标准化、样长计算）
  → 产出: 33 列清洗后宽表 CSV

Agent 负责（从清洗后宽表起步）:
  - 数据画像（规模、缺失统计）
  - 数据质控（8 类检测 + 低风险修复）
  - 矿化识别（品位筛选 → 合并 → 加权 → 置信 → 质量降级）
  - 特征分析（T006 多阈值对比、T007 围岩分析）
  - 统计分析（分组统计、图表生成）
  - 成果打包（完整性检查、预览、确认后导出）
```

### 7.2 设计原因

- **字段映射交给后端**：deer-flow Agent 不应关心原始 Excel 结构，它通过 `use: app.module:tool_name` 调用工具，不直接操作文件
- **数据清洗交给后端**：5 步预处理是确定性操作（`<0.10 → 0.05`），不需要 Agent 的决策能力，后端批量执行效率更高
- **Agent 从质控起步**：质控需要 Agent 的判断——哪些问题报给用户、哪些自动修复、以什么顺序汇报——这正是 Agent 的强项

---

## 八、config.yaml 注册规范

### 8.1 Tool 注册格式

```yaml
# 工具组定义
tool_groups:
  - name: ddprocessing

# 工具注册（每个 tool 对应一个 @tool 函数）
tools:
  - name: check_sample_length
    group: ddprocessing
    use: app.ddprocessing.tools.quality_check:check_sample_length
  - name: run_mineralization
    group: ddprocessing
    use: app.ddprocessing.tools.mineralization:run_mineralization
```

**格式**：`use: package.module:variable_name`
- 冒号左边：Python 模块路径
- 冒号右边：模块级变量名（`@tool` 装饰后的函数名）
- 必须是 `BaseTool` 实例

### 8.2 Skills 配置

```yaml
skills:
  path: null              # null = 使用默认 <project_root>/skills/
  container_path: /mnt/skills
```

无需额外配置——`skills/custom/ddprocessing/` 下的 SKILL.md 会被自动扫描。

### 8.3 Agent 注册（langgraph.json）

```json
{
  "graphs": {
    "lead_agent": "deerflow.agents:make_lead_agent",
    "ddprocessing_agent": "app.ddprocessing.agents.mineral_agent.agent:make_ddprocessing_agent"
  }
}
```

---

## 九、开发步骤 V2 最终版

基于实践中发现的问题和架构调整，最终开发步骤如下：

```
✅ 阶段 0: 确认 fixture 可用（清洗后宽表 CSV）
✅ 阶段 1: 定义 Schemas（6 个 Pydantic 文件）
✅ 阶段 2: 实现 Operators（6 个纯计算文件）
✅ 阶段 3: 实现 Repositories（4 个数据读写文件）
✅ ~~阶段 4: Services~~ → 已删除
✅ 阶段 5: 实现 Tools（6 个文件，33 个 @tool 函数）
✅ 阶段 6: 接入 Agent（state / prompt / agent / middleware）
✅ 阶段 7: 实现 Skills（5 个 SKILL.md，放在 skills/custom/ddprocessing/）
待 阶段 8: 配置文件
   - config/default_params.yaml
   - config/quality_rules.yaml
   - config/rules/conservative.yaml
   - config/rules/liberal.yaml
   - 在项目 config.yaml 中注册 33 个 DDProcessing 工具
   - 在 langgraph.json 中注册 ddprocessing_agent 入口
```

---

## 十、常见错误与避坑指南

### 10.1 架构层

| 错误 | 后果 | 正确做法 |
|------|------|---------|
| 手动 import 所有工具到 agent.py | 代码臃肿，config.yaml 注册白费 | 用 `get_available_tools(groups=["ddprocessing"])` |
| 从 lead_agent 导入 `_build_middlewares` | 框架升级可能报错 | agent.py 自包含 |
| 自己写 Skills 缓存代码 | 框架已提供，重复造轮子 | 直接 `from deerflow... import get_skills_prompt_section`（同仓库场景） |
| Services 层硬编码流程 | Agent 失去灵活性 | 删除 Services，细粒度 Tools |
| Skills 用 .py 文件 | 无法被框架加载 | 用 SKILL.md，放在 `skills/custom/` |

### 10.2 Agent 层

| 错误 | 后果 | 正确做法 |
|------|------|---------|
| State 直接继承 AgentState | 框架中间件读取 ThreadState 字段时报错 | 继承 `ThreadState` |
| prompt 里写死 memory/date | prefix-cache 每次都 miss | 由 middleware 注入 |
| `@tool` 函数之间互相调用 | StructuredTool 对象不可直接调用 | 内部调用走 operators |
| 中间件链少 build_lead_runtime_middlewares | 沙箱/线程数据等基础设施缺失 | 必须保留基础设施中间件 |

### 10.3 调试与测试

| 错误 | 后果 | 正确做法 |
|------|------|---------|
| pytest 测 operators（需要单步调试） | 无法在 IDE 中打断点看中间变量 | 写 debug_xxx.py 脚本 |
| 直接改 fixture CSV | 原始测试数据被破坏 | 所有操作在内存 DataFrame 上，save 写 `.deer-flow/` |
| 修复后自动保存全量 CSV | 产生大量冗余副本 | 日常用 `save_repair_log()`（差异日志），全量版本按需保存 |

---

## 附录：关键源码文件索引

| 框架文件 | 作用 |
|---------|------|
| `deerflow/agents/lead_agent/agent.py` | 内置 lead_agent 工厂（开发参考） |
| `deerflow/agents/lead_agent/prompt.py` | 内置 system prompt 模板（开发参考） |
| `deerflow/agents/thread_state.py` | ThreadState 定义（必须继承） |
| `deerflow/agents/middlewares/tool_error_handling_middleware.py` | `build_lead_runtime_middlewares()` 入口 |
| `deerflow/skills/storage/local_skill_storage.py` | Skills 扫描逻辑（理解加载机制） |
| `deerflow/tools/tools.py` | `get_available_tools()` 工具加载器 |
| `deerflow/agents/factory.py` | `create_deerflow_agent()` SDK 入口 |
| `skills/custom/` | 自定义 Skills 存放目录 |
| `config.yaml` | Agent 工具注册 |
| `langgraph.json` | Agent 入口注册 |
