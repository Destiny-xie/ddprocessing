# Tool 版本与生命周期

### TOOL-VER-001 — 兼容性比较完整公共合同

版本判断 MUST 比较业务目标、Request/Result/Error、默认行为、前后置、质量、权限、副作用、replay/idempotency/rollback、Operator 依赖和 exposure，不得只比较函数签名。

### TOOL-VER-002 — Patch / Minor / Major 判定

Patch 只允许公共语义不变的修复；Minor 允许向后兼容的新可选能力；任何使已有合法调用失效、改变结果/默认/权限/副作用/质量语义的变化 MUST 为 Major。

### TOOL-VER-003 — 业务目标变化新建 Tool

业务目标、成功后置条件的业务含义、主要外部影响对象或调用方业务意图发生变化时 MUST 新建 Tool，而不是通过 Major 维持错误身份。

### TOOL-VER-004 — Operator 替换仍需 Tool 兼容性验证

即使 Tool 公共 Schema 不变，Operator 版本/算法替换只要可能改变数值、质量、性能或失败语义，就 MUST 进入 Tool 兼容与回归评估。

### TOOL-LFC-002 — Deprecated / Removed 必须有迁移证据

Deprecated Tool MUST 声明 replacement、迁移路径和支持窗口；Removed 前必须证明适用调用方已迁移或获得明确批准。

### TOOL-CHG-001 — ToolChangeRecord

公共新增、兼容扩展、Major、权限/副作用、Operator 公共依赖、Capability、生命周期和 exposure 变化 MUST 产生 ToolChangeRecord，记录发现决策、兼容判断、测试计划、风险和待审批项。

### TOOL-CHG-002 — Blocked 条件

缺失 Manifest、approved snapshot、真实调用方信息、关键副作用事实、权限模型、兼容证据或必要审批时，Coding Agent MUST 输出 `blocked`，可以提交候选差异但不得宣布完成。
