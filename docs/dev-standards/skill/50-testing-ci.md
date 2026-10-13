# Skill 测试、Eval、CI 与验收

### SKILL-TST-001 — Trigger 正负例 eval

公共 Skill MUST 测试正向触发、相邻任务负向不触发和边界表达。只验证正文执行而不验证 discovery 不能证明 Skill 可用。

### SKILL-TST-002 — Tool routing eval

固定或动态 Tool 选择必须覆盖主要输入条件、required Tool 缺失、版本不兼容和错误传播；不得只测 happy path。

### SKILL-TST-003 — 渐进加载与引用完整性

测试必须验证所有声明 reference/script/asset 存在、关键 reference 可从 SKILL.md 一层定位、未触发资源不会被强制加载。

### SKILL-TST-004 — Script 行为测试

存在 scripts 时必须测试代表性正常、非法输入和失败路径，并检查禁止的网络/secret/高层依赖。

### SKILL-TST-005 — 副作用只能经 Tool

使用 mutating/security-sensitive Tool 的 Skill 必须验证调用经过 Tool/Runtime confirmation 和权限路径；不得用本地 script 或直接 SDK 替代。

### SKILL-TST-006 — 真实任务回归

Stable Skill 或非 `new` 公共变更 MUST 至少有一个真实 Agent/Workflow/用户任务回归，验证触发、Tool 选择和输出仍满足调用方。

### SKILL-CI-001 — 可机器判定项自动检查

frontmatter、Rule ID、资源引用、文件布局、脚本依赖、生成事实、Capability tests、snapshot 和上下文指标 MUST 进入 skillcheck/CI。

### SKILL-CI-002 — 语义问题人工审查

任务方法是否值得公共化、trigger 是否语义合理、动态 Tool 选择是否符合产品策略、Major 是否可接受和 lifecycle 晋级由人工负责。

### SKILL-CI-003 — 结构化验收

Skill checker 输出 `PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED` 和 Rule ID 证据。机器通过但缺真实任务或审批时不得宣布 stable。

### SKILL-META-001 — Rule ID 与机器材料可解析

所有规则必须在唯一 canonical section 出现，并被 load-map 路由；Schema、template、Capability matrix 和 eval 引用不得出现未知 ID。
