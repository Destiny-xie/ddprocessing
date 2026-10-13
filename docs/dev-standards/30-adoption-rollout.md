# 标准落地与演进策略

## 不把规范数量等同于上下文数量

当前 active canonical rule 共 230 条：共享 Meta 20、Operator 70、Tool 82、Skill 58；三个正式开发层合计 210 条。Coding Agent 不应一次加载 230 条。根/目录 AGENTS 保留最小硬边界，Development Skill 根据阶段、Capability 和变更类型加载十几条以内的当前决策规则。

## 不把所有规则都写成静态检查

机器只自动判定可重复事实。业务目标、公共化价值、科学语义和架构例外保留人工责任。启发式检查只能产生 review signal，不能自动批准。

## 标准修改本身也要版本化

新增/修改 Rule ID、enforcement、Capability trigger 或 checker 行为时，应记录标准 ChangeRecord，并用现有 eval cases 做 forward test。标准不能通过直接改 Prompt 无记录演进。

## 后续扩展 Workflow / Agent

Workflow 和 Agent 标准不应重新发明结构，应复用同一母版：`AGENTS -> Development Skill -> Canonical Rules -> rules/load-map -> Capability tests -> generated facts -> checker -> approval`。只有层级特有语义不同。

## CI 分阶段启用，不一次性阻断历史代码

接入真实仓库分三阶段：

1. **Shadow**：checker 全量运行但不阻断，用于发现现状、补齐 Spec/Registry/测试证据和误报。
2. **Changed-public-surface gate**：只对新增公共能力、公共契约变更和 touched scope 启用 MUST 阻断；历史债务形成明确 backlog。
3. **Stable gate**：当某层 manifest、snapshot 和 capability tests 覆盖稳定后，再对该层全部公共能力启用强制门禁。

不得因为历史代码暂时不满足新标准而降低新代码门槛，也不得在第一天把全部历史问题变成无法提交的阻断墙。

## Checker 配置属于仓库适配，不属于规范语义

`operator-config.yaml`、`tool-config.yaml`、`skill-config.yaml` 中的真实源码路径、Registry 路径、Runtime binding 和测试命令需要按目标仓库适配。仓库适配 MAY 改路径和集成方式，MUST NOT 改写 Rule ID、规范等级、边界语义或人工审批责任。
