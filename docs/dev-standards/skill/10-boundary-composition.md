# Skill 边界与 Tool 编排

### SKILL-BND-001 — 单一可复用任务方法

Skill 必须围绕一个可复用任务目标/方法组织。它可以包含若干短程步骤和条件选择，但这些步骤共同服务同一任务结果。

### SKILL-BND-002 — 业务动作必须经 Tool

Skill MUST NOT 自己实现数据库、文件系统业务访问、网络请求、发布、修改、删除、通知等业务动作；这些能力必须调用受治理 Tool。

### SKILL-BND-003 — 算法不得藏在 Skill

稳定算法、模型、转换、检测和科学计算 MUST 位于 Operator，并通过 Tool 暴露给 Skill；Skill MUST NOT 复制 lower-layer 算法实现。

### SKILL-BND-004 — 长期流程上移 Workflow

若任务正确性依赖跨调用等待、checkpoint、恢复、补偿、定时、循环状态或多个阶段的持久化推进，MUST 上移 Workflow。

### SKILL-BND-005 — 开放式目标规划留给 Agent

Skill 不负责开放目标分解、长期策略选择或无边界自我迭代。若每次执行都需要重新定义任务目标而非选择稳定方法，应留在 Agent。

### SKILL-BND-006 — 代码依赖单向

Skill MAY 依赖 Tool 和本 Skill 的本地资源，MUST NOT 导入 Workflow/Agent 实现。Skill 默认 MUST NOT 直接依赖 Operator 公共入口。

### SKILL-COMP-001 — 动态 Tool 选择属于 Skill

当同一任务目标需要根据输入条件选择不同 Tool、参数模板或短程执行路径时，Skill MAY 定义明确选择条件；选择标准必须可审查，不得隐藏在自由文本推理中。

### SKILL-COMP-002 — Tool 依赖完整声明

公共 Skill 使用的 Tool MUST 在 SkillSpec 声明 `tool_id`、版本范围、用途、required 和选择条件/角色。不得依赖未登记 Tool 或 private helper。

### SKILL-COMP-003 — Skill 不绕过 Tool Runtime

Skill 调用 mutating/security-sensitive Tool 时 MUST 使用 Tool 暴露的 Runtime 契约；不得通过脚本、直接 SDK 或提示词绕过权限、confirmation、retry、audit。

### SKILL-COMP-004 — Tool 不可用时显式失败或降级

Required Tool 缺失、版本不兼容或 Runtime 能力不可用时，Skill 必须按照 SkillSpec 定义 `blocked` 或已声明降级路径，不得静默换用语义不同的 Tool。

### SKILL-COMP-005 — 短程步骤不形成隐藏状态机

Skill 内的步骤只允许在单次任务上下文中推进；不得依赖隐藏跨调用状态、后台等待或隐式恢复。需要这些语义时上移 Workflow。
