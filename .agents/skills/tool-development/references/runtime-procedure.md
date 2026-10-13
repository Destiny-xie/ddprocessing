# Tool Runtime Procedure

对每个触发 Capability 建立事实表：外部资源、权限、读写范围、副作用目标、confirmation、replay/idempotency、retryable errors、cancel safe point、Artifact 持久化、ExecutionRecord、Streaming 事件和敏感字段。

Runtime/Infrastructure 必须实际强制权限与确认。测试至少覆盖允许路径、拒绝路径、失败路径和重复执行路径。若只能从 prompt 文本推断安全性，结论为 `blocked`。
