# Feature Manifest: terminology_normalization

> 本文件由 `terminology_normalization_manifest.yaml` 渲染生成，数据以 yaml 为准。
> 结构定义见 `.claude/skills/deepmine-feature-decomposition/references/manifest_schema.md` §6。

## Feature Overview

| 项目 | 内容 |
|---|---|
| Feature | terminology_normalization |
| Mode | refactor_existing |
| Goal | 将地质术语规范化从特征提取阶段前置到数据接入之后、QC 之前，作为独立的"地质定名审查"模块，对 geology_interval 的 rock_name 与 description 做可审核的词典统一术语，支持预览—确认—应用闭环，产出规范化后分层表新版本与定名审查报告 |
| Input | 已注册 geology_interval 数据集(active_dataset_id)；项目四类临时词典(lithology/alteration/mineral/structure) |
| Output | 规范化后数据集新版本(normalized_rock_name/normalized_description)；定名审查报告；逐行替换证据与审查记录 |
| Success Criteria | 接入后 QC 前可预览；用户确认后 apply 生成不可变新版本且原字段不覆盖；确认单不可重放；无变化返回 no_changes；审查记录保存 review_id |
| New Operators | 2（parse_geology_naming_elements / generate_suggested_name，均为留接口占位，不实现） |
| Reused Operators | 1（ddprocessing.terminology_normalization） |
| New Tools | 0 |
| Reused/Extended Tools | 2（run_terminology_normalization 扩展 / run_lexicon_management apply 弃用） |
| New Skills | 1（terminology-normalization 独立模块） |
| HITL 必须确认条目 | 22（R 系列 + O + T + S） |

## Architecture Decisions

| ID | 问题 | 决策 | 理由 | 确认来源 |
|---|---|---|---|---|
| ADR01 | 定名要素解析与建议定名是否本期实现 | 否，仅留接口 | 后续接 ML/LLM；本期只做词典统一术语闭环 | HITL#1-R15 |
| ADR02 | 词典是否扩展 6 域 | 否，维持 4 域 | 用户按 MVP 现状 | HITL#1-R16 |
| ADR03 | 旧 run_lexicon_management(action=apply) 处置 | 标记 deprecated | 与安全审查契约冲突，由新工具取代；scan/keywords 保留 | HITL#1-R19 + HITL#2b-T02 |
| ADR04 | feature-extraction 是否保留 | 本次保持原样待后续决策 | 用户表示"是否保留评分未定" | HITL#2c-S03 |
| ADR05 | 审查交互形态 | 对话展示原始↔规范化定名对照，用户对话确认 | 当前为 Agent 对话功能开发，不设计前端逐层审查页面 | HITL#2c-S01 + HITL#2b-T01 |
| ADR06 | 数据接入后是否自动触发下一步 | 不自动触发，Agent 列出步骤菜单由用户选择 | 用户要求 R02 | HITL#2c-S02 |

## Business Process

| Step | 名称 | 业务问题 | 性质 | 依赖 |
|---|---|---|---|---|
| BP01 | 数据接入完成 | 产出 6 类标准表并注册数据集 | 数据接入 | — |
| BP02 | 列出可选工作步骤 | 让用户选择下一步模块 | 对话编排 | BP01 |
| BP03 | 用户选择定名审查 | 决定进入哪一模块 | 人机决策 | BP02 |
| BP04 | 生成术语规范化预览 | 预览词典替换效果 | 确定性计算 | BP03 |
| BP05 | 对话展示原始↔规范化对照 | 让地质人员审核替换结果 | 展示 | BP04 |
| BP06 | 用户确认采纳 | 决定是否应用替换 | 人机决策(HITL) | BP05 |
| BP07 | 应用并保存新版本 | 写不可变版本并留痕 | 数据写入 | BP06 |
| BP08 | 保存审查报告 | 供审计与回退 | 数据写入 | BP07 |
| BP09 | 对话汇报摘要 | 告知用户结果 | 展示 | BP07, BP08 |

## Capabilities

| ID | Name | Objective | Evidence |
|---|---|---|---|
| CAP01 | 词典术语匹配替换 | 用词典对 rock_name/description 做确定性、可审计的术语替换 | known(MVP operator.py) |
| CAP02 | 审查记录构建 | 从源数据与词典生成可审计的逐行规范化预览与统计 | known(MVP core.py) |
| CAP03 | 确认绑定与应用 | 校验确认单、源数据与词典指纹后应用规范化并写新版本 | known(MVP binding.py) |
| CAP04 | 对话式审查编排 | 引导 Agent 完成 预览→展示对照→确认→应用 的短程交互 | known(MVP SKILL.md) |
| CAP05 | 接入后步骤菜单 | 数据接入完成后列出可选工作步骤供用户选择 | known(用户需求 R02) |

## Architecture Allocation

| Capability | Decision | Elements |
|---|---|---|
| CAP01 | operator | ddprocessing.terminology_normalization |
| CAP02 | tool | run_terminology_normalization |
| CAP03 | tool | run_terminology_normalization |
| CAP04 | skill | terminology-normalization |
| CAP05 | skill | data-ingestion |

## Operators

| Name | Scope | Action | Capability | Input | Output | Used By |
|---|---|---|---|---|---|---|
| ddprocessing.terminology_normalization | domain | REUSE | 词典术语匹配替换 | text + LexiconEntry | NormalizedText(文本+spans) | run_terminology_normalization |
| parse_geology_naming_elements | domain | NEW(留接口) | 定名要素解析 | rock_name+description | parsed_elements | — |
| generate_suggested_name | domain | NEW(留接口) | 建议定名生成 | parsed_elements+rock_name | suggested_name | — |

> 两个 NEW Operator 仅作接口占位登记，本期不写代码、不建契约、不生成测试；接口以 review schema 预留 `suggested_name` / `parsed_elements` 字段（默认 null）承载。

## Tools

| Name | Action | Purpose | Modules | Operators | Test Cases |
|---|---|---|---|---|---|
| run_terminology_normalization | EXTEND | 预览或应用地质术语规范化；应用前必须使用 preview 返回的 confirmation_id | resolve_dataset_id / load_dataset / load_lexicon / prepare_lexicon_entries / build_terminology_review / route_action / apply_review_columns / consume_confirmation / save_dataset_snapshot / mark_terminology_review_applied | ddprocessing.terminology_normalization | 现有 20 项 + preview 对照字段 + apply 语义回归 |
| run_lexicon_management | EXTEND(apply deprecated) | 管理词典操作：扫描未登记词、提取指标关键词 | route_action(scan/keywords 保留, apply deprecated) | extract_unique_tokens / filter_unmapped_terms / extract_indicator_keywords | scan/keywords 保留测试 |

## Skills

| Name | Action | Purpose | Tools | HITL | Validation |
|---|---|---|---|---|---|
| terminology-normalization | NEW | 引导 Agent 完成地质术语规范化审查：预览→对照→确认→应用 | run_terminology_normalization | 预览后等待确认 | 替换计数合理/新版本存在/原字段未覆盖/normalized_* 存在 |
| data-ingestion | EXTEND | 数据接入后列出步骤菜单 | — | 接入后等待选择 | 用户做出明确选择 |
| feature-extraction | KEEP | 特征评分(存留待定) | run_feature_scoring | — | — |

## Parameter Flow

| Parameter | Owner | Class | Binding | Tool API | Skill | Resolution |
|---|---|---|---|---|---|---|
| action | tool.run_terminology_normalization | user | tool_api explicit | required | user | user |
| dataset_id | tool.run_terminology_normalization | derived | tool_internal derive_and_validate | none | none | derived |
| domains | tool.run_terminology_normalization | user | tool_api explicit | optional | auto | default |
| confirmation_id | tool.run_terminology_normalization | derived | tool_internal derive_and_validate | none | none | derived |
| action | tool.run_lexicon_management | user | tool_api explicit | required | user | user |
| dataset_id | tool.run_lexicon_management | derived | tool_internal derive_and_validate | none | none | derived |
| domains | tool.run_lexicon_management | user | tool_api explicit | optional | auto | default |

## Refactor Mapping

| 当前代码 | 当前职责 | 问题 | 目标层级 | 动作 | 目标产物 |
|---|---|---|---|---|---|
| run_terminology_normalization | 术语规范化预览与应用 | preview 未含原始↔规范化对照字段 | tool | REFACTOR | run_terminology_normalization |
| run_lexicon_management.apply | 旧词典直接替换 | 顺序替换+覆盖源列，无审查确认审计 | tool | DELETE | null |
| feature-extraction | 词典映射+特征评分 | 是否保留未定 | skill | KEEP | null |
| terminology-normalization | 术语规范化审查 | 需独立成模块 | skill | REFACTOR | terminology-normalization |
| data-ingestion | 数据接入引导 | 接入后缺步骤菜单 | skill | REFACTOR | data-ingestion |
| —（缺失） | — | — | skill | NEW | terminology-normalization 独立模块 |

行为保持说明：术语规范化替换算法与预览/应用闭环行为不变；仅扩展 preview 输出字段与 Skill 编排方式。
测试处置：保留 MVP 20 项测试；新增 preview 对照字段完整性测试；新增 apply 语义不变回归测试。

## Development Tasks

| ID | Layer | Task | Dependency | Status |
|---|---|---|---|---|
| D01 | operator | 复用 MVP ddprocessing.terminology_normalization，预留 suggested_name/parsed_elements 接口字段 | — | todo |
| D02 | tool | 扩展 run_terminology_normalization preview：change_samples 增加 original/normalized rock_name 与 description 对照字段 | D01 | todo |
| D03 | tool | 标记 run_lexicon_management(action=apply) deprecated 并移除 feature-extraction 调用 | — | todo |
| D04 | skill | 重写 terminology-normalization/SKILL.md 为对话式审查编排(独立模块) | D02 | todo |
| D05 | skill | 扩展 data-ingestion/SKILL.md 增加接入后步骤菜单 | — | todo |
| D06 | test | 新增 preview 对照字段完整性测试 | D02 | todo |
| D07 | test | 新增 apply 语义不变回归测试 | D02 | todo |
| D08 | registry | 更新 config.yaml 注册与 artifacts manifest 生成 | D02,D03,D04,D05,D06,D07 | todo |

## HITL Record

| Checkpoint | 时间 | 必须确认条目 | 用户修改 | 结果 |
|---|---|---|---|---|
| #1 需求边界 | 2026-10-09 | R01–R24 | 定名解析/建议定名留接口不实现；词典不扩展；Agent 接入后列步骤菜单；旧 apply deprecated；审查交互收敛为对话对照 | 通过 |
| #2 架构拆分 | 2026-10-09 | O01–O03 / T01–T03 / S01–S03 | 全部确认；feature-extraction 本次保持原样待决策 | 通过 |
| #3 最终确认 | 待定 | F## | — | 冻结 |
