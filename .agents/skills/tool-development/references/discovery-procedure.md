# Tool Discovery Procedure

1. 先查 Manifest/Registry：按业务目标、Domain、对象和 Capability 找候选。
2. 再查契约：比较 Request/Result/Error、前后置、质量、副作用、权限和 Operator 依赖。
3. 再查生命周期：追踪 deprecated/replaced_by、Major 和 approved snapshot。
4. 再查调用关系：Skill、Workflow、API、页面和任务是否已经消费现有能力。
5. 记录主要候选和排除理由，不保存无关搜索日志。
6. 输出固定决策枚举；无法证明时 `blocked`。
