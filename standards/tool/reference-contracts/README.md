# Runtime / ToolError 参考契约

本目录不是第二套 Tool 权威事实源，而是用于目标仓库映射的跨层参考线协议。

- `tool-error.schema.json`：稳定机器错误码与错误类别的参考结构；仓库已有等价错误类型时建立字段映射。
- `runtime-envelope.schema.json`：Runtime 注入 actor、tenant、attempt、permission、confirmation 等执行上下文的参考结构。
- `runtime-result.schema.json`：execution/completion/quality 三类状态分离的参考结构。
- `execution-record.schema.json`：执行审计、参数来源、副作用和 Attempt 记录参考结构。
- `artifact-record.schema.json`：ArtifactCandidate / PersistedArtifactRecord 与 lineage 参考结构。
- `task-lifecycle.schema.json`：long-running / durable task 的 start/status/cancel/resume 参考消息。
- `stream-event.schema.json`：progress/log/result_chunk/error/final_result 流式事件参考结构。

Tool 标准要求这些语义必须可验证，但 **MUST NOT** 要求目标仓库重复实现一套已有等价 Runtime 协议。若仓库已有协议，应在接入文档或 CI Adapter 中给出等价映射。
