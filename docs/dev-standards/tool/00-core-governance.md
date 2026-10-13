# Tool 核心治理

### TOOL-GOV-001 — 规范等级

Tool 标准使用 `MUST / MUST_NOT / SHOULD / SHOULD_NOT / MAY`。MUST 类违反阻断提交；SHOULD 类偏离必须记录理由、风险和替代措施；MAY 一旦采用即触发对应契约和测试。

### TOOL-GOV-002 — Coding Agent 权限边界

Coding Agent MAY 生成候选 ToolSpec、RegistryRecord、Core、Adapter、测试和变更记录，但 MUST NOT 自行批准公共化、架构例外、stable/deprecated/removed、权限或副作用扩大、破坏性变化兼容。

### TOOL-GOV-003 — 一类事实一个权威来源

业务目标、前后置、业务错误、副作用、Operator 依赖和质量由 ToolSpec 定义；Request/Result/Error 字段由唯一 Contract Schema 定义；实现路径由 ImplementationFacts 生成；治理状态由 RegistryRecord 定义；历史兼容由 approved contract snapshot 定义。

### TOOL-GOV-004 — 生成物不可手工维护

ImplementationFacts、Tool Manifest、Runtime Catalog projection、contract candidate 和其他标记 GENERATED 的文件 MUST 由 checker 生成。人工修改生成物属于阻断错误。

### TOOL-GOV-005 — 公共变更治理

公共 Tool 新增、公共契约变化、权限/副作用变化、生命周期变化和 Operator 公共依赖变化 MUST 通过 PR、ChangeRecord、触发测试和相应人工审查。

### TOOL-GOV-006 — 公共化准入

只有业务目标稳定、边界可独立验收、存在复用/治理价值且长期收益高于契约和兼容维护成本时，能力才 SHOULD 成为公共 Tool；否则保持私有或上移/下移到正确层。

### TOOL-ID-001 — 稳定 Tool ID

公共 Tool MUST 具有全局唯一、无版本号的 `tool_id`。版本不得编码进 ID。

### TOOL-ID-002 — 已发布 ID 永不复用

已发布 `tool_id` MUST NOT 被不同业务目标重新使用；业务目标变化应新建 Tool，并通过 `replaced_by` 关联。

### TOOL-LFC-001 — 生命周期需人工批准

生命周期为 `experimental -> stable -> deprecated -> removed`。Coding Agent MUST NOT 自行晋级、废弃或移除公共 Tool。
