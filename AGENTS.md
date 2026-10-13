# DeepMine Repository Coding Rules

## Architecture

本仓库采用 `operator -> tool -> skill -> workflow -> agent` 能力分层。该箭头表示能力向上组合；代码依赖方向为 `agent -> workflow -> skill -> tool -> operator`。高层 MAY 依赖低层，低层 MUST NOT 反向依赖高层。

- Operator：稳定、可独立命名、契约化、可独立测试的计算能力。
- Tool：围绕单一业务目标封装 I/O、业务动作、运行治理和 Operator 组合。
- Skill：可复用任务方法，负责 Tool 选择、短程编排、上下文加载和任务级输出约束。
- Workflow：跨阶段、可恢复、可等待、可补偿的流程与状态推进。
- Agent：目标理解、规划、选择、决策和交互。

## Always-on Rules

1. 修改公共能力前 MUST 检索已有实现、Registry、Manifest、历史版本和真实调用方，不得重复建设已有能力。
2. MUST 在写公共实现前完成 layer-specific decision。合法枚举唯一来自 `standards/shared/decision-contract.yaml`；根规则不得创建 `compose`、`new_major`、`new_capability` 等跨层伪枚举。
3. 低层 MUST NOT 依赖高层；跨层职责冲突时优先移动代码，而不是增加例外。
4. 一类事实 MUST 只有一个权威来源；Manifest、ImplementationFacts、contract candidate 等生成物和 approved snapshot MUST NOT 手工修改。
5. 公共变更 MUST 同步更新契约、测试证据和 ChangeRecord。标准本身的变更 MUST 额外提供 StandardChangeRecord 与 forward conformance eval。
6. Coding Agent MAY 生成候选实现、候选契约、候选快照和证据，但 MUST NOT 批准公共化、架构例外、兼容性、权限扩大或生命周期晋级。
7. MUST NOT 通过关闭 Capability、放宽输入、吞异常、删除测试、修改 approved snapshot 或绕过 checker 规避标准。
8. 事实缺失、规则触发但证据缺失、机器检查不可用或必要审批不足时，Verification Result MUST 为 `BLOCKED`；层级决策同时使用该层合法的 `blocked`。CI MUST NOT 先生成新事实再检查以掩盖陈旧生成物。

## Layer Task Routing

- Operator 任务：读取 `backend/app/ddprocessing/operators/AGENTS.md`，执行 `.agents/skills/operator-development/SKILL.md`。
- Tool 任务：读取 `backend/app/ddprocessing/tools/AGENTS.md`，执行 `.agents/skills/tool-development/SKILL.md`。
- Skill 任务：读取 `skills/custom/ddprocessing/AGENTS.md`，执行 `.agents/skills/skill-development/SKILL.md`。
- 修改标准、checker、Hook、adapter、eval 或跨层架构：先用 `standards/shared/meta-load-map.yaml` 加载 Meta Rule，再加载层级规则。

不得在任务开始时全量加载 `docs/dev-standards/`。按相应 `load-map.yaml` 逐阶段读取 Rule ID 对应 canonical section。

## Shared Verification Result

Verification Result 唯一使用 `PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED`。总 Gate MUST 保留最严重的子结果，不得把 `PASS_WITH_CONDITIONS` 汇总显示成 `PASS`。自动化门禁是否允许条件态继续，与完整验收是否要求纯 `PASS`，由显式 gate policy 决定。

## Shared Completion Gate

公共能力提交前至少满足：边界判定、契约一致、ImplementationFacts 当前有效、触发测试有证据、兼容性与批准快照可比较、真实调用方要求已满足、必要人工审批明确。任何一项不能证明时不得声明完成。
