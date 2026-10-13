# Tool 标准模块索引

本目录是 Tool 规范性正文的唯一来源。Coding Agent 不应从旧 L0/L1/L2 文档复制规则；常驻规则和 Development Skill 只引用这里的 Rule ID。

| 文件 | 主要内容 |
|---|---|
| `00-core-governance.md` | 规范等级、事实源、身份、治理权限 |
| `10-boundary-architecture.md` | Tool 成立条件、Core/Adapter/Binding、分层依赖 |
| `20-discovery-contract.md` | 发现、决策、ToolSpec、契约、错误、Capability |
| `30-runtime-security-state.md` | Runtime、安全、副作用、重试、状态、Artifact、Streaming |
| `40-version-lifecycle.md` | 兼容、版本、生命周期、ChangeRecord |
| `50-testing-ci.md` | baseline/Capability tests、真实调用方、CI、验收 |

规则编号使用 `TOOL-<GROUP>-NNN`。机器索引见 `standards/tool/rules.yaml`，阶段/条件路由见 `standards/tool/load-map.yaml`。
