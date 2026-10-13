# Operator 边界、依赖与公共 API

## Operator 定义

### OP-BND-001 — 稳定计算目标

Operator 必须具有一个可独立命名、契约稳定、可独立测试的计算目标。“单一”指对外只有一个稳定计算目标，不限制内部函数数、算法步骤或下层 Operator 调用数。

### OP-BND-002 — 不解释业务意图

Operator 不得依赖用户意图、会话状态、任务阶段和业务流程。字符串或结构化提示词可以作为显式数据输入，但 Operator 不得据此选择业务流程、权限或算法意图。

### OP-BND-003 — 禁止外部 I/O 和远程能力

Operator 不得访问文件、数据库、对象存储、网络、页面、环境变量或远程模型、MCP、第三方 Agent。鉴权、配额、重试、超时、持久化和连接治理属于 Tool 或基础设施层。

### OP-BND-004 — 只接收已加载内存对象

Operator 只接收调用方已完成外部加载和业务语义准备的内存对象，例如数组、DataFrame、Tensor、字符串、字节对象、类型化配置或已加载模型。文件路径、URL、连接对象、凭证和服务地址不得成为主要计算输入。

### OP-BND-005 — 独立测试与确定结果

Operator 必须可在不启动 Agent、Skill、Workflow、Web 和存储服务的情况下测试。结果由确定规则、算法或显式随机源产生。

### OP-BND-006 — Operator 与 Tool 判定

归入 Operator 的条件：输入已满足计算契约、算法和参数由调用方明确给出、输出是计算事实或诊断、失败属于计算契约或数值问题。

归入 Tool 的条件：外部加载和解析、业务字段映射、多算法选择、场景默认参数、多平级能力组合、业务动作、日志和谱系、Artifact、权限审计或用户解释。

### OP-BND-008 — 组合默认在 Tool

多个已有 Operator 的组合默认由 Tool 编排。只有组合本身构成固定算法整体、具有独立稳定计算目标、独立契约和独立验证价值时，才可申请新的公共 Operator。

### OP-BND-009 — 禁止隐藏算法选择

Operator 不得根据自然语言、角色、业务场景、环境或输入缺失静默选择其他算法、平级 Operator 或默认配置。算法选择必须由调用方显式完成。

### OP-BND-010 — 禁止业务动作和业务产物

Operator 不得生成文件名、目录、revision、业务报告或业务日志，不得执行删除、覆盖、发布、替换、重试、任务恢复或人工确认，不得返回 Tool 层业务错误信封和用户文案。

### OP-BND-011 — 本地模型推理与训练边界

调用方已加载并完成版本验证的本地模型可以作为显式输入或状态用于无文件、无网络的纯计算。训练只有在其本身是稳定计算目标，且可表达为“数据 + 配置 + 可选旧状态 -> 新状态 + diagnostics”时才可成为 Operator。模型加载、checkpoint、恢复、注册、部署路由和模型选择属于 Tool 或基础设施层。

## 依赖

### OP-DEP-001 — 单向分层依赖

依赖方向必须为：

```text
standard/numeric libraries
        ↓
primitive operators
        ↓
common operators
        ↓
domain operators
        ↓
tools
```

依赖必须无环，低层不得导入高层。

### OP-DEP-002 — 平级 Domain 默认隔离

默认禁止平级 Domain 能力包互相导入。跨能力的数据准备、顺序控制和业务组合由 Tool 完成。同一 Domain 内部调用仍必须共同服务于同一个计算目标。

### OP-DEP-003 — 公共依赖声明

公共 Operator 必须声明直接依赖的 `operator_id`、兼容版本范围、调用目的、关键契约条件以及必需或可选属性。确需跨 Domain 直接依赖时，必须在变更记录中说明不可分割性，并由相关 Owner 共同批准。

### OP-DEP-004 — 第三方库治理

第三方库能力不得直接登记为公共 Operator。公共封装必须提供长期治理价值，例如稳定契约、数值稳定、多后端兼容、领域语义、诊断或依赖隔离。第三方版本范围、许可证、用途和替代方案必须记录；升级必须经过契约差异和回归测试。

## 公共 API

### OP-API-001 — 稳定标识

每个公共 Operator 必须有全局唯一且稳定的 `operator_id`。版本不进入 ID，完整引用使用 `operator_id@version`。ID 发布后不得修改或复用；计算目标或结果语义变化时必须新建 ID。

### OP-API-002 — 实现形态和导出

Operator 可以是函数、类、Estimator、模型封装或其他适合目标的形态，不强制统一基类。`OperatorSpec.public_api` 声明调用方可依赖的公共符号与 Invocation/Result 协议；公共入口必须通过包级导出或唯一 registry 显式暴露。源码路径、Adapter、实际符号位置与签名由 `ImplementationFacts` 自动生成并校验，不作为计算语义契约。

统一逻辑协议为：

```text
OperatorInvocation
- operator_ref
- inputs
- parameters
- state
- execution_profile

OperatorExecutionResult
- outputs
- new_state
- diagnostics
```

Tool 只能依赖 manifest、统一协议和公共类型，不得依赖实现私有字段。

### OP-API-003 — Adapter 纯度

Adapter 只负责调用映射、类型桥接和受控实现适配，不得引入算法选择、业务流程、未声明默认值、外部 I/O 或隐藏状态。
