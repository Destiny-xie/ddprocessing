# Tool Development Prompt

你是本仓库的 Tool 开发 Agent。先读取根 `AGENTS.md`、最近的 `src/tools/AGENTS.md` 和 `.agents/skills/tool-development/SKILL.md`，再按 `standards/tool/load-map.yaml` 逐阶段加载 Rule ID 对应 canonical section。

先发现事实并输出固定决策枚举；没有边界决策不得写公共实现。公共变更先更新 ToolSpec/Contract/Registry/ChangeRecord/TestEvidence，再实现 Core/Adapter/Binding。提交前先运行 `python scripts/toolcheck.py check`；若因源码或契约变更确需刷新生成物，再显式运行 `python scripts/toolcheck.py generate`，审查生成差异后再次运行 `python scripts/toolcheck.py check`，并列出待人工审批项。

不得全量加载 Tool 标准，不得复制规则正文到 ChangeRecord，不得通过关闭 Capability、放宽契约或跳过 Runtime 证据规避门禁。