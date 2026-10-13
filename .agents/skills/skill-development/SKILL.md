---
name: skill-development
description: 在新增、修改、重构或审查 Skill 时执行发现复用、层级判定、Trigger/任务合同设计、Tool 编排、渐进上下文、资源治理、Eval、兼容比较和发布留痕。
---

# Skill Development

## Non-goals

本 Skill 不批准公共化、生命周期、架构例外或 Major 兼容；不把 Tool、Workflow 或 Agent 职责塞进 Skill。

## Phase 0: Classify

识别 create/extend/refactor/review、公共/私有范围、Capability、生命周期和变更类型。读取 `standards/skill/load-map.yaml`，逐阶段解析 Rule ID。

## Phase 1: Discover Before Authoring

执行 `references/discovery-procedure.md`：检索 Skill Manifest、已有 Skill、Tool 组合、Workflow 和 Agent prompt 中重复方法，输出固定决策枚举。

## Phase 2: Establish Boundary

确认一个稳定任务方法。业务动作必须经 Tool，稳定算法下沉 Operator，跨调用状态上移 Workflow，开放目标规划留给 Agent。新增公共 Skill 先填写 `templates/skill/skill-boundary-card.yaml`。

## Phase 3: Contract and Trigger First

先更新 SkillSpec、Registry 候选、ChangeRecord 和 TestEvidence 计划，再编辑 SKILL.md。SKILL.md description 是发现投影；positive/negative trigger examples、inputs、outputs、Tool dependencies 和失败策略以 SkillSpec 为准。

## Phase 4: Implement Progressive Context

执行 `references/implementation-procedure.md`。保持 SKILL.md 为紧凑控制面，把细节放 references；scripts 只做确定性辅助；assets 只用于输出；所有外部业务动作通过 Tool。

## Phase 5: Verify

执行 baseline eval 和 Capability tests：trigger 正负例、Tool routing、missing Tool、渐进加载、资源引用、脚本测试和真实任务回归。先运行 `python scripts/skillcheck.py check` 验证当前生成物；确需刷新时显式运行 `python scripts/skillcheck.py generate`，审查差异后再次 check。

## Phase 6: Compare and Review

与上一 approved snapshot 比较 task_goal、trigger、inputs/outputs、Tool dependencies、resources 和 failure policy。执行 `references/review-procedure.md` 输出结构化结果和待审批项。

## Fail closed

required Tool/context/reference、checker、真实任务、approved baseline 或必要审批缺失时必须 `blocked`。
