# Operator 状态、运行环境与随机性

本模块只在 stateful、模型、随机、GPU、多后端、流式、并行或资源密集场景加载。

## 状态

### OP-STA-001 — 显式状态模式

每个公共 Operator 必须声明以下状态模式之一：

```text
stateless_compute: 输入 -> 输出
state_fit: 数据 + 配置 -> 新状态 + diagnostics
state_transform: 输入 + 只读状态 -> 输出
state_update: 旧状态 + 输入 -> 新状态 + diagnostics
state_accumulate: 旧状态 + 数据块 -> 新状态
state_finalize: 累积状态 -> 最终输出
```

### OP-STA-002 — 禁止隐藏跨调用可变状态

公共契约必须采用显式状态转换。单次调用内部可以修改调用独占对象，但调用结束时必须显式导出新状态；实例不得持有调用方不可见的跨调用状态。

### OP-STA-003 — 持久化状态元数据

可持久化或跨调用复用的状态至少包含 `operator_id`、Operator major version、`state_schema_version`、必要依赖或模型版本、RNG 状态或随机元数据、状态来源或内容 hash 和领域 Profile 版本。`OperatorSpec.state` 必须声明持久化状态的支持 schema 版本、可信格式或拒绝策略、失败原子性和 state alias 语义。

进入 stable 前必须完成序列化往返、声明的同主版本兼容加载、状态不兼容失败和不可信状态拒绝测试。

### OP-STA-004 — 安全状态格式

不得默认反序列化来源不可信的任意 pickle 或完整运行对象。优先使用结构化参数、`state_dict` 或白名单格式。加载、保存、checkpoint、模型选择和持久化生命周期属于 Tool 或基础设施层。状态转换失败时，旧状态是否仍有效必须由 `failure_atomicity` 显式声明和测试。

## 运行环境

### OP-RUN-001 — execution_profile

所有公共 Operator 必须声明最终生效的执行环境契约。简单能力可继承默认值，但 manifest 和快照必须展开最终值：

```yaml
execution_profile:
  backend: python
  dependency_profile: default
  device: cpu
  precision: default
  concurrency: stateless_thread_safe
  internal_parallelism: none
  optional_dependencies: []
```

GPU、多后端、资源密集或并行场景还必须声明精度模式、跨硬件容差、线程或进程语义、输出顺序、确定性设置、资源增长、硬限制、可选依赖和依赖缺失时的失败方式。

### OP-RUN-002 — 可复现等级

每个 Operator 必须声明：

- `deterministic_exact`；
- `deterministic_tolerance`；
- `stochastic_seeded`；
- `nondeterministic_bounded`。

声明范围必须包含适用的软件、硬件、后端和容差，不得只写“可复现”。

## 随机性

### OP-RNG-001 — 结构化随机性契约

涉及随机行为时必须声明：

```yaml
randomness:
  mode: deterministic | seeded | bounded_nondeterministic
  source: seed | rng_object | none
  consumes_rng_state: true | false
  thread_safe: true | false
  cross_device_guarantee: exact | tolerance | none
```

还必须说明整数 seed 是否重建 RNG、RNG 对象是否消费状态、并发是否共享状态、状态型 Operator 是否保存 RNG，以及 CPU/GPU 和不同后端的一致性范围。

### OP-RNG-002 — 禁止隐藏全局随机源

随机源必须由调用方显式注入。不得使用隐藏全局 RNG、进程级随机状态或不可见的跨调用随机缓存。

## 分块、流式与模型

### OP-RUN-003 — 分块和流式契约

流式或超内存计算必须声明块顺序依赖、分块大小影响、结合律或交换律、并行归并、输出顺序，以及与整块结果的精确、容差或统计关系。Tool 负责读取、分块和调度，Operator 只执行显式状态转换。

### 本地模型补充要求

模型推理或训练还必须声明训练/推理模式、模型状态是否变化、dropout、batch normalization、梯度、dtype、device、并发、模型结构版本、状态版本和必要依赖版本。
