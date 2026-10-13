# Coding Agent 控制循环

## 1. OBSERVE

读取根规则、最近层级规则和 Development Skill；发现仓库事实、Registry、Manifest、批准快照、实现和调用方。修改标准或跨层架构时先加载 Meta Rule。

## 2. CLASSIFY

识别任务类型、公共/私有范围、Capability、风险、生命周期和变更类型。

## 3. DECIDE BEFORE CODE

从 `standards/shared/decision-contract.yaml` 读取当前层合法枚举并得出唯一决策。根文档不定义跨层抽象别名；没有边界决策不得开始公共实现。

## 4. CONTRACT FIRST

先更新 Spec、Registry 候选、ChangeRecord 和测试计划，再实现。不得从实现反向推断缺失公共语义。

## 5. IMPLEMENT AUTHORITATIVE SOURCES

只修改源码、Spec、Registry candidate、ChangeRecord、测试和其他人工维护的权威事实。Adapter、脚本和辅助函数不能成为绕过分层的隐藏入口；不得直接修改生成事实或 approved snapshot。

## 6. CHECK CURRENT STATE

先运行层级 `check`，由 checker 在内存中重算预期 Manifest、ImplementationFacts 和 contract candidate，并与当前提交比较。缺失、陈旧或孤儿生成物 MUST 失败，不得先生成后检查。

## 7. EXPLICIT GENERATE WHEN JUSTIFIED

只有确认 checker 失败是权威事实已按预期变化导致的 generated stale 后，才显式运行 `generate`。生成命令不得用于掩盖未知失败。

## 8. REVIEW GENERATED DIFF

逐项审查生成差异是否只反映已确认的源码和契约变化。approved snapshot 只能经带人工批准前置条件的 `promote-snapshot` 创建，且不得覆盖。

## 9. RE-CHECK AND TEST

再次运行 `check`，再执行 baseline tests、Capability 触发测试、风险测试、变更类型测试和适用的真实调用方回归。生成器可复现性在临时副本中验证，不修改当前工作树。

## 10. COMPARE

与上一 approved snapshot 比较完整公共契约，而不是只比较函数签名。

## 11. REVIEW / APPROVE

机器结果唯一为 `PASS / PASS_WITH_CONDITIONS / FAIL / BLOCKED`。总 Gate 保留最严重子结果；语义、公共化价值、生命周期、权限和例外进入人工评审/批准。

## 12. PROMOTE

只有 Registry 中存在当前版本明确批准后，checker 才能把 candidate snapshot 晋升为 immutable approved snapshot。
