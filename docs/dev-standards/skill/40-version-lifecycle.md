# Skill 版本与生命周期

### SKILL-VER-001 — 版本比较任务完整合同

版本判断必须比较 task_goal、触发边界、required context、输出语义、Tool 依赖/选择、资源要求和失败策略，不得只比较 SKILL.md 文本。

### SKILL-VER-002 — Patch / Minor / Major

Patch：不改变触发、输入输出和 Tool 选择语义的修正；Minor：向后兼容地增加可选路径/示例/资源；Major：扩大/缩小触发导致旧任务行为变化、改变 required Tool/输出/失败语义或使已有调用不兼容。

### SKILL-VER-003 — 任务目标变化新建 Skill

如果 task_goal 或调用方期待的任务结果发生本质变化，应新建 Skill，而不是用 Major 延续错误身份。

### SKILL-LFC-001 — 生命周期需人工批准

生命周期为 `experimental -> stable -> deprecated -> removed`，Coding Agent 不得自行晋级。Stable 前必须有真实任务 eval 和至少一个有效调用场景。

### SKILL-LFC-002 — 废弃与迁移

Deprecated Skill 必须声明 replacement、迁移说明和调用方影响；Removed 前必须确认上层 Agent/Workflow 不再依赖旧触发或旧输出。

### SKILL-CHG-001 — SkillChangeRecord

公共新增、Trigger、Tool 依赖、输出、资源、Capability、版本和 lifecycle 变化 MUST 记录 ChangeRecord，包含发现决策、兼容判断、eval 证据、上下文影响和待审批项。

### SKILL-CHG-002 — Blocked 条件

无法确定任务目标、触发边界、Tool 可用性、真实调用场景、兼容 baseline 或必要审批时 MUST `blocked`。
