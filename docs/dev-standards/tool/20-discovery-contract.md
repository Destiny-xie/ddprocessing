# Tool 发现与契约

### TOOL-DIS-001 — Manifest first

新增或修改 Tool 前 MUST 先读取 Tool Manifest/Registry，再进入源码检索；不得从目录名或函数名直接判断是否已有能力。

### TOOL-DIS-002 — 充分检索闭环

检索必须覆盖业务目标语义召回、Domain/对象过滤、输入输出/错误/质量/副作用比较、权限与成本风险、Operator/Tool/Skill/Workflow 调用关系、相似与废弃版本追踪。

### TOOL-DIS-003 — 固定决策枚举

公共实现开始前必须得到：`reuse | compose_in_skill | compose_in_workflow | compatible_extend | new_major_version | new_tool | move_to_operator | move_to_skill | move_to_workflow | move_to_adapter_or_binding | blocked`。

### TOOL-DIS-004 — 只记录主要候选

ChangeRecord MUST 记录主要候选、关键比较维度和排除理由，但不要求逐项保存所有搜索结果。

### TOOL-CTR-001 — 公共 Request/Result/Error 结构化

公共 Tool MUST 使用结构化 Request、Result 和 ToolError，不得把自由文本、UI 组件或 `dict[str, Any]` 当作未约束公共合同。

### TOOL-CTR-002 — 公共输入严格校验

Request 默认 SHOULD 拒绝未声明字段。Validator 只做纯契约校验，不得读文件、调网络、执行正式算法或产生业务副作用。

### TOOL-CTR-003 — 参数来源与实际执行参数可追踪

所有影响结果、质量或副作用的参数 MUST 能追踪其来源，并记录最终实际执行值；不得只记录用户原始输入而隐藏默认值、解析值或运行时修改。

### TOOL-CTR-004 — 语义转换必须显式

单位/CRS/业务时区转换、缺失值填补、异常值删除、重采样、聚合、裁剪、归一化、阈值降低和算法替换等改变语义的行为 MUST 在 ToolSpec 声明，并通过显式 Operator 或业务步骤执行。

### TOOL-CTR-005 — 前置、后置和结果语义进入合同

ToolSpec MUST 声明执行前提、成功后置条件、Result 的业务含义和 partial/quality 语义；调用方不得依赖实现细节推断完成条件。

### TOOL-CTR-006 — Applicability / Preflight 无业务副作用

适用性评估 MAY 动态读取必要的只读事实，但 MUST NOT 执行业务写入、正式算法主流程或产生与 execute 不一致的隐藏参数。

### TOOL-STATE-001 — 三类状态正交

`execution_state`、`completion_state`、`quality_state` MUST 独立表达。执行完成不等于结果完整，结果完整不等于质量通过。

### TOOL-CAP-001 — Capability 声明真实

Capability 必须根据实际合同和实现事实声明，不得为了减少测试或审批关闭真实 Capability。声明后自动触发对应字段、规则和测试。

### TOOL-CTR-007 — ToolSpec 为业务契约事实源

ToolSpec MUST 包含 identity、goal、request/result/error、前后置、Operator 依赖、Capability 和执行合同；副作用、Artifact、Streaming、State 等字段按 Capability 条件触发。

### TOOL-RUNTIME-001 — Runtime Envelope 不进入 Core 业务合同

身份、凭证、trace、deadline、confirmation token、attempt、runtime resource 等属于 Runtime Envelope，MUST NOT 混入业务 Request 并被 Core 视为业务语义。

### TOOL-ERR-001 — 稳定 ToolError

公共失败 MUST 使用统一 ToolError 基类或等价结构，并提供稳定机器错误码、类别、可重试性和必要 root cause。

### TOOL-ERR-002 — OperatorError 显式映射

OperatorError 到 ToolError 的映射 MUST 在依赖合同中明确；不得吞掉根因后返回模糊 warning。

### TOOL-ERR-003 — 失败不得编码为成功结果

无有效业务结果时 MUST 失败；不得用空数组、空 Artifact、`success:false`、普通 warning 或缺省值冒充成功。

### TOOL-FACT-001 — ImplementationFacts 从源码生成

源码路径、导入、Core/Adapter/Binding 入口、实际 Operator 调用和派生 Capability MUST 由 checker 生成 ImplementationFacts，不得人工声明为实现事实。

### TOOL-FACT-002 — Contract snapshot 从批准契约生成

approved snapshot MUST 从当前批准 ToolSpec/Schema 生成并保持不可变。兼容性比较必须基于完整 snapshot。

### TOOL-MAN-001 — Manifest / Catalog 为派生投影

开发 Manifest 和 Runtime Catalog projection MUST 从 Spec、Registry 与 ImplementationFacts 生成，不得成为另一份可人工编辑合同。
