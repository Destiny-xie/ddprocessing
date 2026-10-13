---
name: deepmine-feature-development
description: 承接 deepmine-feature-decomposition 产出的 Frozen FeatureManifest v2.2，在已完成仓库适配并接入 DeepMine Coding Agent Control System V1.2 或兼容后续版本的代码仓库中，创建独立 development_run，解析真实仓库对象和 layer-specific decision，按任务 DAG 调用 Operator/Tool/Skill Development Skill，执行 contract-first 开发、重构基线、新旧行为回归、分层 checker、全仓 Gate 和交付留痕。不要用于需求拆解、修改 Frozen Manifest、替代层级标准、普通不改契约的小 bug 或未完成控制面 adoption 的仓库。
---

# DeepMine Feature Development Orchestrator

把 Frozen FeatureManifest v2.2 落地为一次受控开发运行。Manifest 是只读设计事实；`development_run.yaml` 是可变执行事实；目标仓库的 V1.2+ 控制系统是实现与合入事实。

## Authority Order

1. 系统、开发者和用户当前指令；
2. 目标仓库根及目标路径最近的 `AGENTS.md`；
3. 当前生效的 Shared contracts、layer canonical rules、checkers、CI 和批准流程；
4. 仓库 `.agents/skills/<layer>-development/SKILL.md`；
5. Frozen Manifest 的业务合同、参数语义、protected behavior、acceptance 和任务 DAG；
6. 本 Skill 的编排状态与交付规则。

禁止用本 Skill 覆盖 2-4，也禁止用仓库实现事实静默改写 5。

## Preconditions and Entry Routing

读取 `references/usage-scenarios.md`。只有同时满足以下条件才进入本 Skill：

- 输入为 FeatureManifest v2.2 且 `handoff.state=frozen`；
- semantic `design_digest` 有效；
- Shared contracts、涉及层 routes 与 checker adoption digests 未漂移；
- 目标仓库已把 checker 指向真实 Operator/Tool/Skill 根目录；
- 对重构任务，可定位或重放 Manifest 要求的旧行为基线。

以下任务不使用本 Skill：

- 单层纯审查：直接执行对应 Layer Development Skill 的 review mode；
- 不改公共契约、参数、层级和行为语义的小 bug：直接执行对应 Layer Development Skill；
- 业务目标或 protected behavior 未确认：返回 `deepmine-feature-decomposition`；
- 修改开发标准/checker/hook/eval：按目标仓库 Meta control plane 执行。

缺关键前提时输出 `BLOCKED`，不得降级成自由开发。

## Manifest Handoff Contract

Manifest 全程只读，读取：

- `decomposition.name/mode/goal/success_criteria`；
- `handoff.state/frozen_at/frozen_by/repository_commit/design_digest`；
- `standards_baseline.shared/adoption/operator/tool/skill`；
- `operators[]/tools[]/skills[]`、`architecture_allocation[]`；
- `development_tasks[]` 与 `depends_on`；
- `parameter_flow[]`、`acceptance_scenarios[]`、`traceability[]`；
- 重构的 `refactor.baseline/gates/protected_behavior/tests_disposition`；
- `decisions[].confirmation`。

Manifest 不保存执行状态。运行：

```bash
python scripts/init_development_run.py \
  --manifest <feature_manifest.frozen.yaml> \
  --repo <repo> \
  --output <repo>/.deepmine/development-runs/<name>/development_run.yaml
```

初始化失败时不得写代码。

## Workflow

### Phase 0 — Validate Handoff and Pin Inputs

1. 验证 Frozen 状态、semantic design digest、结构化 HITL 和 refactor 双 Gate；
2. 对照目标仓库验证 root/shared/layer/adoption digests；
3. 记录 Manifest 文件 SHA-256、design digest、repo commit 和 dirty state；
4. 生成 `development_run.yaml` 和 `delivery_report.md`；
5. 标准或 adoption 漂移时 `BLOCKED`，返回上游重新绑定并冻结。

读取 `references/control-system-integration.md`。

### Phase 1 — Resolve Repository Objects and Build Plan

不要机械映射 Manifest 名称到固定路径。对每个 Operator/Tool/Skill：

1. 读取目标路径最近的 `AGENTS.md`；
2. 执行对应 Layer Development Skill 的 discovery/classify；
3. 查询 Registry、Spec、approved snapshot、相似能力、版本和真实调用方；
4. 使用 `standards/shared/decision-contract.yaml` 中该层合法枚举；
5. 记录 `manifest_action → standard_decision → target_id/version/paths`；
6. 完成标准决策后才允许实现。

读取 `references/development-planning.md`。

### Phase 2 — Re-establish Refactor Baseline

仅 `decomposition.mode=refactor_existing` 执行：

- 在修改前固定 commit/hash、输入、命令、环境和输出；
- 优先使用独立 git worktree，其次独立 branch；
- 把可重放证据放到运行目录 `baseline/`；
- 旧实现不可运行且 Manifest 要求行为保持时 `BLOCKED`；
- 未经 Manifest 批准的“顺手修 bug”不得进入重构。

读取 `references/refactor-execution.md`。

### Phase 3 — Execute Tasks by DAG

按 `development_tasks[].depends_on` 拓扑序执行，不固定写死 operator→tool→skill。每个公共层任务必须进入目标仓库对应 Development Skill 的完整循环：

```text
discover → decide → contract first → implement
→ check current state → necessary generate → review diff
→ check again → triggered tests / caller regression
```

要求：

- 不手工修改 generated facts 或 approved snapshot；
- 不通过关闭 Capability、放宽契约、吞异常、删除测试或改 success criteria 让 Gate 变绿；
- `test` 任务绑定被验证层和 Feature criterion，不建立第四套标准；
- `registry` 只更新控制系统定义的治理事实源，派生事实仍由 checker 生成；
- 每个任务在 `development_run.yaml` 中记录 status、execution_route、standard_decision、target、changed_paths、evidence、approvals。

读取 `references/task-execution.md`。

### Phase 4 — Integrate and Verify

1. 逐条验证 `decomposition.success_criteria`；
2. 执行层级 unit/contract/capability/scenario/caller regression；
3. 重构执行新旧行为比较；
4. 执行 V1.2+ 自动 Gate，并保留精确四态结果；
5. 完整交付前执行 complete Gate；
6. 使用仓库声明的测试命令；pytest 仓库默认使用 `python -m pytest -q -p no:cacheprovider`；
7. 最后运行：

```bash
python scripts/verify_development_run.py \
  --manifest <feature_manifest.frozen.yaml> \
  --run <development_run.yaml> \
  --repo <repo> \
  --control-root <repo> \
  --run-control-gates --gate complete
```

任何未执行验证必须记录为 `not_run`，不得按 PASS 处理。

### Phase 5 — Deliver

使用 `assets/delivery_report.md` 输出：

- Manifest file digest 与 semantic design digest；
- repo/control/adoption baseline；
- 每个元素的 repository-resolution decision；
- task 状态、变更路径和证据；
- success criteria 逐条结果；
- layer/full Gate 精确结果；
- baseline 对比、偏差、批准和未解决风险。

最终结果只允许：

`PASS | PASS_WITH_CONDITIONS | BLOCKED | FAIL`

代码写完不等于完成。

## Deviation Policy

### Repository-resolution difference — 可记录后继续

Manifest 计划 NEW，但当前仓库证明应 REUSE/EXTEND/COMPOSE，且不改变业务目标、输入输出语义、参数 Exposure/default、用户可见行为、副作用或 success criteria。

### Feature-contract difference — 必须返回设计层

需要改变目标、success criteria、公共语义、用户可见参数、HITL、副作用或 protected behavior 时，标记 `BLOCKED`，返回 `deepmine-feature-decomposition` 生成新 Manifest 并重新冻结。

### Governance/architecture exception — 进入控制系统 Gate

破坏性版本、权限扩大、层级例外、生命周期晋级或标准例外，按目标仓库 V1.2+ 人审流程处理；本 Skill 不得批准。

## Outputs

```text
.deepmine/development-runs/<decomposition.name>/
├── development_run.yaml       # mutable execution authority
├── delivery_report.md
└── baseline/                  # refactor when required
```

Spec、Registry、ChangeRecord、TestEvidence、ImplementationFacts、candidate/approved snapshot 留在目标仓库控制系统规定的位置。

## References and Scripts

- `references/usage-scenarios.md`：任务分流和端到端示例；
- `references/control-system-integration.md`：V1.2+ Shared/layer/adoption digest 验证；
- `references/development-planning.md`：Manifest action 到真实标准 decision；
- `references/refactor-execution.md`：worktree、baseline 和行为保持；
- `references/task-execution.md`：Layer dispatch、checker sequence 和任务状态；
- `scripts/init_development_run.py`：强验证 Frozen v2.2 并创建运行状态；
- `scripts/verify_development_run.py`：验证 Manifest/run/标准漂移、任务证据和精确 Gate 结果；
- `assets/delivery_report.md`：交付模板。
