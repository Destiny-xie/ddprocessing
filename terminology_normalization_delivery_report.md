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
| 用户确认后 apply 生成不可变新表 revision 且原字段不覆盖 | ✅ | test_binding.py `test_apply_creates_r2_and_preserves_r1`（geology_interval r2 含 normalized_*，r1 与 rock_name 保留） |
| 确认单不可重放 | ✅ | test_binding.py `test_confirmation_replay_no_r3`（blocked 且无 r3） |
| 无变化返回 no_changes 不创建确认单/新 revision | ✅ | binding.py no_changes 分支 + `test_same_lexicon_second_preview_no_changes` |
| 审查记录保存 review_id 并可追溯 revision/hash | ✅ | `test_review_tracks_source_applied_revision`（source/applied table+revision+hash） |
| 对话展示原始定名↔规范化定名对照 | ✅ | D02 新增 original_*/normalized_* 对照字段（test_core.py `test_review_keeps_original_and_normalized_contrast_fields`） |
| 定名审查显式绑定 geology_interval，缺失即阻塞 | ✅ | `test_preview_blocked_when_table_missing`（不回退 fixture） |
| apply 不再更新根级 vN / active_dataset_version | ✅ | `test_root_v1_not_generated_by_apply` + `test_active_dataset_version_not_modified` |
| 二次 preview 读取 latest（r2） | ✅ | `test_second_preview_reads_r2` |
| preview 后 revision 变化 → 旧 confirmation 被阻塞 | ✅ | `test_apply_blocked_when_latest_changed_after_preview` |
| revision 指针损坏 → fail closed | ✅ | `test_corrupt_pointer_fails_closed` |

### 4.2 测试结果

- 术语规范化套件：**31 passed**（operator 20 + tool 11，含表 revision 绑定、no_changes、并发冲突、指针损坏等）
- feature-extraction + lexicon 套件：**10 passed**（修复 `.runnable`→`.func` 陈旧调用，apply 测试改为 deprecated 断言）
- 全 `app/ddprocessing` 套件：**65 passed / 1 failed**（唯一失败 `TestSplitDataframe::test_missing_row_id_column` 为 **HEAD 提交前已存在**的陈旧测试断言，与本次改动无关，`git stash` 验证在 HEAD 下同样失败）
- checkers：`opcheck PASS_WITH_CONDITIONS`（4 个人审项，无 MUST 失败）、`toolcheck PASS_WITH_CONDITIONS`（Runtime 集成证据需仓库级人工确认）、`skillcheck PASS`

### 4.3 verify_delivery.py

对交付根 `backend/app/ddprocessing` 运行：6 ERROR / 2 WARN。**全部为结构校验器按平台模板（`tools/<name>/`、`operators/<technical-category>/`、`skills/` 在 backend 下）的落位假设与实际仓库结构不匹配**——本仓库工具为 `tools/run_*.py` 扁平 + `tools/terminology_normalization/` 能力包、算子为 `operators/` 扁平、skill 在 `skills/custom/ddprocessing/`（gitignored）。已按 M01–M03 方案 A 确认：以仓库现状为权威，不套平台模板。ERROR/WARN 全部归因于校验器模板假设，非真实结构缺陷。

### 4.4 表级 revision 落盘行为（方案 B）

```text
datasets/{dataset_id}/
  tables/geology_interval.csv            # legacy 平铺兼容副本（保留，接入初始化时与 r1 一致）
  tables/geology_interval/r1.csv         # 权威 revision（数据接入初始化）
  tables/geology_interval/r2.csv         # 定名审查 apply 后（含 normalized_*，r1 保留）
  tables/geology_interval_revisions.json # 表 revision 指针（latest→2，含 sha256/columns/reason）
  v1.csv                                 # legacy 根级视图（暂保留，后续阶段移除）
```

- preview 统一经 `load_table_revision()` 解析 latest；指针缺失时惰性初始化 r1（从平铺 CSV 复制）。
- apply 经 `save_table_revision()` 原子写 rN+1（临时文件→替换），CSV 成功后才更新指针；`expected_revision` 冲突即阻塞。
- 定名审查不再写根级 `save_dataset_snapshot()`，不更新 `active_dataset_version`。

## 5. 偏差与开发期决策

| ID | 内容 | Agent 候选方案 | 用户答复 |
|---|---|---|---|
| M01 | 交付目录模式：平台标准平行目录 vs 仓库原地扩展 | A 原地扩展（推荐）/ B 平行目录 | **方案 A 确认** |
| M02 | 重构输出目录 | 仓库现有结构原地落位 | 确认 |
| M03 | Tool 文件类别（六件套 vs 现有 binding/core） | 沿用现有 binding.py/core.py/contract.schema.json | 确认 |
| E01 | `verify_delivery.py` 平台模板落位假设与仓库结构不符 | 以仓库现状为权威，不套模板 | 方案 A 确认 |
| E02 | 既有 `test_feature_extraction.py` 使用 `.runnable.invoke`（StructuredTool 无此属性，HEAD 已失败） | 改为 `.func(...)` 直调并更新 apply 测试为 deprecated 断言 | 随 D03/D07 一并修复 |
| A1 | 表 revision 指针 + latest resolver + 原子更新/冲突检查 | `load_table_revision()` / `save_table_revision()`，expected_revision=0 初始化 r1 | 确认（PASS_WITH_CONDITIONS） |
| A2 | 保留 legacy v1.csv，不更新根级版本与 active_dataset_version | 定名审查不再 `save_dataset_snapshot` | 确认 |
| A3 | 本轮不迁移 QC 等消费方，但同步改 Repository/接入初始化/契约/测试 | 已改 dataset_repository + run_data_ingestion + Review/Confirmation 契约 + 测试 | 确认 |
| E03 | Tool 决策级别 | 持久化对象从"根数据集版本"变为"表 revision"，记 new_major_version（函数参数不变，结果/状态/副作用语义变化） | 采纳 |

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
| backend/app/ddprocessing/repositories/dataset_repository.py | repo | A1（load_table_revision/save_table_revision） |
| backend/app/ddprocessing/repositories/terminology_review_repository.py | repo | A2（mark applied_revision/hash） |
| backend/app/ddprocessing/tools/run_data_ingestion.py | tool | A1（接入初始化 r1 + 指针） |
| backend/app/ddprocessing/tools/terminology_normalization/tool.spec.yaml | tool | E03（表 revision 契约） |

## 7. 用户验收（HITL #2）

待确认条目：
- **D01** `[必须确认]` 交付物与任务状态如上表，术语套件 31 passed（含表 revision 绑定/并发/指针损坏），feature+lexicon 10 passed；唯一失败为 HEAD 前已存在的 split_dataframe 陈旧断言（非本 feature 引入）
- **D02** `[必须确认]` 方案 B 表级 revision 改造已落地：preview 读 latest revision、apply 原子写 rN+1、不再动根级 vN/active_dataset_version；legacy v1.csv 保留
- **D03** `[默认即可]` checkers PASS_WITH_CONDITIONS / PASS 可接受（人审项留给审批）；tool 记 new_major_version 语义（E03）

用户答复：______
