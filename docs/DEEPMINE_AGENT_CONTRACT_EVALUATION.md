# DeepMine Coding Agent 开发契约评估报告

> **评估对象**：`deepmine-coding-agent-control-system-v1.1/`（深脉 Coding Agent 可执行开发标准 V1.1）
> **评估基准**：DDProcessing / DeerFlow 现有 agent 代码（harness 框架层 + DD 业务层）
> **评估日期**：2026-08-11
> **评估方法**：契约包全文通读 + 现有代码逐文件比对（只读调研，未修改任何代码）

---

## 核心结论（TL;DR）

| 问题 | 结论 |
|---|---|
| **架构分层是否契合** | ✅ 高度契合。`app/ddprocessing/operators\|tools\|schemas\|repositories` + `skills/` + middleware 链与契约的 `operator→tool→skill→workflow→agent` 五层**同构**，落地不需要重写架构 |
| **契约机制是否可填充** | ⚠️ 部分可填充。算子/工具/skill 已有大量可被契约吸收的素材（纯函数算子、Pydantic schema、rule_id 错误码、confirmation 流、dataset 版本），但**所有治理机制（Spec/Registry/ChangeRecord/Manifest/TestEvidence/生命周期/审批）完全缺失**，需从零补齐 |
| **能否真正指导 AI 编码** | ✅ 契约的"渐进加载 + 固定决策枚举 + 契约先行 + 生成事实 + blocked"机制对 AI 编码非常有效，尤其对"防重复建设"价值巨大；**但契约对 harness 层（20+ 中间件、LLM 状态、流式、MCP）覆盖不足** |
| **按契约重开发会带来哪些提升** | 6 大类实质提升（见第 3 节），其中最突出的是：消除 6 个同质 `web_search`、强制科学数值验证、防 AI 越权 |

**一句话**：这是一份"治理哲学完全正确、结构完整、机制成熟"的契约，对 DD 业务层（operator/tool/skill）是**高价值、可直接落地**的；对 harness 框架层（middleware/runtime）是**结构性失配**的——契约没有 workflow 正式层，而中间件链恰是本项目复杂度最高、最需要治理的地方。

---

## 第 1 节 现状盘点：现有代码的真实结构

### 1.1 五层在现有代码中的实际对应物

| 契约层 | 现有代码 | 关键证据 |
|---|---|---|
| **Operator** | `backend/app/ddprocessing/operators/*.py`（9 个文件，纯 pandas 计算） | `aggregation.py`、`quality_rules.py`；`operators/__init__.py` 明确写着"尽量保持纯函数风格，只负责具体计算，不直接处理 Agent 对话、用户确认或持久化" |
| **Tool** | `backend/app/ddprocessing/tools/*.py`（10 个 @tool 文件，编排 operator+repository） | `statistics.py` 中 `aggregate_geological_data_tool` 调用 `execute_groupby_aggregation` + `load_dataset` |
| **Skill** | `skills/custom/ddprocessing/` 5 个业务技能 | `statistics/SKILL.md`、`data-ingestion/SKILL.md`，含 frontmatter（name/description/allowed-tools）+ workflow + output format + constraints |
| **Workflow** | middleware 链（20+ 个）+ `runtime/runs`（中断/恢复/回滚）+ `subagents/executor`（异步/超时/取消） | `agents/lead_agent/agent.py` 的 `build_middlewares`；`runtime/runs/worker.py` 的 `interrupt_before`/rollback |
| **Agent** | `agents/lead_agent`（create_agent 工厂 + prompt 模板） | `agents/lead_agent/agent.py` |

### 1.2 Operator/Tool/Skill 三层"契约机制成熟度"盘点

对照契约要求的 12 项治理机制：

| 契约机制 | 现有状态 | 差距 |
|---|---|---|
| OperatorSpec（operator_id/契约/错误/状态/复现/执行档） | ❌ 无 spec 文件，只有 docstring | 大 |
| ToolSpec + Contract Schema | ⚠️ **DD 层已有**：`schemas/quality.py` 等是带 validator 的 Pydantic 契约，且带 `rule_id`（SAMPLE_LENGTH_001）；**harness 工具层完全没有** | 中 |
| RegistryRecord（owner/生命周期/审批） | ❌ 无 | 大 |
| ChangeRecord | ❌ 无 | 大 |
| ImplementationFacts（自动生成） | ❌ 无 | 大 |
| Manifest（发现入口） | ❌ 无；发现靠 `config.yaml tools[]` 平铺 + grep | 大 |
| Contract snapshot / 版本兼容 | ⚠️ 有 dataset `new_version` 递增，无算子/工具的契约快照 | 中 |
| 稳定错误码 | ⚠️ **DD 有雏形**（`rule_id` 编码）；harness 无错误码枚举，靠文本子串匹配 | 中 |
| TestEvidence 结构化 | ⚠️ 有测试文件，但无"能力→测试"映射 | 中 |
| Capability 触发测试 | ❌ 无 | 大 |
| 生命周期（experimental/stable/deprecated） | ❌ 无 | 大 |
| 人机审批边界（blocked） | ❌ 无；AI 可改任何公共能力 | 大 |

**关键发现**：本项目实际是"**三层职责分离正确 + 治理机制全部空白**"的中间态。架构哲学与契约一致，但契约要求的机器可验证工件体系完全未建立。

---

## 第 2 节 问题 1：契约的可用性

### 2.1 结构是否完整？（分层 vs 机制）

**分层结构：完整且契合。** 契约五层与现有代码同构，且契约本身自洽——它对自己也有治理（meta-standard 管规则自身、StandardChangeRecord 管标准变更、forward eval 管行为一致性、8 类 enforcement + 4 态结果管执行责任）。很少有开发契约能做到"对标准本身的管理"这个完整度。

**但存在一个结构性失配：契约没有 workflow 正式层标准，而中间件链恰是核心复杂度所在。**

- 契约明确说"V1.1 暂不新增 Workflow/Agent 正式层标准"。
- 而 20+ 中间件是**"插件式 hook 链"而非契约化的 workflow**：它们横跨 tool（DanglingToolCall 修复、ToolOutputBudget 截断）/workflow（TodoMiddleware 的 `jump_to:"model"` 重入、run 的中断/回滚）/agent（Clarification 交互、Title 决策、LLM 错误回退文案）三层。
- 若强行套用契约，会产生**"分层归类困境"**：例如 `tool_error_handling_middleware.py` 算 Tool 职责还是 Workflow 职责？契约没有答案。
- 同样未被契约覆盖的还有：**LLM 会话状态**（ThreadState/messages/todos）、**流式 token**、**MCP 集成**、**subagent 编排**、**prompt 注入**。契约的 Operator/Tool 假设是"处理已加载内存对象"，对这类 I/O/交互密集型组件不适用。

### 2.2 内容是否全面？（契约 vs 项目真实需求）

**覆盖得很好的方面：**

- **科学/数值验证**（OP-SCI、OP-TST）——对地质数据处理价值极高。样长加权平均品位、矿化段合并、8 条质控规则都是"决定业务正确性"的数值逻辑，契约要求独立可追溯验证证据（权威软件对照/文献公式），直击当前测试仅 1 个文件（`backend/app/ddprocessing/tests/test_merge_intervals.py`）的薄弱点。
- **契约先行 + 生成事实分离**——防止 AI 只写实现、不写契约，且防止 AI 手工篡改生成物。
- **blocked 机制与审批边界**——限制 AI 自主公共化/改生命周期。

**覆盖不到/超出定位的方面（不构成缺陷，但要意识到）：**

- 前端/API 层（`app/gateway/routers`）、IM 渠道（`app/channels`）、部署运维——契约定位是"agent 能力开发"，不覆盖这些是合理的。
- 配置系统（`config.yaml` 的 `tools[]` 注册、`tool_groups`）的治理——契约的 Tool 是"独立业务目标"，而当前工具注册是"按 group 装配"，两者语义不完全对齐。

### 2.3 能否真正指导 AI 编码工具？（机制层评估）

这是契约最出彩的部分，且**在项目里能找到正反面案例**：

| 契约机制 | 对 AI 编码的具体价值 |
|---|---|
| **渐进加载**（root AGENTS → 目录 AGENTS → Development Skill → load-map → Rule ID 分段读） | 避免把 209 条规则一次灌进上下文。当前 `CLAUDE.md` 巨大、system prompt 里塞满 skill 元数据+工具清单，正是契约要解决的痛点 |
| **固定决策枚举**（reuse/compose/compatible_extend/new_*/blocked，顺序不可跳） | **防重复建设**。已有 6+ 个 provider 注册同名 `web_search`（tavily 裸 list、ddg dict，返回格式分叉），正是"AI 无视已有能力直接新建"的实例——`tools/tools.py` 靠按 name 字符串去重 + issue #1803 运行时告警兜底。契约的 manifest-first（新建前先查能力清单）+ 决策枚举从机制上消灭这类问题 |
| **契约优先 + ImplementationFacts 自动生成** | `clarification_tool.py` 是占位实现、真实行为在 middleware 里；`statistics.py` 直接以字符串字面量硬编码状态键（如 `runtime.state["thread_data"]["outputs_path"]`，不经过类型化常量的键名即"魔法字符串"）——这些都说明"声明的契约"与"源码事实"分离。契约要求源码事实自动生成并校验一致性，直接封死这类脆弱点 |
| **Capability 触发测试矩阵** | 防止 AI"关闭真实 capability 逃避测试"（`TOOL-CAP-001`/`TOOL-TST-002`）。当前"工具无测试证据也能注册"会被堵死 |
| **blocked + 人工审批** | 当前 `setup_agent`/`update_agent` 允许 AI 在对话中直接改 SOUL/config；契约要求公共化/生命周期/破坏性变更必须人工批准 |

**可用性结论**：契约机制对 AI 编码的约束是**有效且可执行的**（checker 真能跑、能阻断），对"已有大量算子+工具"的仓库尤其能解决"重复建设"这个最高频的 AI 编码问题。但它本质是"**增量开发治理框架**"，假设已有清晰的五层架构——而这恰是本项目的现状，所以适配度高。

---

## 第 3 节 问题 2：按契约重新开发的提升

以下每条都基于现有代码的具体证据。

### 提升 1：消灭"同质异构"重复能力（最大、最直接）

**现状**：`community/` 下 tavily/exa/firecrawl/brave/serper/searxng/infoquest/browserless 都实现 `web_search`/`web_fetch`，返回结构分叉（`tavily/tools.py` 裸 list + `snippet` vs `ddg_search/tools.py` dict + `content`），靠 config 单选 + 名称去重拼装。
**契约提升**：ToolSpec + 统一 Contract Schema 强制一个 `web_search` 抽象 + 单一返回 schema；manifest-first 让 AI 开发第 N 个搜索工具时先检索到已有 6 个 → 走 `reuse/compatible_extend` 而非 `new_tool`。

### 提升 2：纯函数下沉 Operator，边界显式化

**现状**：`sandbox/tools.py` 同时混着纯函数（`replace_virtual_path`、`mask_local_paths_in_output`、路径校验）和 `@tool` 编排（`bash_tool`）；`present_file_tool.py` 的 `_normalize_presented_filepath`、`ddg_search` 的 `_infer_wikipedia_region`、`jina_ai` 的 `_coerce_*` 都是藏在工具里的纯计算。
**契约提升**：OP-BND 系列强制这些下沉为可独立命名、独立测试的 Operator。`app/ddprocessing/operators/` 已经是正确示范，只需把 harness 层的同类纯函数收编进来。

### 提升 3：稳定错误码体系

**现状**：无统一错误码。LLM 错误靠 `_RETRIABLE_STATUS_CODES` 文本子串匹配（`llm_error_handling_middleware.py`），工具错误靠 `"Error:"` 前缀，sandbox 有类型化异常但出口拍平成字符串。
**契约提升**：OP-ERR/TOOL-ERR 强制类型化错误 + 稳定机器错误码。**已有雏形**——`schemas/quality.py` 的 `rule_id`（SAMPLE_LENGTH_001）+ `QualityIssueLevel`（fatal/high/medium/low）就是契约理想形态的缩影，可以原样扩展成完整错误码体系。

### 提升 4：科学/数值独立验证（对地质数据是刚需）

**现状**：DD 算子（样长加权平均品位、矿化段合并、质控规则分级）有大量领域数值逻辑，但 `backend/app/ddprocessing/tests/` 下只有 `test_merge_intervals.py` 一个文件，无独立可追溯验证证据；community 工具大多无单测。
**契约提升**：OP-SCI-001 要求 stable 前有权威软件对照/公开基准/文献公式验证，OP-TST 要求数值容差/统计测试。对"决定业务正确性"的质控规则，这是从"看起来对"到"可证明对"的质变。

### 提升 5：版本化、生命周期与调用方影响分析

**现状**：算子/工具无版本、无 lifecycle、无 ChangeRecord；只有数据集有 `new_version`。AI 改算子时无兼容性基线可比较。
**契约提升**：兼容性基于 approved snapshot 全维度比较；改算子先判定 `compatible_extend vs new_major_version vs new_operator`（OP-VER-002/003/004）；breaking change 必须提供迁移路径 + 真实调用方回归（OP-TST-003/TOOL-TST-003）。

### 提升 6：防 AI 越权 + 结构化测试证据

**现状**：AI 可自由改任何公共能力，无审批边界；工具注册无需测试证据。
**契约提升**：blocked 机制 + 人工审批；能力测试矩阵（capability-test-matrix）让"声明能力就必须有对应测试证据"成为硬门槛，AI 无法靠关闭 capability 或吞异常逃逸。

---

## 第 4 节 诚实的局限与落地建议

### 局限（契约对项目的不适配点）

1. **harness 层（中间件/运行时/流式/LLM 状态）结构性失配**：契约没有 workflow 正式层，而中间件链恰恰最需要治理。强行套用会导致分层归类困境，或把 20+ 中间件硬塞进"Tool/Agent"两层造成负担。
2. **治理成本对小型/私有能力是净负担**：对 40+ 算子工具全部要求 OperatorSpec+Registry+ChangeRecord+TestEvidence，工作量巨大。契约自己也承认（"私有逻辑不承担全部公共治理成本" + 渐进式三阶段）。
3. **AI 编码吞吐下降**：每个公共变更要多产出大量结构化工件 + 过 checker + 等人审批。这是"治理价值 vs 开发速度"的权衡，需要在"Shadow 阶段"（checker 全量运行但不阻断的试运行期）实测后再定门禁强度。

### 落地建议（按契约自带的渐进策略）

1. **第一优先：DD 业务层（`app/ddprocessing/`）做试点**——它已经是正确的 operator/tool/skill 分层，从 Shadow 阶段开始：给 9 个 operator 补 OperatorSpec（docstring 里已有 goal/errors，转写成本低）、给工具补 ToolSpec + 复用现有 Pydantic schemas、把 5 个 SKILL.md 补 SkillSpec 字段。这层收益最高、风险最低。
2. **第二优先：统一 `web_search` 类同质工具**——这是重复建设重灾区，契约收益最立竿见影。
3. **暂缓：harness middleware/runtime**——等契约补齐 workflow 层标准（或用 `subagents/status_contract.py` 的"共享 JSON fixture + 值域枚举 + 双向测试"模式自建一个 workflow 契约）再治理。
4. **门禁分级**：第一阶段只对"新增公共能力"启用 MUST 阻断，历史算子/tool 先 Shadow 跑 checker 形成 backlog，不一次性把历史问题变阻断墙。

---

## 附录 A：评估中引用的关键代码位置

| 位置 | 说明 |
|---|---|
| `backend/app/ddprocessing/operators/` | 纯函数算子层（契约 Operator 层对应物） |
| `backend/app/ddprocessing/tools/` | @tool 编排层（契约 Tool 层对应物） |
| `backend/app/ddprocessing/schemas/quality.py` | 结构化 Pydantic 契约 + rule_id 错误码雏形 |
| `backend/app/ddprocessing/repositories/confirmation_repository.py` | confirmation 持久化 + TTL + 一次性消费（契约 confirmation 语义雏形） |
| `skills/custom/ddprocessing/` | 5 个 DD 业务技能（契约 Skill 层对应物） |
| `backend/packages/harness/deerflow/agents/lead_agent/agent.py` | Agent 工厂 + middleware 链装配 |
| `backend/packages/harness/deerflow/agents/thread_state.py` | 图状态 schema + reducer（无版本/无迁移） |
| `backend/packages/harness/deerflow/tools/tools.py` | 工具装配：反射加载 + 名称去重 + 运行时告警 |
| `backend/packages/harness/deerflow/community/` | 12 个搜索/抓取 provider（6+ 个同名 web_search） |
| `backend/packages/harness/deerflow/sandbox/tools.py` | 纯函数与 @tool 编排混布（Operator 下沉靶子） |
| `backend/packages/harness/deerflow/skills/` | Skill 解析/安全/安装/工具策略（无版本/生命周期/Trigger 正负例） |
| `backend/packages/harness/deerflow/agents/middlewares/` | 20+ 中间件（契约 workflow 层缺口） |
| `backend/packages/harness/deerflow/subagents/status_contract.py` | 全仓唯一"跨层契约一等公民"范例 |

## 附录 B：评估局限

- 本次为静态只读评估：未运行 checker、未做 AI 编码实测、未评估契约各 checker 在本仓库实际跑起来的误报率。
- "有效性"部分基于对照推断，**未经过真实重开发验证**——建议以 `app/ddprocessing/` 试点层做一次 Shadow 期实测后再定论。
