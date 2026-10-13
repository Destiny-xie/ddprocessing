# 交付报告: terminology_normalization

> 本报告是 HITL #2 冻结对象。

## 1. 概览

| 项 | 值 |
|---|---|
| Manifest | `terminology_normalization_manifest.yaml`（manifest_version 2.0 / refactor_existing / HITL #3 冻结 2026-10-10） |
| 交付目录 | 项目现有结构原地扩展（`backend/app/ddprocessing/` + `skills/custom/ddprocessing/`） |
| 原代码目录 | 同仓库（EXTEND/KEEP 语义，方案 A 授权原地修改；见 §5） |
| 交付日期 | 2026-10-10 |

## 2. 架构映射表（HITL #1 确认）

| Manifest 元素 | 层 | 动作 | 目标路径 | 文件类别 | 状态 |
|---|---|---|---|---|---|
| ddprocessing.terminology_normalization | operator | REUSE | backend/app/ddprocessing/operators/terminology_normalization/ | 已有 operator.py+spec+测试 | 确认 |
| parse_geology_naming_elements | operator | NEW(占位) | 不生成代码，review schema 预留字段 | 占位登记 | 确认(M05) |
| generate_suggested_name | operator | NEW(占位) | 不生成代码，review schema 预留字段 | 占位登记 | 确认(M05) |
| run_terminology_normalization | tool | EXTEND | backend/app/ddprocessing/tools/terminology_normalization/ | binding.py / core.py / schemas/terminology.py | 确认 |
| run_lexicon_management | tool | EXTEND(apply deprecated) | backend/app/ddprocessing/tools/run_lexicon_management.py | 现有文件原地改 | 确认 |
| terminology-normalization | skill | NEW(独立模块) | skills/custom/ddprocessing/terminology-normalization/SKILL.md | SKILL.md 重写 | 确认 |
| data-ingestion | skill | EXTEND | skills/custom/ddprocessing/data-ingestion/SKILL.md | SKILL.md 加步骤菜单 | 确认 |
| feature-extraction | skill | KEEP(存留待定) | skills/custom/ddprocessing/feature-extraction/SKILL.md | SKILL.md 移除 apply 步骤 | 确认 |
| 测试 | test | — | tools/terminology_normalization/tests/ + tools/tests/test_feature_extraction.py | 新增对照字段测试 | 确认 |
| 注册 | registry | — | config.yaml / tools/__init__.py / agent profile / artifacts manifest | 原地更新 | 确认 |

## 3. 开发任务状态

| ID | 层 | 任务 | 状态 | 实现文件 |
|---|---|---|---|---|
| D01 | operator | 复用 MVP Operator，预留 suggested_name/parsed_elements 接口字段 | done | backend/app/ddprocessing/schemas/terminology.py |
| D02 | tool | 扩展 preview 输出对照字段（original/normalized rock_name/description） | done | tools/terminology_normalization/core.py + binding.py |
| D03 | tool | 标记 run_lexicon_management(apply) deprecated 并移除 feature-extraction 调用 | done | tools/run_lexicon_management.py + feature-extraction/SKILL.md |
| D04 | skill | 重写 terminology-normalization/SKILL.md 为对话式审查编排 | done | skills/custom/ddprocessing/terminology-normalization/SKILL.md |
| D05 | skill | 扩展 data-ingestion/SKILL.md 增加接入后步骤菜单 | done | skills/custom/ddprocessing/data-ingestion/SKILL.md |
| D06 | test | 新增 preview 对照字段完整性测试 | done | tools/terminology_normalization/tests/test_core.py + test_binding.py |
| D07 | test | 新增 apply 语义不变回归测试 | done | tools/terminology_normalization/tests/test_binding.py |
| D08 | registry | 更新 config.yaml 注册与 artifacts manifest | done | config.yaml / tools/__init__.py / profile configs / artifacts (opcheck/toolcheck/skillcheck generate) |

## 4. 测试与验收证据

### 4.1 success_criteria 逐条

| 条目 | 结果 | 证据 |
|---|---|---|
| 接入后 QC 前可预览 | ✅ | terminology-normalization Skill + preview 返回对照字段（test_binding.py） |
| 用户确认后 apply 生成不可变新版本且原字段不覆盖 | ✅ | test_binding.py `test_preview_then_confirmed_apply_creates_new_version`（v2.csv 含 normalized_*，rock_name 保留） |
| 确认单不可重放 | ✅ | test_binding.py replay 断言 blocked 且无 v3 |
| 无变化返回 no_changes 不创建确认单/版本 | ✅ | binding.py no_changes 分支 + 既有测试 |
| 审查记录保存 review_id | ✅ | terminology_review_repository + review 持久化断言 |
| 对话展示原始定名↔规范化定名对照 | ✅ | D02 新增 original_*/normalized_* 对照字段（test_core.py `test_review_keeps_original_and_normalized_contrast_fields`） |

### 4.2 测试结果

- 术语规范化套件：**21 passed**（原 20 + 新增 1 对照字段测试）
- feature-extraction + lexicon 套件：**10 passed**（修复 `.runnable`→`.func` 陈旧测试调用，apply 测试改为断言 deprecated 引导）
- 全 `app/ddprocessing` 套件：**55 passed / 1 failed**（唯一失败 `TestSplitDataframe::test_missing_row_id_column` 为 **HEAD 提交前已存在**的陈旧测试断言，与本次改动无关，`git stash` 验证在 HEAD 下同样失败）
- checkers：`opcheck PASS_WITH_CONDITIONS`（4 个人审项，无 MUST 失败）、`toolcheck PASS_WITH_CONDITIONS`（Runtime 集成证据需仓库级人工确认）、`skillcheck PASS`

### 4.3 verify_delivery.py

对交付根 `backend/app/ddprocessing` 运行：6 ERROR / 2 WARN。**全部为结构校验器按平台模板（`tools/<name>/`、`operators/<technical-category>/`、`skills/` 在 backend 下）的落位假设与实际仓库结构不匹配**——本仓库工具为 `tools/run_*.py` 扁平 + `tools/terminology_normalization/` 能力包、算子为 `operators/` 扁平、skill 在 `skills/custom/ddprocessing/`（gitignored）。已按 M01–M03 方案 A 确认：以仓库现状为权威，不套平台模板。ERROR/WARN 全部归因于校验器模板假设，非真实结构缺陷。

## 5. 偏差与开发期决策

| ID | 内容 | Agent 候选方案 | 用户答复 |
|---|---|---|---|
| M01 | 交付目录模式：平台标准平行目录 vs 仓库原地扩展 | A 原地扩展（推荐）/ B 平行目录 | **方案 A 确认** |
| M02 | 重构输出目录 | 仓库现有结构原地落位 | 确认 |
| M03 | Tool 文件类别（六件套 vs 现有 binding/core） | 沿用现有 binding.py/core.py/contract.schema.json | 确认 |
| E01 | `verify_delivery.py` 平台模板落位假设与仓库结构不符 | 以仓库现状为权威，不套模板 | 方案 A 确认 |
| E02 | 既有 `test_feature_extraction.py` 使用 `.runnable.invoke`（StructuredTool 无此属性，HEAD 已失败） | 改为 `.func(...)` 直调并更新 apply 测试为 deprecated 断言 | 随 D03/D07 一并修复 |

## 6. 交付物清单

| 文件 | 层 | 来源 |
|---|---|---|
| backend/app/ddprocessing/schemas/terminology.py | schema | D01 |
| backend/app/ddprocessing/tools/terminology_normalization/core.py | tool | D02 |
| backend/app/ddprocessing/tools/terminology_normalization/binding.py | tool | D02 |
| backend/app/ddprocessing/tools/run_lexicon_management.py | tool | D03 |
| skills/custom/ddprocessing/terminology-normalization/SKILL.md | skill | D04 |
| skills/custom/ddprocessing/data-ingestion/SKILL.md | skill | D05 |
| skills/custom/ddprocessing/feature-extraction/SKILL.md | skill | D03 |
| backend/app/ddprocessing/tools/terminology_normalization/tests/test_core.py | test | D06 |
| backend/app/ddprocessing/tools/terminology_normalization/tests/test_binding.py | test | D07 |
| backend/app/ddprocessing/tools/tests/test_feature_extraction.py | test | D07 |
| artifacts/*（operator/tool/skill manifest + facts + contract candidates） | registry | D08 (checkers generate) |
| backend/.deer-flow/agents/ddprocessing-agent/config.yaml | registry | D08 |
| backend/ddprocessing_agent/profile_assets/config.yaml | registry | D08（gitignored，本地生效） |

## 7. 用户验收（HITL #2）

待确认条目：
- **D01** `[必须确认]` 交付物与任务状态如上表，测试 21+10 通过，唯一失败为 HEAD 前已存在的 split_dataframe 陈旧断言（非本 feature 引入）
- **D02** `[必须确认]` 原地修改（方案 A）已执行，git status 佐证改动范围（见 §5）
- **D03** `[默认即可]` checkers PASS_WITH_CONDITIONS / PASS 可接受（人审项留给审批）

用户答复：______
