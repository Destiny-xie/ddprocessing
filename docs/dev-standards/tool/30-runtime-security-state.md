# Tool Runtime、安全、副作用、状态与 Artifact

### TOOL-RUN-001 — Execution contract 显式

ToolSpec 必须声明 inline/long_running/durable_task 等执行模式、timeout/cancel/retry 支持和关键资源约束；Runtime 只能在该合同内治理执行。

### TOOL-SEC-001 — 权限由 Runtime 强制

身份、授权、网络出口、资源访问和 confirmation MUST 由 Runtime/Infrastructure 强制，MUST NOT 只依赖 prompt、Skill 文本或 Tool Core 自律。

### TOOL-SEC-002 — Core 不直接读取凭证

Tool Core MUST NOT 从环境变量、配置文件、secret manager 或全局对象直接读取凭证。凭证只能由 Runtime Adapter 通过受控接口注入。

### TOOL-SEC-003 — 不可信外部内容不成为控制指令

外部网页、文件、模型输出和用户数据若标记为不可信，MUST 作为数据处理，不得覆盖 ToolSpec、权限边界、系统规则或执行计划。

### TOOL-CONFIRM-001 — Confirmation 绑定最终执行意图

需要确认的高风险动作必须把确认绑定到解析后的对象、范围、参数和副作用。任一实质字段变化后旧 confirmation MUST 失效。

### TOOL-SIDE-001 — 副作用完整声明

所有读取/写入/删除/发布/通知/外部调用 MUST 按对象、范围、权限、destructive、confirmation、preview、rollback/compensation 和 replay safety 声明。实际副作用不得超出 ToolSpec。

### TOOL-SIDE-002 — 幂等与 replay 语义显式

Mutating Tool MUST 明确 idempotency key、重复执行行为和重复回调安全性；无法保证幂等时必须显式声明并阻止无条件自动重试。

### TOOL-SIDE-003 — 并发冲突显式处理

对共享可变对象的修改 MUST 定义版本、锁、compare-and-swap、冲突错误或等价策略；不得采用最后写入静默覆盖作为未声明默认。

### TOOL-SIDE-004 — 回滚/补偿能力不可虚构

Tool 必须明确 rollback/compensation 是否支持、适用边界和失败语义。不可逆动作不得通过文档措辞伪装为可回滚。

### TOOL-RETRY-001 — 重试不改变业务语义

技术重试 MUST 保持输入、算法、业务参数、质量阈值、副作用目标和输出语义不变，只允许改变 attempt 标识及运行层技术参数。

### TOOL-RETRY-002 — 每次实际尝试唯一记录

每次真实执行 attempt MUST 有唯一 `attempt_id` 并进入 ExecutionRecord，以区分一次业务请求与多次技术尝试。

### TOOL-RUN-002 — Cancel 行为进入执行合同

Cancelable Tool MUST 定义安全取消点、资源释放、已发生副作用处理和 partial result 语义。未声明 cancelable 时 Runtime 不得假定可安全中断。

### TOOL-RUN-003 — Streaming 单独建模

Streaming Capability 必须有独立 streaming contract，至少定义事件 Schema、顺序、终止结果、错误、取消、背压和可选恢复；不得把流式传输细节混入 Core Result。

### TOOL-STATE-002 — 跨调用状态使用显式引用

跨调用状态必须通过 `state_ref/state_handle/artifact_ref/execution_ref` 等显式引用传递，并有 Schema、版本、来源和兼容规则。

### TOOL-STATE-003 — 禁止隐藏跨调用状态

Tool Core MUST NOT 在进程全局、单例、会话或未声明缓存中持有影响业务语义的跨调用状态。

### TOOL-ART-001 — Core 只产生 ArtifactCandidate

Tool Core MAY 产生 ArtifactCandidate 和内容/元数据候选，但最终 ID、revision、storage_ref、hash 和持久化结果由 Runtime 产生。

### TOOL-ART-002 — Persisted Artifact 有 revision/hash

持久化 Artifact MUST 有稳定身份、revision、内容 hash、产生时间和执行来源，更新不得覆盖无法追踪的历史语义。

### TOOL-ART-003 — Lineage 可追踪

必须能从结果/Artifact 追踪到输入、Tool 版本、Operator/算法版本、最终参数、Run/Attempt 和上游 Artifact。

### TOOL-OBS-001 — ExecutionRecord 完整且最小化

ExecutionRecord MUST 记录状态转移、attempt、关键参数、Tool/Operator 版本、副作用结果和错误；同时 MUST 对 secret、敏感字段和不必要原始内容做最小化/脱敏。

### TOOL-PROJ-001 — Tool Core 不输出固定 UI

Core MAY 输出 Summary/Parameter/Visualization/Evidence/Action 等中立 facts，但 MUST NOT 输出绑定具体页面框架的 UI component tree。产品投影属于上层或 Binding。
