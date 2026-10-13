# Operator 契约、错误与诊断

## 严格输入与参数

### OP-CTR-001 — 公共入口严格校验

公共入口必须验证声明的类型、结构、单位、坐标参考、时间语义、缺失值规则、状态前置条件和参数范围。不兼容输入必须以类型化异常拒绝，不得静默扩展合法输入集合。

### OP-CTR-002 — 仅允许无损表示规范化

Operator 可以执行已声明的无损表示规范化，例如 array-like 到 ndarray、连续内存副本或无损 dtype 扩宽，但必须同时满足：不改变单位、坐标、时间、缺失值和结果语义；不损失精度；转换唯一确定；调用方无需业务或算法选择。

### OP-CTR-003 — 语义转换必须显式

单位、CRS、垂向基准、时区、缺失值填补、重采样、聚合、裁剪、归一化和降精度不得隐式执行。它们必须由独立 Operator 或 Tool 显式选择。

### OP-CTR-004 — 影响语义的参数必须进入契约

凡影响结果语义、正确性、精度、随机性、状态或调用方可感知资源行为的配置，都必须进入 `OperatorSpec`。不得依赖第三方默认值、环境变量、当前硬件、进程配置或未声明全局默认值。自动推断规则和最终生效参数必须可测试并进入 diagnostics。

## 公共契约

### OP-CTR-005 — 所有公共 Operator 的强制契约

每个公共 Operator 必须明确：

1. 计算目标、非目标、适用和不适用条件；
2. 输入、参数和输出类型及结构；
3. 必需字段、允许字段、缺失值和非法值规则；
4. 输入是否修改及 copy/view/alias 语义；
5. 输出结果语义、排序和比较方式；
6. 异常类型、稳定错误码和触发条件；
7. 状态模式、前置条件和变化语义；
8. 确定性或随机性模式；
9. 数值比较方式和容差；
10. 算法来源、关键假设和已知失效场景；
11. 直接 Operator 与第三方依赖；
12. 最终执行配置和能力标签；
13. 稳定公共调用面：公共符号以及 Invocation/Result 协议。源码路径与 Adapter 属于 `ImplementationFacts`，不得进入语义契约。

公共 `capabilities` 只用于触发不能从其他结构化字段直接判定的附加测试。`stateful` 和 `persistent_state` 必须分别从 `state.mode` 与 `state.persistent` 推导，禁止在 `capabilities` 中重复维护同一事实。

### OP-CTR-006 — 按场景强制契约

相关场景还必须声明 shape、dtype、device、梯度、单位、CRS、轴顺序、垂向基准、时区、日历、排序、索引、分组、区间闭合、NaN/NaT/Inf、RNG、模型状态版本、复杂度、资源限制、分块、并行归并和跨硬件容差。

表格输入必须机器可检查必需列和 schema；返回 DataFrame 时必须固定列语义、dtype、索引和排序保证。

### OP-CTR-007 — 禁止模糊公共接口

公共入口不得使用无约束的 `Any`、`object` 或任意 `dict` 拼装契约。确有开放扩展字段时必须定义命名空间、值 schema、未知字段策略和兼容规则。

### OP-CTR-008 — copy、view、alias 与 in-place

`OperatorSpec` 必须声明输出是否独立拥有内存、是否为 view、是否与输入或其他输出共享内存，以及修改输出是否影响输入。

默认不得原地修改输入。只有性能收益明确、契约显式声明、调用方主动选择并具备 alias 风险测试时，才可提供 in-place 模式。

### OP-CTR-009 — 领域契约 Profile

地质、地球物理、遥感、钻孔、点云和三维模型数据必须引用版本化领域 Profile，而不是由各 Operator 重复定义。Profile 至少覆盖 CRS、轴顺序、水平与垂向基准、单位和正方向、范围与分辨率、网格或拓扑、NoData/mask、时间、属性物理量、不确定性和质量标识。

## 副作用与诊断

### OP-CTR-010 — 纯计算副作用边界

显式输入、显式状态和声明执行配置共同决定结果。Operator 不得读取或修改环境变量、全局状态、工作目录、日志配置、文件系统、网络、遥测或跨调用隐式缓存。允许全局不可变常量和单次调用局部缓存。

影响结果解释或调用方判断的信息必须通过结构化 diagnostics 返回。通用日志、资源采集、调用链、数据谱系和调度信息由 Tool 或统一执行器采集。

## 错误模型

### OP-ERR-001 — 类型化错误和稳定错误码

公共 Operator 必须使用 `OperatorError` 层级和稳定机器错误码：

```text
OperatorError
├── ContractError
├── DataQualityError
├── EnvironmentOperatorError
├── DependencyOperatorError
├── NumericalOperatorError
├── StateCompatibilityError
├── UnsupportedCaseError
└── InternalOperatorError
```

错误上下文必须机器可读，不包含用户业务文案。

### OP-ERR-002 — 无有效结果时快速失败

无法产生满足输出契约的有效结果时必须抛出错误。不得用空结果、无解释 NaN、警告字符串或 `success: false` 冒充正常输出；不得捕获异常后继续返回正常结果。

### OP-ERR-003 — 第三方异常映射和异常链

已知第三方异常必须映射为公共错误。未知异常必须包装为 `InternalOperatorError` 并保留异常链，不能泄露不稳定第三方异常作为公共契约。

### OP-ERR-004 — 降级必须显式

允许降级时必须由调用方显式启用，并在 diagnostics 中记录策略、原因、最终参数和影响。静默回退到其他算法或默认配置被禁止。
