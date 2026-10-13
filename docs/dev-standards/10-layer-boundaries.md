# 深脉 Agent 分层边界

## META-LAYER-001 — Operator

Operator 只承担稳定计算目标。它接收已加载内存对象，不解释用户意图，不做外部 I/O、权限、重试、确认、业务动作或流程编排。

## META-LAYER-002 — Tool

Tool 围绕一个稳定业务目标形成可调用业务能力。Tool Core 负责业务 Request/Result、Operator 映射、固定不可分割步骤、业务质量和错误映射；Runtime Adapter 负责 I/O、凭证、权限、持久化、重试、取消、确认和观测。

## META-LAYER-003 — Skill

Skill 是可复用任务方法，不是算法库、业务执行端或长期状态机。它可以基于上下文动态选择/组合 Tool、加载参考材料、组织短程步骤和约束任务级输出；所有外部业务动作必须经 Tool。

## META-LAYER-004 — Workflow

Workflow 负责跨阶段的固定流程、分支、循环、等待、checkpoint、恢复、补偿和长期状态推进。只要任务正确性依赖跨调用状态机，默认上移 Workflow。

## META-LAYER-005 — Agent

Agent 负责目标理解、计划、策略选择、动态决策和人机交互。稳定能力不得长期留在 Agent prompt 中；重复出现的稳定计算、业务动作或任务方法应分别下沉 Operator、Tool 或 Skill。

## META-LAYER-006 — 依赖与调用方向

能力构建顺序写作 `operator -> tool -> skill -> workflow -> agent`；代码依赖方向为 `agent -> workflow -> skill -> tool -> operator`。任何低层导入高层均为架构错误。

## META-LAYER-007 — 跨层迁移优先于例外

当实现同时承担多层职责时，MUST 先拆分并移动到正确层。只有确实无法由架构表达的情况才进入正式架构例外流程，Coding Agent 无权自行批准。
