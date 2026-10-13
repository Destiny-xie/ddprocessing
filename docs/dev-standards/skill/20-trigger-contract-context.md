# Skill 触发、契约与上下文

### SKILL-DIS-001 — Skill Manifest first

新增 Skill 前 MUST 先检索 Skill Manifest/Registry、已有 Tool 组合和上层调用方，再决定是否需要公共 Skill。

### SKILL-DIS-002 — 充分检索闭环

检索至少覆盖任务目标语义、输入输出、触发条件、Tool 依赖、已有 Skill、Workflow、Agent prompt 中重复方法和 lifecycle/replaced_by。不得仅按 Skill 名称判断重复。

### SKILL-DIS-003 — 固定决策枚举

公共实现前必须得到：`reuse | extend_existing | new_major_version | new_skill | keep_in_agent | move_to_operator | move_to_tool | move_to_workflow | private_method | blocked`。

### SKILL-CTR-001 — SkillSpec 为任务契约事实源

SkillSpec MUST 定义稳定 task_goal、non_goals、输入上下文、输出要求、触发、Tool 依赖/选择、资源策略、失败策略和 Capability。SKILL.md 负责执行控制，不得成为第二份详细合同。

### SKILL-TRG-001 — Frontmatter description 是发现入口

公共 SKILL.md frontmatter MUST 只包含 `name` 和 `description`；description 必须说明 Skill 做什么以及何时触发。不能把关键触发条件只写在正文，因为正文只在 Skill 已被选择后加载。

### SKILL-TRG-002 — 正向与负向触发边界

SkillSpec MUST 同时记录代表性的 positive_examples 与 negative_examples，以约束触发召回和误触发。过度宽泛 description 属于契约缺陷。

### SKILL-CTR-002 — 输入上下文显式

Skill 必须声明执行所需用户输入、仓库事实、文件、Tool 结果或其他上下文。缺失 required context 时不得通过猜测补齐关键事实。

### SKILL-OUT-001 — 输出合同显式

SkillSpec MUST 定义完成结果、必要证据、结构或可接受输出约束。仅写“完成任务”“给出结果”等不可验收描述不构成稳定输出合同。

### SKILL-CTX-001 — SKILL.md 是控制面

SKILL.md 只保留启动所需流程、硬约束、路由和资源入口；详细背景、长规则、示例库和领域知识移入 references。

### SKILL-CTX-002 — 渐进加载

Skill 必须只在当前步骤需要时读取 supporting resources。不得在启动时无条件加载全部 references、assets 或脚本源码。

### SKILL-CTX-003 — Entry point 保持紧凑

SKILL.md SHOULD 控制在约 500 行以内。超过该规模时 Coding Agent 必须优先拆分 references；若确有必要保留，ChangeRecord 中说明上下文收益和成本。

### SKILL-CTX-004 — References 保持一层可达

所有执行所需 reference SHOULD 可从 SKILL.md 直接定位；不得构建深层引用链让 Agent 依赖多跳探索才能发现关键规则。

### SKILL-CTX-005 — 不复制下层合同

SKILL.md 和 references MUST NOT 复制 ToolSpec/OperatorSpec 的完整合同。只引用稳定 ID、所需版本范围和任务级映射，避免 lower-layer 规则漂移。

### SKILL-CTX-006 — 上下文预算是验收指标

Skill review 必须检查启动上下文、条件加载和重复内容。若一个 Skill 每次都要求加载大量与当前任务无关材料，应拆分 Skill 或优化路由，而不是持续扩大 prompt。
