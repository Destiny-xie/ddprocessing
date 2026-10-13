# Operator 发现、版本与生命周期

## 发现与决策

### OP-DIS-001 — manifest first

新增或修改公共 Operator 前必须先查询 manifest。manifest 是 Coding Agent 发现公共能力的唯一权威入口，不得仅按目录、函数名或源码搜索决定新增。

### OP-DIS-002 — 充分检索闭环

检索必须完成：

1. 语义召回：计算目标、结果语义、算法假设和适用场景；
2. 范围过滤：Domain、计算对象、scope、lifecycle 和适用条件；
3. 契约比较：输入输出、错误、状态、alias、精度、执行和资源；
4. 历史追踪：相似、废弃、替代和历史版本；
5. 决策留痕：主要候选及采用或排除依据。

### OP-DIS-003 — 固定决策枚举

决策必须是：

```text
reuse
compose_in_tool
compatible_extend
new_major_version
new_operator
blocked
```

决策顺序固定，不得跳过复用和 Tool 组合直接新增。

### OP-DIS-004 — 记录主要候选而非全部搜索结果

变更记录无需保存所有检索结果，但必须保存足以复核决策的主要候选、契约差异和排除理由。

## manifest 与快照

### OP-MAN-001 — manifest 生成与内容

manifest 由 `OperatorSpec`、ImplementationFacts、RegistryRecord 和调用图自动生成，至少包含标识、绑定、计算目标、结果语义、治理分类、输入输出摘要、错误、状态、alias、随机性、执行、依赖、调用方、替代关系、测试和证据路径。

`used_by_tools` 必须由调用图或 Tool registry 生成，不得手工维护。

### OP-MAN-002 — contract snapshot

每个批准的公共版本必须生成不可手工修改的完整 contract snapshot，覆盖标识、版本、治理状态、输入输出、默认值、结果排序、缺失值、alias、错误码、容差、随机性、状态 schema、依赖、执行、并发、资源边界、能力标签和领域 Profile。

## 版本

### OP-VER-001 — 兼容性比较维度

兼容性必须比较计算目标、输入输出 schema、结果语义、数值行为和容差、错误、确定性、适用条件、状态、依赖、执行环境和资源边界，并以最后批准快照为基线。

### OP-VER-002 — 兼容扩展

只有同时满足以下条件才可判定 `compatible_extend`：计算目标不变；旧调用方无需修改；既有合法输入的结果语义不变；错误、确定性、适用条件、状态和执行行为不发生破坏性变化。

### OP-VER-003 — 主版本升级

计算目标和结果语义不变，但输入输出、默认行为、状态 schema 或执行行为不兼容，且存在明确迁移路径时，使用主版本升级。

### OP-VER-004 — 新建 Operator

计算目标、结果语义、科学假设变化，或需要调用方重新选择算法意图时，必须新建 `operator_id`，不能只升主版本。

无法证明兼容时不得按兼容扩展处理。

## 生命周期与变更记录

### OP-LFC-001 — 生命周期和批准

合法状态为 `experimental -> stable -> deprecated -> removed`。最低批准要求：

- experimental：Operator Owner 或 Domain 维护者；
- stable：Domain Owner 与架构或开发标准负责人；
- deprecated：Operator Owner，并完成调用方扫描和迁移方案；
- removed：Domain Owner 与发布或架构负责人。

### OP-LFC-002 — 废弃和移除

废弃后必须保留 manifest 和实现、声明替代关系、提供迁移规则并禁止新增依赖。移除前必须完成调用方迁移和回归；移除后保留不可调用的历史 manifest 和快照。

### OP-CHG-001 — OperatorChangeRecord

公共 Operator 新增、修改、版本、依赖、执行契约或生命周期变化必须提交结构化变更记录，至少包含需求与计算目标、发现结论、决策、层级边界、公共化理由、快照差异、默认值和 alias 差异、依赖和调用方影响、状态迁移、回滚方案、能力标签、风险等级、触发测试、证据、验证、Owner、待批准事项和开放风险。

### OP-CHG-002 — blocked 条件

权威产物不一致或缺少 Owner、关键契约、领域有效性、状态兼容、调用方影响或必要批准时必须 `blocked`。可以生成候选代码、测试和差异，但不得发布 manifest、变更生命周期、声明兼容或合并为 stable。
