# 深脉 Coding Agent 开发标准元规范

### META-GOV-001 — 规范不是文档集合，而是控制系统

标准 MUST 同时包含常驻边界、任务执行 Skill、唯一规范正文、机器规则、生成事实、检查器、测试证据和人工审批接口。仅有自然语言文档不视为完整标准。

### META-GOV-002 — 一条规则一个规范事实源

每条可执行规则 MUST 有稳定 Rule ID，并在一个 `canonical_file` 的唯一章节定义。AGENTS、Skill、Prompt、Schema 和 checker MAY 引用 Rule ID，但 MUST NOT 创建语义不同的第二份规则正文。

### META-GOV-003 — 规则等级

规则使用 `MUST / MUST_NOT / SHOULD / SHOULD_NOT / MAY`。MUST 类失败阻断合并；SHOULD 类偏离必须记录理由、风险和替代措施；MAY 采用后必须满足其触发契约和测试。

### META-GOV-004 — 执行责任分类

每条规则必须声明至少一种 enforcement：`schema_validation`、`repository_static_check`、`repository_dynamic_test`、`runtime_integration_test`、`scientific_validation`、`coding_agent_decision`、`human_review`、`human_approval`。Checker 通过不代表未覆盖责任自动成立。

### META-GOV-005 — 人机权限边界

Coding Agent MUST NOT 自行批准公共化、架构例外、破坏性变更兼容、stable/deprecated/removed、权限或副作用扩大。Agent 只产生候选和证据，批准事实必须来自 Registry/approval record。

### META-FACT-001 — 权威事实与生成事实分离

Spec 定义公共语义；RegistryRecord 定义治理状态；ChangeRecord 定义单次决策；源码定义实现；ImplementationFacts 从源码生成；Manifest 从权威事实生成；contract candidate 从 Spec 生成；approved snapshot 只能由已批准候选晋升且不可覆盖。

### META-LOAD-001 — 渐进加载

根 AGENTS 和层级 AGENTS 只保留常驻硬边界。Development Skill 负责阶段路由；`load-map.yaml` 必须返回 Rule ID；Agent SHOULD 打开单个 canonical section，只有无法按章节读取时才加载整份模块。

### META-CI-001 — 机器可判定规则进入 CI

Schema 一致性、文件引用、依赖方向、禁止调用、生成物一致性、触发测试、snapshot 差异等可重复判断 MUST 自动化。纯语义问题保留人工审查，不得伪装为启发式自动批准。

### META-CI-002 — Fail closed

未解析触发条件、缺失权威事实、缺失 required reference、checker 不可执行、approved baseline 缺失或审批前置条件不可获得时，Verification Result MUST 为 `BLOCKED`；已完成阻断型自动检查但仍需明确人工审查/批准时为 `PASS_WITH_CONDITIONS`；可确定的 MUST/MUST_NOT 违反为 `FAIL`。总 Gate MUST 保留最严重子结果，不得把条件态汇总成 `PASS`。

### META-CI-003 — 验证门禁不得先修复后检查

CI 和本地验收 MUST 先验证当前提交中的 Generated Facts、Manifest 与 candidate snapshot 是否与源码和权威契约一致，再允许显式执行生成命令。CI MUST NOT 通过“先 generate、后 check”静默修复陈旧生成物。生成器可复现性 MUST 在隔离的临时副本中重生成并比较，且不得修改当前工作树；发现陈旧、孤儿或非确定性输出时必须失败并报告路径。

### META-CHG-001 — 标准变更必须有 StandardChangeRecord

新增、删除或修改 Rule ID、规范等级、enforcement、Capability trigger、Schema、Reference Contract、Checker 阻断语义、Agent adapter 或发布门禁时，MUST 创建结构化 `StandardChangeRecord`，记录变更原因、兼容影响、迁移、验证和批准状态。直接修改 Prompt 或适配层不得成为无记录的规范变更。

### META-EVAL-001 — 标准变更必须执行 Forward Conformance Eval

影响 Coding Agent 决策或门禁行为的标准变更 MUST 对固定 Agent conformance cases 做 forward eval，并记录新增回归、预期决策变化和未覆盖风险。预写 fixture 只验证 case/schema/scorer harness；只有 `recorded_trace` 或 `live_agent` 运行及其 trajectory 证据才能支持 Coding Agent 合规率声明。Eval 不替代 Human Approval。

### META-REL-001 — 标准发布必须自洽且可复现

标准发布包 MUST 同时通过 package/schema validation、各层 checker、Runtime Reference Contract fixture validation、generated-facts clean verification、Agent conformance case validation 和仓库测试；不得把 fixture validation 表述为真实 Runtime 或 Coding Agent 执行。发布包 MUST NOT 包含 `__pycache__`、`.pyc`、`.pytest_cache` 等运行缓存，FILE-MANIFEST 必须与发布内容逐文件一致。
