# Implementation Procedure

本文件只定义编码步骤；规范性规则见 `10-boundary-dependency-api.md`、`20-contract-error-diagnostics.md` 和按场景加载的 `30-state-runtime-randomness.md`。

## Procedure

1. 先固定 `operator_id`、计算目标、非目标、输入输出和结果语义。
2. 定义严格输入、参数、错误、状态、随机性、执行、依赖和公共绑定契约。
3. 声明能力标签，并由实现事实和测试反向校验，禁止人为关闭标签。
4. 通过 `OperatorBinding` 或等价 Adapter 接入统一调用协议。
5. 保持外部加载、持久化、模型选择、业务默认参数和多能力编排在 Tool。
6. 已知第三方异常映射为公共异常；未知异常保留异常链并包装为内部错误。
7. 将收敛状态、质量指标、算法警告和最终生效参数放入结构化 diagnostics。
8. 更新 docstring，但不把 docstring 当作契约事实来源。
9. 产生持久化状态时，声明状态元数据、可信格式或拒绝策略、失败原子性和 state alias 语义。
10. 新增或变更公共入口时，填写 `operator-test-evidence.yaml`，使基础测试和能力触发测试可被机器核对。

## Mandatory Checks During Coding

- 不读取环境变量、文件系统、网络、用户或会话状态；
- 不依赖隐藏全局默认值、全局 RNG 或跨调用隐式缓存；
- 不隐式转换单位、CRS、时区、缺失值或精度；
- 不默认原地修改输入；
- 不让 Tool 依赖具体实现的私有方法或字段；
- 不将第三方库的一次简单调用无价值地包装为公共 Operator。
