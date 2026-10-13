# Discovery Procedure

本文件只定义操作步骤；规范性规则见 `docs/dev-standards/operator/40-discovery-version-lifecycle.md`。

## Inputs

- 用户需求和目标代码范围；
- manifest；
- 相关 `OperatorSpec`、`RegistryRecord` 和批准快照；
- `used_by_tools`、调用图和最近变更记录。

## Procedure

1. 用计算目标、结果语义、算法假设和适用场景做语义召回。
2. 按 Domain、计算对象、生命周期、scope 和适用条件过滤。
3. 比较输入输出、错误、状态、alias、精度、随机性、执行和资源契约。
4. 追踪 deprecated、replaced_by、历史版本和相似能力。
5. 记录足以支持决策的主要候选，不记录无关搜索噪声。
6. 依次判断直接复用、Tool 组合、兼容扩展、主版本、新 Operator 和阻塞。

## Decision Test

- `reuse`：现有公共契约直接满足需求。
- `compose_in_tool`：已有平级能力组合即可完成业务动作，组合本身没有独立稳定计算目标。
- `compatible_extend`：计算目标不变，旧调用方无需修改，旧合法输入结果语义不变。
- `new_major_version`：计算目标和结果语义不变，但公共契约或执行行为不兼容且存在迁移路径。
- `new_operator`：计算目标、结果语义、科学假设或调用方算法意图发生变化。
- `blocked`：关键事实、证据、Owner 或批准不足，无法可靠作出上述判断。

## Output

在 `OperatorChangeRecord.discovery` 中写入：查询范围、主要候选、采用或排除依据、最终决策和未解决风险。
