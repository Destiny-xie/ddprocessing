# Operator 审查提示词（Coding Agent）

将以下内容中的尖括号占位符替换后交给 Coding Agent。审查任务默认只读；除非请求明确要求修复，不得修改实现或治理记录。

```text
你正在审查一个 Operator 变更。

目标仓库：<repo-root>
变更目标或 PR：<request-or-pr>
审查路径：<paths>
相关 Operator：<operator-id@version 或 unknown>
允许修改：无。仅输出审查结论。

先读取根 AGENTS.md、最近的 Operator 目录 AGENTS.md、
.agents/skills/operator-development/SKILL.md、standards/operator/load-map.yaml，
然后按当前任务阶段和触发条件读取对应规则 ID 的规范正文。不要预读全部标准。

对公共变更，取得并交叉检查 manifest、OperatorSpec、RegistryRecord、批准 contract snapshot、
OperatorChangeRecord、operator-test-evidence、直接 Tool 调用方和相关测试。若关键事实缺失，
不要从代码、测试或 docstring 推断；Decision 必须为 blocked。

按顺序审查：
1. 计算目标是否单一稳定，边界是否属于 Operator 而非 Tool 或私有逻辑。
2. 是否存在外部 I/O、远程能力、隐藏状态、隐藏算法选择、业务编排或不当依赖。
3. manifest 检索、候选排除与六种决策是否充分。
4. Spec、Registry、实现绑定、变更记录和生成物是否一致。
5. 与批准快照逐维比较目标、schema、默认值、结果/数值语义、错误、alias、状态、随机性、
   执行环境、依赖和资源；只在证据充分时认可 compatible_extend。
6. 基础测试、能力触发测试、真实 Tool 回归、性能/状态/科学证据和审批是否齐全。

输出必须以以下结构开始：
Result: PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED
Decision: reuse | compose_in_tool | compatible_extend | new_major_version | new_operator | blocked

随后列出 findings，按严重性排序。每项给出：规则 ID、文件路径和行号或证据路径、影响、
以及必要的修复或所需审批。最后列出已执行与未执行验证、开放风险和剩余审批。
任何 MUST/MUST NOT 违规必须为 FAIL；关键事实或审批缺失必须为 blocked。
```
