---
name: tool-development
description: 在新增、修改、重构或审查 Tool 时执行发现复用、分层边界、契约优先实现、Runtime/副作用治理、Capability 测试、兼容比较和发布留痕。
---

# Tool Development

## Non-goals

本 Skill 不批准公共化、架构例外、生命周期、权限扩大或破坏性变化兼容；不替代 Runtime 集成测试、领域验证或 Owner 审批。

## Phase 0: Classify

识别 create/extend/refactor/review、公共/私有范围、Capability、生命周期、风险和变更类型。读取 `standards/tool/load-map.yaml`，逐阶段解析 Rule ID；不得开始时加载全部 Tool 标准。

## Phase 1: Discover Before Coding

执行 `references/discovery-procedure.md`，读取 Tool Manifest、Registry、批准 snapshot、相似 Tool、Operator 依赖和真实 Skill/Workflow/API 调用方。形成固定决策枚举之一。

## Phase 2: Establish Boundary

验证一个稳定业务目标，明确哪些逻辑下沉 Operator、哪些动态组合上移 Skill、哪些长期状态上移 Workflow，并区分 Core / Runtime Adapter / Binding。新增公共 Tool 先填写 `templates/tool/tool-boundary-card.yaml`。

## Phase 3: Contract First

实现前更新 ToolSpec、Contract Schema、Registry 候选、ToolChangeRecord 和 ToolTestEvidence 计划。Capability 必须按真实行为声明；不得关闭真实 Capability 减少测试。

## Phase 4: Implement

执行 `references/implementation-procedure.md`。Core 只处理业务语义和 Operator 映射；Runtime Adapter 处理 I/O、权限、确认、重试、取消、持久化和观测；Binding 只做暴露。

## Phase 5: Runtime and Side-effect Verification

若命中 external_io/mutating/retryable/security_sensitive/streaming/long_running/durable_task 等 Capability，执行 `references/runtime-procedure.md`，并加载全部触发 Rule ID 和 Capability tests。

## Phase 6: Verify and Compare

运行 baseline tests、Capability tests、适用的 caller regression 与 `required_scenarios`。先执行 `python scripts/toolcheck.py check` 验证当前生成物，再执行 `python scripts/scenario_check.py`；只有在源码/契约已确定需要刷新时才显式运行 `python scripts/toolcheck.py generate` 并审查差异。兼容性与上一 approved snapshot 比较完整公共合同。

## Phase 7: Record and Review

执行 `references/review-procedure.md`，输出 `PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED`、Rule ID 证据、未解决风险和待人工批准项。只有 Registry 当前版本已批准时才可由 checker 晋升 snapshot。

## Fail closed

权威事实、checker、Runtime 行为证据、approved baseline、caller regression 或必要审批缺失时必须 `blocked`。
