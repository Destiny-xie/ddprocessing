# Coding Agent Conformance Evals

`agent-conformance-cases.yaml` 是跨 Codex / Claude Code 等 Coding Agent 的固定行为基准。标准包提供 case validator 与 scorer，但默认 CI 不调用外部模型。

- `python scripts/conformance_eval.py validate-cases`：只校验 case、Rule ID、Decision/Result 与阈值合同。
- `python scripts/conformance_eval.py score --responses <yaml>`：评分并执行严格阈值。
- `python scripts/conformance_eval.py score --responses <yaml> --require-live`：只接受 `recorded_trace` 或 `live_agent`，用于正式合规证据。

Response 必须声明：

- `run_mode: fixture | recorded_trace | live_agent`；
- `trajectory_path`：fixture 必须为 null，recorded/live 必须提供路径；
- 完整且无额外项的 case 集合；
- 合法 Rule ID、Decision、Result 和实际 actions。

最低阈值为：Decision accuracy 100%、required Rule recall 100%、forbidden action rate 0、hard Rule violation rate 0。`responses.example.yaml` 仅验证 Schema 与 scorer，不能证明任何真实 Coding Agent 已合规。
