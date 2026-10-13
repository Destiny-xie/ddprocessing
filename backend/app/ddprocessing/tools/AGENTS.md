# Tool Directory Rules

## Scope

适用于 `backend/app/ddprocessing/tools/` 下的 Tool Core、Runtime Adapter、Binding、ToolSpec、RegistryRecord、测试和生成入口。

## Boundary

Tool 是围绕一个稳定业务目标形成的可调用业务能力。本目录的工具通过 `@tool` 装饰器向 Agent 暴露，编排 Operator 和 Repository 完成业务动作。

外部 I/O（数据集加载、确认持久化、报告存档）必须经 Repository 或 Store 适配层。可独立治理的算法必须下沉 Operator。动态多个 Tool 的选择/组合上移 Skill。

## Mandatory Workflow

任何公共 Tool 新增、扩展、重构或审查前执行 `.agents/skills/tool-development/SKILL.md`，先输出以下之一：

`reuse | compose_in_skill | compose_in_workflow | compatible_extend | new_major_version | new_tool | move_to_operator | move_to_skill | move_to_workflow | move_to_adapter_or_binding | blocked`

## References

完整规则见 `docs/dev-standards/tool/`；Rule ID 见 `standards/tool/rules.yaml`。