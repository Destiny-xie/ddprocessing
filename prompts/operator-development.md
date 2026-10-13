# Operator 开发、扩展或重构提示词（Coding Agent）

将以下内容中的尖括号占位符替换后交给 Coding Agent。它适用于新增、兼容扩展、破坏性版本、重构、依赖升级和废弃；纯私有重构可跳过不触发的公共治理步骤。

```text
你正在实现、扩展或重构一个 Operator。

目标仓库：<repo-root>
需求：<request>
允许修改路径：<paths>
候选 Operator：<operator-id@version 或 unknown>
目标生命周期：<experimental/stable/deprecated/unknown>

开始前读取根 AGENTS.md、最近的 Operator 目录 AGENTS.md、
.agents/skills/operator-development/SKILL.md、standards/operator/load-map.yaml 和
references/operator-codex-usage.md。按阶段和触发条件读取规则 ID 对应正文，不要预读全部模块。

严格执行：
1. 先把目标写为“给定类型化内存输入和显式配置，计算什么结果”，并写出非目标。
2. 在编码前查询 manifest，比较候选的目标、适用范围、输入输出、错误、状态、alias、数值、
   随机性、执行环境、依赖、历史版本和调用方。
3. 仅从以下顺序选定一个决策：reuse、compose_in_tool、compatible_extend、
   new_major_version、new_operator、blocked。没有决策前不得开始公共实现。
4. 对公共变更，先创建或更新 BoundaryCard、OperatorSpec、RegistryRecord 候选、
   OperatorChangeRecord 和 operator-test-evidence；再实现和绑定。
5. Operator 只处理已加载内存对象。禁止外部 I/O、远程能力、模型加载、隐藏配置、
   业务编排、业务动作、隐式语义转换、隐藏 RNG、默认 in-place 修改和静默降级。
6. 用批准 contract snapshot 判断兼容性，不只比较函数签名。不能证明兼容时不得声明兼容。
7. 按能力标签、风险等级和变更类型补齐测试；已有 Tool 调用方时执行真实回归。
8. 运行项目已有检查，以及：
   python automation/check_operator_metadata.py --spec <...> --registry <...> \
     --test-evidence <...> --change-record <...> --require-pass
   缺少项目检查器、快照、证据或审批时，明确报告未验证或 blocked，不得假定通过。

Coding Agent 可以提交候选实现和证据，但不得自行批准公共化、例外、兼容性或生命周期变化。

最终报告必须包含：
Result: PASS | PASS_WITH_CONDITIONS | FAIL | BLOCKED
Decision: reuse | compose_in_tool | compatible_extend | new_major_version | new_operator | blocked

并列出：修改路径、边界判断、契约与快照差异、能力及风险触发项、已执行和未执行验证、
开放风险、所需人工审批和下一责任人。
```
