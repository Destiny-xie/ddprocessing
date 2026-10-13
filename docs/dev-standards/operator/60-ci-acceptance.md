# Operator CI、人工审查与验收

## 执行边界

### OP-CI-001 — 可机器判定规则进入自动检查

导入方向、禁止依赖、Spec/schema、生成物一致性、公共导出、类型、docstring、alias、随机性、状态、能力标签与测试映射、快照差异和调用图等可机器判定规则，必须尽量由 linter、类型检查、测试、Hook 或 CI 执行，而不是只写在提示词中。

建议检查器及其责任见 `automation/README.md`。本整合版同时提供两层检查：`automation/` 负责标准包和结构化元数据一致性，`scripts/opcheck.py` 负责源码导入、外部 I/O、契约、状态、随机性、依赖、测试触发、生成物和快照差异。跨 Domain 语义、科学正确性、公共化价值和最终兼容性结论仍必须人工审查。

### OP-CI-002 — 语义问题由人工审查

CI 不得把无法静态证明的问题伪装成静态结论。计算目标、公共化价值、Operator/Tool 边界、兼容性语义、科学正确性和标准例外必须由具备权限的人工审查。

## 最低 CI 集合

- `check_operator_schema`；
- `check_operator_contract`；
- `check_operator_aliasing`；
- `check_operator_reproducibility`；
- `check_operator_dependency_manifest`；
- `check_operator_state`；
- `check_operator_capability_tests`；
- 分层导入、平级 Domain、禁止 I/O 与高层依赖；
- 公共 API、docstring、类型和禁止模糊接口；
- manifest、快照、调用图和源码一致性；
- 破坏性变化分类；
- 关键黄金样例和真实 Tool 回归。

## 验收输出

### OP-CI-003 — 结构化验收

每次公共变更必须输出：

```text
Result: PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED
Decision: reuse | compose_in_tool | compatible_extend | new_major_version | new_operator | blocked
```

并使用 `templates/operator/operator-review.md` 记录范围、身份治理、架构、契约、兼容性、科学证据、可发现性、验证和开放风险。每个关键结论必须引用规则 ID 和证据路径。

`PASS_WITH_CONDITIONS` 表示阻断型自动检查已通过，但仍有明确的人审或批准条件；任何可确定的 MUST 违反都必须 `FAIL`。关键事实、checker、baseline 或审批前置条件不可获得时 Result 必须为 `BLOCKED`，同时 Decision 使用 Operator 合法枚举 `blocked`。Result 与 Decision 是正交字段，不得互相替代。
