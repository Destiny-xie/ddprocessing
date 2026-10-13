# Operator 核心原则与治理

## 目的与范围

本标准用于 `operator -> tool -> skill -> workflow -> agent` 架构中的 Operator 层。公共 Operator 应成为可发现、可复用、可验证、可演进的稳定计算资产。

本标准主要约束公共 Operator。私有辅助逻辑不承担全部公共治理成本，但仍不得绕过分层、依赖、副作用和安全边界。

## 规范等级

### OP-GOV-001 — 规范等级

每条可执行规则必须标注 `MUST / MUST NOT`、`SHOULD / SHOULD NOT` 或 `MAY`。

- `MUST / MUST NOT`：违反时禁止提交或合并，不得由 Coding Agent 或变更记录自行豁免。
- `SHOULD / SHOULD NOT`：偏离时必须记录理由、风险、替代措施和影响范围，并获得人工批准。
- `MAY`：可选能力，采用后仍必须满足相关契约和测试。

### OP-GOV-002 — Agent 权限边界

Coding Agent 可以检索、生成代码、测试、候选 Spec、差异和变更记录，但不得自行批准公共化、标准例外、兼容性结论或生命周期变更。需要审批而未取得审批时必须标记 `blocked`。

### OP-GOV-003 — 一类事实一个权威来源

不同事实必须由以下唯一来源维护：

| 事实 | 权威来源 |
|---|---|
| 计算语义契约与稳定公共调用面 | `OperatorSpec` |
| 实现签名、源码导入、Adapter、实际绑定和调用图 | `ImplementationFacts`，自动生成 |
| 治理分类、Owner、批准和生命周期 | `RegistryRecord` |
| 公共能力发现 | manifest，自动生成 |
| 兼容历史基线 | contract snapshot，自动生成 |
| 变更证据 | `OperatorChangeRecord` |

`OperatorSpec.public_api` 只声明调用方可依赖的稳定公共调用面（公共符号和 Invocation/Result 协议）。源码 `import_path`、Adapter、实际绑定、签名与调用图属于 `ImplementationFacts`，必须由源码自动生成和校验，不进入 contract snapshot。类型注解、docstring、测试和源码扫描只能校验一致性，不得反向覆盖 `OperatorSpec`。

### OP-GOV-004 — 生成物不可手工维护

manifest、ImplementationFacts 和 contract snapshot 不得人工直接修改。发现错误时必须修改上游权威事实或生成器，再重新生成。

### OP-GOV-005 — 公共变更治理

公共 Operator 的新增、删除、公共契约和生命周期变化必须通过 Pull Request，并由对应权限的维护者审查。Coding Agent 不得以“测试已通过”替代批准。

## 治理分类

公共性、适用范围、生命周期和风险等级是正交维度，最终在 manifest 中同时展开：

```yaml
visibility: public | private
scope: primitive | common | domain
lifecycle: experimental | stable | deprecated | removed
risk_tier: standard | scientific_critical | platform_critical
```

这些字段的权威来源是 `RegistryRecord`。`domain` 不等于私有，`primitive` 也不自动等于公共。

## 公共化原则

### OP-BND-007 — 公共化准入

能力在公共化审查前必须保持私有。只有同时满足以下条件，才可申请公共化：

1. 具有独立、稳定、可清晰命名的计算目标；
2. 可建立独立输入、输出、错误和结果语义契约；
3. 可独立测试和验证；
4. 具有独立复用、独立演进或统一治理价值；
5. 公共化收益高于 manifest、测试、版本兼容和迁移成本。

只服务单一父 Operator、仅为中间步骤、缺乏独立选择意义或仅减少代码量的能力，应保持私有。

## 核心原则

1. 先发现和复用，再组合和扩展，最后才新增。
2. Operator 以稳定计算目标为边界，不以函数数、文件数或调用方数量为边界。
3. Operator 只负责计算；I/O、持久化、业务选择和流程编排由 Tool 负责。
4. 实现形态可不同，Tool 依赖的公共调用协议必须统一。
5. 所有影响调用正确性、结果解释和复现的信息必须显式进入契约。
6. 状态、alias、随机性和执行环境必须可见、可测试、可比较。
7. 能力标签决定最低测试，风险等级决定 stable 准入证据。
