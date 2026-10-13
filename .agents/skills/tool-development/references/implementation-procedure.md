# Tool Implementation Procedure

1. 先实现/更新唯一 Contract Schema 和 ToolSpec。
2. Core 只接业务 Request；所有最终参数必须可追踪。
3. 可独立计算语义调用 Operator，不复制算法。
4. Adapter 只处理外部资源、Execution Envelope、持久化和运行治理。
5. Binding 只做注册和 Schema/namespace 投影。
6. 不允许 Core 读取凭证、会话、隐藏状态或固定 UI。
7. 实现后先运行 `python scripts/toolcheck.py check` 验证当前事实。只有确认权威源码或契约变化使 generated facts 合理陈旧时，才显式执行 `python scripts/toolcheck.py generate`；审查全部差异后再次运行 check。不得手工修派生事实。
