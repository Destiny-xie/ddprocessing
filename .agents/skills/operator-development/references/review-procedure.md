# Review Procedure

本文件只定义审查步骤；规范性规则见 `50-testing-scientific-validation.md` 和 `60-ci-acceptance.md`。

## Review Order

1. 检查边界和公共化价值。
2. 检查权威事实是否一致，生成物是否来自上游事实。
3. 将候选契约与上一批准快照逐维比较。
4. 执行基础测试、能力标签测试、风险准入测试和真实调用方回归。
5. 检查科学证据、状态兼容、第三方依赖和资源边界。
6. 运行 `automation/check_operator_metadata.py`，以及静态、类型、导入、契约、alias、可复现、快照和调用图检查。
7. 列出缺失审批和开放风险。

## Result Rules

- `PASS`：所有适用硬规则、测试和证据满足，且所需审批已具备。
- `PASS_WITH_CONDITIONS`：只存在已批准的 SHOULD 偏离或明确的非阻塞后续事项。
- `FAIL`：违反 MUST/MUST NOT，或实现与契约、快照、分层不一致。
- `blocked`：无法获得作出判断所需的事实、证据或批准；它是决策状态，不替代审查结果。

## Output

使用 `templates/operator/operator-review.md`，逐项引用规则 ID、证据路径和检查结果。不得只写笼统的“测试通过”。metadata checker 的结果不能替代架构、快照或人工语义审查。
