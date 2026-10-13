---
name: operator-development
description: 在新增、修改、重构或审查 Operator 时执行检索、边界判定、契约优先实现、验证和治理留痕。
---

# Operator Development

## Trigger

当任务涉及 Operator 实现、公共契约、依赖、状态、随机性、运行环境、版本、生命周期、manifest、快照或审查时使用本 Skill。

## Non-goals

本 Skill 不批准公共化、例外、兼容性或生命周期；不替代 CI、领域专家验证或 Owner 审批。

## Phase 0: Classify the Change

先区分：

- 私有实现调整；
- 公共 Operator 新增；
- 公共 Operator 兼容扩展；
- 破坏性版本变更；
- 计算目标或结果语义变化；
- 仅需 Tool 组合；
- 审查或验收。

读取 `standards/operator/load-map.yaml`。按当前阶段和条件读取规则 ID 对应章节，不得在任务开始时加载所有可能相关的模块。

需要任务级提示词时按任务选用 `prompts/operator-review.md` 或 `prompts/operator-development.md`；Codex 可额外读取 `references/operator-codex-usage.md`。提示词不能替代本 Skill 或规范正文。

## Phase 1: Discover Before Coding

读取 manifest、相关 `OperatorSpec`、`RegistryRecord`、批准快照、最近变更记录和真实调用方。

执行 `.agents/skills/operator-development/references/discovery-procedure.md`，形成主要候选与决策：

`reuse | compose_in_tool | compatible_extend | new_major_version | new_operator | blocked`

没有决策前不得开始公共实现。

## Phase 2: Establish the Boundary

验证能力是否具有单一稳定计算目标、显式内存输入、无业务编排、无外部 I/O、可独立测试和可由 Tool 直接消费的计算结果。

新增公共 Operator 时先填写 `templates/operator/operator-boundary-card.yaml`。公共化收益不高于治理成本时保持私有。

## Phase 3: Contract First

修改实现前先创建或更新：

- `OperatorSpec`：计算契约；
- `RegistryRecord` 候选：治理分类与批准状态；
- `OperatorChangeRecord`：决策、影响和验证计划。
- `operator-test-evidence`：基础、能力、风险和变更类型测试的证据位置。

不得通过 docstring、类型注解、测试或实现细节补写 `OperatorSpec` 中缺失的语义。

## Phase 4: Implement

执行 `.agents/skills/operator-development/references/implementation-procedure.md`。

实现必须遵守 `OperatorSpec.public_api` 声明的统一调用协议。Adapter、源码路径和实际绑定只记录在自动生成的 `ImplementationFacts` 中；Adapter 只做调用映射、类型桥接和受控适配，不得引入算法选择、业务流程或未声明默认值。持久化状态必须填写可信格式、状态元数据、失败原子性和 alias 语义。

## Phase 5: Verify

执行基础契约测试，并根据 `capabilities`、`risk_tier` 和变更类型读取 `standards/operator/capability-test-matrix.yaml` 中的触发测试。只在进入对应阶段时读取相应规则。

兼容性必须与上一批准 `contract_snapshot` 比较，不能只比较 Python signature。

执行 `automation/check_operator_metadata.py` 校验候选 Spec、Registry、测试证据和 ChangeRecord，并先执行 `python scripts/opcheck.py check --stage all` 校验当前实现边界与生成物；确需刷新生成物时显式执行 `python scripts/opcheck.py generate`，审查差异后再次 check。真实仓库的类型检查、运行期契约测试、科学验证和 Tool 回归仍按项目 CI 执行。

## Phase 6: Record and Review

执行 `.agents/skills/operator-development/references/review-procedure.md`，生成：

- manifest 和快照候选；
- 完整 `OperatorChangeRecord`；
- `operator-test-evidence` 和 metadata checker 结果；
- `PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED`；
- 尚缺证据、审批和未解决风险。

## Fail-closed Rules

以下情况必须 `blocked`：

- 缺少权威事实，无法判断边界或兼容性；
- 需要 Coding Agent 自行批准例外、stable、deprecated 或 removed；
- 科学关键能力缺少独立可追溯证据；
- 持久化状态缺少兼容和不可信状态拒绝测试；
- 破坏性变化没有迁移路径或调用方影响分析。
