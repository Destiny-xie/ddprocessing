# Tool 边界与架构

### TOOL-BND-001 — 单一稳定业务目标

Tool 必须围绕一个可独立命名、调用和验收的稳定业务目标。粒度由业务目标决定，不由函数数量、代码量或 Operator 数量决定。

### TOOL-BND-002 — Tool 与 Operator 判定

具有独立计算语义、可复用或需要独立科学/数值验证的逻辑 MUST 下沉 Operator；外部 I/O、业务动作、运行治理和围绕单一业务目标的固定组合属于 Tool。

### TOOL-ARCH-001 — Tool Core 职责

Tool Core 负责业务 Request/Result、显式 Operator 选择和参数映射、固定不可分割步骤、业务前后置、质量判定、错误映射、ArtifactCandidate 和最终执行参数。

### TOOL-ARCH-002 — Tool Core 禁止高层职责

Tool Core MUST NOT 读取用户会话、解释 Agent 计划、管理跨 Tool 长期流程、直接持有凭证、绑定具体存储 SDK、执行 Runtime 重试/确认或生成固定 UI。

### TOOL-ARCH-003 — Runtime Adapter 职责

Runtime Adapter 负责 Execution Envelope、外部 I/O 适配、权限/凭证、confirmation、timeout/cancel/retry、Artifact 持久化、日志/Tracing 和 ExecutionRecord。专业算法和业务判断 MUST NOT 放入 Adapter。

### TOOL-ARCH-004 — Binding / Exposure 职责

Binding 只负责框架注册、Runtime Schema 投影、namespace/domain、exposure 和入口绑定，不得创建第二套业务契约。

### TOOL-BND-003 — 动态 Tool 组合上移 Skill

根据任务上下文动态选择、排序或组合多个 Tool 的方法 SHOULD 位于 Skill；Tool 内只允许围绕同一业务目标、不可分割且稳定的固定步骤。

### TOOL-BND-004 — 长期状态流程上移 Workflow

跨 Tool 的分支、循环、等待、checkpoint、恢复、补偿或长期状态机 MUST 上移 Workflow。

### TOOL-BND-005 — 目标理解和计划上移 Agent

自然语言目标理解、开放式规划、策略选择和交互决策属于 Agent，Tool MUST NOT 通过读取会话或 prompt 隐式承担这些职责。

### TOOL-BND-006 — 默认禁止公共 Tool 调平级公共 Tool

公共 Tool 默认 MUST NOT 直接调用平级公共 Tool。若只是能力组合，上移 Skill/Workflow；确属同一不可分割业务目标时必须有显式架构批准。

### TOOL-BND-007 — 不得把算法藏在 Core

已有或应独立治理的算法、模型、统计、转换、检测、度量 MUST 调用公共 Operator，不得复制进 Tool Core 规避 Operator 契约。

### TOOL-BND-008 — 禁止隐藏上下文

Tool MUST NOT 依赖未声明会话、用户角色、环境变量、隐式全局状态或未进入契约的业务配置决定算法或业务行为。

### TOOL-BND-009 — 固定步骤准入

多个步骤只有在共同服务一个业务后置条件、顺序稳定、不会被其他上层场景独立重组且错误/回滚可形成一个 Tool 合同时，才 MAY 固化在同一 Tool。

### TOOL-DEP-001 — 分层依赖单向

代码依赖方向为 `skill -> tool -> operator`。Tool MAY 依赖 Operator，MUST NOT 依赖 Skill、Workflow 或 Agent。

### TOOL-OP-001 — 公共 Operator 依赖完整声明

每个公共 Operator 依赖 MUST 声明 `operator_id`、版本范围、用途、输入映射、输出映射、错误映射和 required。

### TOOL-OP-002 — 禁止私有依赖与静默 fallback

Tool MUST NOT 调 Operator private helper、复制 Operator 实现、失败后静默换算法、降低质量阈值或删除失败数据。
