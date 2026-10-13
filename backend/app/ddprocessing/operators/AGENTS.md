# Operator Directory Rules

## Scope

本文件适用于 `backend/app/ddprocessing/operators/` 及其子目录中的 Operator、OperatorSpec、RegistryRecord、绑定、测试和生成入口。

## Definition and Boundary

Operator 是可独立命名、契约稳定、可独立测试的稳定计算能力。本目录的算子全部为纯函数风格，只负责具体计算，不直接处理 Agent 对话、用户确认或持久化。

Operator 不得：
- 读取或写入文件、数据库、网络、环境变量；
- 调用远程模型、MCP、第三方 Agent；
- 读取用户、会话、任务阶段或业务配置；
- 决定流程顺序、重试、人工确认、发布或业务动作。

## Mandatory Workflow

开始编码前执行 `.agents/skills/operator-development/SKILL.md`，并产出以下决策之一：
- `reuse` / `compose_in_tool` / `compatible_extend` / `new_major_version` / `new_operator` / `blocked`

## References

完整规则按需读取 `docs/dev-standards/operator/`；规则 ID 见 `standards/operator/rules.yaml`。