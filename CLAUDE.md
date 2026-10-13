# Claude Code Entry

@AGENTS.md

本文件仅作为 Claude Code 入口适配。Operator / Tool / Skill 的原生 Skill 发现位于 `.claude/skills/`，其内容只引用 `.agents/skills/` 的 canonical procedure。确定性阻断由 `.claude/settings.json` hooks 执行；本文件不得复制或改写 Rule 语义。

## 仓库特有引导

本项目基于 DeerFlow 框架，后端代码位于 `backend/`，包含 Gateway API、Agent 运行时、工具系统和业务技能。项目特定开发指令、命令和架构说明见 `backend/CLAUDE.md`。
