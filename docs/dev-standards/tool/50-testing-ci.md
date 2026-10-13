# Tool 测试、CI 与验收

### TOOL-TST-001 — 公共 Tool 基础测试

所有公共 Tool MUST 覆盖 Request/Result/Error Schema、正常输入、空/缺失/非法边界、前置条件、参数来源和实际执行参数、Operator 输入/输出/错误映射、公共 API、snapshot 和 Manifest 一致性。

### TOOL-TST-002 — Capability 触发测试

`standards/tool/capability-test-matrix.yaml` 是 Capability 附加测试的机器事实源。声明或派生 Capability 后，所有触发测试 MUST 提供证据；不得人工选择性跳过。

### TOOL-TST-003 — 真实调用方回归

Stable/deprecated Tool 或非 `new` 的公共变更 MUST 至少执行一个真实调用方合同回归。新建 experimental Tool MAY 暂无真实调用方，但因此不得晋级 stable。

### TOOL-TST-004 — 科学领域独立验证

科学/数值关键 Tool 若业务正确性依赖 Operator 之外的领域规则、阈值或质量判定，必须提供独立可追溯验证证据，不能仅用同一实现生成 expected value 自证。

### TOOL-TST-005 — Runtime Scenario 闭环

`capability-test-matrix.yaml` 中声明的 `required_scenarios` MUST 指向 canonical Runtime Reference Contract fixture pack。标准包中的 `scenario_check.py` 只证明 Schema、目录覆盖和场景断言差异化，不得宣称已经执行 Runtime 行为。触发权限、副作用、重试、确认、取消、恢复、Streaming 或 Artifact lineage 的 Tool，目标仓库还 MUST 提供并实际运行对应 `runtime_integration_test`；缺失时只能 `PASS_WITH_CONDITIONS` 或 `BLOCKED`。Reference fixture 不替代 Capability tests、真实 Runtime integration 和 caller regression。

### TOOL-CI-001 — 可机器判定规则自动化

Schema、Rule ID、依赖方向、Core/Adapter 禁止项、实际副作用、权限、触发测试、generated artifacts、snapshot 差异和 caller regression 等可重复判断 MUST 进入 CI 或等价 checker。

### TOOL-CI-002 — 语义判断保留人工责任

业务目标是否稳定、公共化价值、架构例外、风险是否可接受、生命周期晋级和权限扩大由人工审查/批准。Checker MAY 提示，不得自动批准。

### TOOL-CI-003 — 结构化验收结果

Tool checker 输出 `PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED`，并按 Rule ID 给出证据位置。只有所有阻断责任通过且无待审批项时才能声明完成。

### TOOL-META-001 — Machine config 必须通过 Schema

`rules.yaml`、`load-map.yaml`、Capability matrix、模板和 reference contracts MUST 通过对应 meta-schema/JSON Schema 验证。

### TOOL-META-002 — Rule ID 与引用可解析

每个 `rules.yaml` Rule ID MUST 在唯一 canonical section 出现，并至少被 load-map 路由一次；load-map、eval、checker 不得引用不存在的 Rule ID。
