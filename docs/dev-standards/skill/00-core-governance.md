# Skill 核心治理

### SKILL-GOV-001 — 规范等级

Skill 标准使用 `MUST / MUST_NOT / SHOULD / SHOULD_NOT / MAY`，执行含义与元规范一致。

### SKILL-GOV-002 — Coding Agent 权限边界

Coding Agent MAY 创建/修改 SkillSpec、SKILL.md、references、scripts、assets、测试和候选快照，但 MUST NOT 自行批准公共化、架构例外、stable/deprecated/removed 或破坏性变化兼容。

### SKILL-GOV-003 — 一类事实一个权威来源

任务目标、输入输出、Tool 依赖、资源策略和失败策略由 SkillSpec 定义；触发发现投影由 SKILL.md frontmatter description 承担；文件/链接/脚本导入由 ImplementationFacts 生成；治理状态由 RegistryRecord 定义。

### SKILL-GOV-004 — 生成事实不可手工维护

Skill Manifest、ImplementationFacts、contract candidate 和标记 GENERATED 的资源清单 MUST 由 checker 生成。

### SKILL-ID-001 — 稳定 Skill ID

公共 Skill MUST 有全局唯一、无版本号的 `skill_id`。SKILL.md `name` 是运行时发现名，必须与 Registry 中的 entrypoint_name 显式映射，不替代 `skill_id`。

### SKILL-GOV-005 — 公共化准入

只有任务方法重复出现、边界稳定、能显著减少上层 Agent 重复规划且长期复用收益高于维护成本时，才 SHOULD 建立公共 Skill。一次性提示词、项目临时流程或未稳定方法保持私有。
