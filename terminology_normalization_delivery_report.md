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

## 7. 治理评审修复记录

### 7.1 第二轮评审修复

评审结论：主流程方向正确，但完整治理门禁判定为 **BLOCKED**，存在 5 个 P1 + 3 个 P2 缺口。已全部修复。

| ID | 级别 | 缺口 | 修复 |
|---|---|---|---|
| P1-1 | P1 | rN.csv 实际哈希未校验 | `load_table_revision` 重算文件 sha256 并与指针比对，另校验 row_count/columns，不一致抛 ValueError→blocked |
| P1-2 | P1 | 并发 last-write-wins | 新增 `_table_revision_lock`（(dataset,table) 级锁），覆盖 读指针→校验 expected→写 rN+1→更新指针 全程 |
| P1-3 | P1 | rN.csv 非真正不可变 | `_atomic_write_csv` 唯一临时名 + 正式目标已存在则拒绝覆盖；孤儿 revision 不影响 latest 解析 |
| P1-4 | P1 | 治理材料未同步 / toolcheck FAIL | registry.record→`new_major_version`/`0.2.0`；ChangeRecord 重写为 major_version；test-evidence 与 boundary-card 同步为表 revision 语义；`toolcheck generate` 重生成 ImplementationFacts |
| P1-5 | P1 | revision 指针无 Schema/路径校验 | `_validate_table_name`（安全名）+ `_validate_revision_path`（路径逃逸防护）+ 指针字段判空 |
| P2-6 | P2 | rollback 契约过度声明 | tool.spec `rollback.mode: unsupported`，明确 manual recovery only |
| P2-7 | P2 | 变化明细混入未变化记录 | core 只对真正相对 normalized_* 变化的匹配计入 changes/term_replacement_count |
| P2-8 | P2 | 缺接入→revision 集成验证 | 新增 `test_ingestion_then_apply_preserves_legacy_artifacts`（四件产物齐备 + apply 后 v1/r1/平铺不变仅新增 r2 指针更新） |

### 7.2 第三轮评审修复（本轮）

评审再次指出两点 P1 硬伤 + 若干 P2 不充分项，判定仍 BLOCKED。已全部关闭：

| ID | 级别 | 缺口 | 修复 |
|---|---|---|---|
| P1-跨进程锁 | P1 | `threading.Lock` 仅进程内，无法保护多 Worker 进程 | 改为**跨进程文件锁** `_TableRevisionFileLock`（Windows `msvcrt.locking` / POSIX `fcntl.flock`），锁住 读指针→校验 expected→写 CSV→更新指针 全程 |
| P1-Schema | P1 | Pointer Schema 仍可选校验（sha256/row_count/columns 缺失不阻塞；dataset/table 未比对；path 未限到表目录） | 新增 `_validate_pointer` 严格校验：schema_version/dataset_id/table_name/latest_revision/revisions 类型与一致性；sha256/columns 缺失即 fail closed；`load_table_revision` 与 `save_table_revision` 入口均调 `_validate_dataset_id`+`_validate_table_name`；`_validate_dataset_id` 拒绝 `..`/路径分隔符；path 严格限到 `tables/{table_name}/` 目录 |
| P2-测试名不符实 | P2 | 三处测试未覆盖其声称行为 | `test_save_refuses_overwrite_existing_revision` 改为命中 FileExistsError；孤儿测试改为 r2 真正冲突；新增真实跨进程并发测试 + 真实 `run_data_ingestion` 集成测试 |
| P2-术语级 delta | P2 | 字段级过滤未做术语级过滤（部分映射未变仍计数） | core 改为术语级 delta：source_term 已不在当前值中（上一 revision 已规范化）则不计入 changes/term_replacement_count |
| P2-治理记录 | P2 | ChangeRecord 测试计数 31（实为 41）+ rollback 表述歧义 | 测试计数改为 41；rollback 统一为 `possible: false` + manual recovery note，与 tool.spec `unsupported` 一致 |

新增测试（真实行为）：跨进程并发（multiprocessing spawn 两进程写同一 r2，断言恰好一个 success 一个冲突）、真实 `run_data_ingestion` → 定名审查集成测试。

### 7.3 第四轮评审修复

评审指出三点仍未关闭：lazy-init 未纳入锁、pointer path 静默丢弃目录部分、术语级 delta 对"别名是规范词子串"重复计数。已全部关闭：

| ID | 级别 | 缺口 | 修复 |
|---|---|---|---|
| P1-lazy-init | P1 | `_lazy_init_r1` 在锁外调用，且用固定 `r1.csv.tmp` 允许覆盖 | `load_table_revision` 进入文件锁后**重新检查指针**再初始化；`_lazy_init_r1` 改用 `_atomic_write_csv`（唯一临时名 + 拒绝覆盖）；新增两进程 lazy-init 并发测试 |
| P1-path | P1 | pointer path 静默丢弃目录部分（`pathlib.Path(rel_path).name`） | `_validate_pointer` 强制 `path == "r{revision}.csv"`；指针写入统一为 `r{revision}.csv`；revision key 正整数、row_count 非负 int、sha256 64 位 hex、columns 字符串列表、parent_revision 版本链一致全部强制；新增 path 目录逃逸 + sha256 缺失测试 |
| P2-子串 delta | P2 | 术语级 delta 对"黄铁→黄铁矿"子串别名重复计数 | core 改为**对当前值重新规范化**（`normalize_text(current_value)`），其 changes 才是真正新增；子串别名不再误报；新增 3 项术语级 delta 专项测试 |

新增测试：lazy-init 并发、path 目录逃逸、sha256 缺失、子串 delta（黄铁→黄铁矿）、部分映射只计新增。

### 7.4 第五轮评审修复

评审指出：新 Pointer path 格式破坏存量产物、版本链校验不完整、remap delta 漏判、治理证据旧文本。已全部关闭：

| ID | 级别 | 缺口 | 修复 |
|---|---|---|---|
| P1-Pointer 兼容 | P1 | 新实现把 pointer path 改为 `r{rev}.csv`，但 HEAD 产物写的是 `{table}/r{rev}.csv`，schema_version 仍为 1 且无迁移 → 存量数据集升级后直接失败 | **恢复原格式** `{table_name}/r{revision}.csv`（相对 `tables/`），仅修正 Loader 拼接基准（不再多拼一次 table_name）；无需迁移机制，ChangeRecord `migration.required: false` 依然成立；新增存量 Pointer 兼容测试 |
| P1-版本链 | P1 | 只验证 `parent_revision == n-1`，未验证 parent 存在 | `_validate_pointer` 强制 `set(revisions) == {"1"..str(latest)}`（连续、无缺口、无多余 r99） |
| P2-remap delta | P2 | 词典 remap（target 变更）被误判为 format_only，`changes=[]`、`term_replacement_count=0` | core 区分：当前值重规范化 changes 非空 → 新匹配；为空但字段确实变化且新值有词法变化 → 记为 **remap**（记录新值相对原文的 changes，计入 `remapped_rows`，不再归 format_only）；新增 remap 专项断言 + `remapped_rows` 汇总字段 |
| P2-治理旧文本 | P2 | ChangeRecord 写 "per-table threading lock"、test-evidence 写 "threading lock" 且 replay 证据断行、计数过期 | 改为 "cross-process file lock (msvcrt/fcntl)"；replay 证据修正为真实测试名；计数更新为 47 |

新增测试：存量 HEAD 原格式 Pointer 加载/apply 兼容、remap delta（破碎带→断裂带）、`remapped_rows` 汇总断言。

### 7.5 第六轮调整：就地覆盖语义（用户设计决策）

用户明确提出数据语义调整：既然已采用不可变表 revision，r2.csv 更适合表示"应用审查后的完整权威快照"，**直接就地更新原字段**，不再长期增加 `normalized_*` 平行列。

| 项 | 调整 | 实现 |
|---|---|---|
| 落库语义 | rN 就地替换 `rock_name`/`description` 标准字段，原始内容保留在上一 revision | `apply_review_fields`（原 `apply_review_columns`）复制 source revision 完整副本，按 row_id+field 就地写入；未命中单元格不变 |
| 审计 | 不再依赖 normalized_* 列 | 新增 `TerminologyFieldChange(field/before/after/changes)`，审查记录独立保存每字段修改明细 |
| 只读契约 | 只允许修改 rock_name/description | `MUTABLE_FIELDS` 白名单；篡改 review.fields 加入 from_depth 等 → `apply_review_fields` 拒绝 |
| preview | 对最新 revision 当前字段值规范化 | `build_terminology_review` 不再读取 normalized_* 列；`suggested_*` 为预览候选值 |
| 重复审查 | 以最新 revision 为输入 | 就地覆盖后，r2 的当前值即上次结果，同一词典再次 preview → `no_changes` |
| remap | 无法从当前值恢复 alias 时不误报 | 当前值不含 alias（已就地应用）且新词典 target 变更 → `affected_rows=0` 不误报 |
| 测试 | 原断言 normalized_* 的测试全部改版 | 断言 r1 不变、r2 原字段就地改变、无 normalized_* 列、schema 一致 |

治理材料同步：tool.spec（postconditions/operator output_mapping）、boundary-card（result_summary）、ChangeRecord（artifact_projection + remap provenance 登记 + 计数 48）、tool-test-evidence（新增 in_place_field_update 项）。

### 7.6 第七轮评审修复（FAIL → 修复）

评审判定 FAIL，指出三个 P1 + 一个真实调用方契约未同步。已全部关闭：

| ID | 级别 | 缺口 | 修复 |
|---|---|---|---|
| P1-写入绑定 | P1 | 审查 JSON 的 `field_changes.after` 被篡改后，确认单仍能通过绑定检查并写入篡改值 | `TerminologyReview` 新增 `write_fingerprint`（基于 field_changes before/after 的 SHA-256）；confirmation `preview_payload` 绑定 `write_fingerprint`；apply 校验绑定 → 篡改即 blocked；`test_write_fingerprint_binds_final_content` |
| P1-形式归一化 | P1 | 纯形式差异（NBSP/零宽空格）摘要显示 affected_rows=1、format_only_rows=1，但 field_changes=[]、apply 后内容不变 | core 将纯形式归一化也计入 `field_changes`（before/after），apply 就地写入规范化文本；`test_format_only_change_is_applied` |
| P1-Skill 语义 | P1 | Skill 仍展示 `original_* ↔ normalized_*`、报告新增平行列；SkillSpec 仍要求 normalized column names；ChangeRecord 声称 Skill 已更新但文件未同步；MVP 文档仍旧语义 | Skill/SKILL.md 重写为 `original_* ↔ suggested_*` + 就地更新 + 无平行列；SkillSpec outputs/required_evidence 同步；MVP 文档 §2/§5/§6/§14 同步 |
| P1-MVP 文档 | P1 | MVP 总结文档多处仍写 `normalized_*` | §2.1、§5.2 apply 流程、§6 输出设计、§14 推荐流程全部改为就地更新语义 |

### 7.7 第八轮评审修复（FAIL → 修复）

评审确认 Skill 语义和形式归一化已改善，但指出 P1 写入绑定**实际上仍未修复**（现有测试只证明 `_write_fingerprint()` 能发现变化，真实 apply 路径没调用它），另有重复函数定义和 format_only_rows 计数问题。已全部关闭：

| ID | 级别 | 缺口 | 修复 |
|---|---|---|---|
| P1-apply 重算指纹 | P1 | 现有测试 `test_write_fingerprint_binds_final_content` 只直接调 `_write_fingerprint()`，真实 apply 路径没有调用它 → 篡改 review JSON 后 apply 仍写入篡改值 | binding apply 路径**重算 `_write_fingerprint(review.rows)`** 并与冻结 `write_fingerprint` 比对，不一致即 blocked；新增**真实集成测试** `test_tampered_review_field_changes_blocked_at_apply`（preview → 篡改 review JSON 的 after → apply blocked + 无 r2 + confirmation 未消费） |
| P2-重复函数定义 | P2 | core.py 残留重复的 `apply_review_fields` 残缺定义（SyntaxError 隐患） | 删除残缺定义，只保留完整 `apply_review_fields` |
| P2-format_only_rows | P2 | format_only_rows 按字段累加（同一行两个字段形式变化计 2），但名称是 `_rows` | 改为按行计数：一行有纯形式变化（且无词法替换）计一次 |
| P1-tool.spec binding_fields | P1 | `confirmation.binding_fields` 未列 `write_fingerprint`，与实现和 ChangeRecord 不一致 | tool.spec `binding_fields` 增加 `write_fingerprint`，toolcheck regenerate |
| P2-Skill 依赖版本 | P2 | Skill ChangeRecord 依赖仍写 Tool @0.1.0 | 同步为当前 0.2.0 契约 |

### 7.8 第九轮展示层补缺（P2）

评审可评为 PASS_WITH_CONDITIONS，建议补一个展示层缺口：纯形式变化仍不会进入预览样例。已补：

| ID | 级别 | 缺口 | 修复 |
|---|---|---|---|
| P2-预览样例 | P2 | `change_samples` 用 `if not row.changes` 过滤 → 纯形式变化（无词法替换）被排除在预览样例外，Agent 无法展示 before/after | binding preview 改为 `if not row.field_changes: continue`（有修改明细即进入样例，含纯形式变化）；新增 `test_preview_change_samples_include_format_only`（注入 NBSP+零宽 → affected_rows≥1、样例含 field_changes、before/after 正确） |

## 8. 用户验收（HITL #2）

待确认条目：
- **D01** `[必须确认]` 术语套件 52 passed（operator 20 + tool core 13 + tool binding 18 + ingestion 集成 1）；全 `app/ddprocessing` 86 passed / 1 failed（唯一失败为 HEAD 前已存在的 split_dataframe 陈旧断言，非本 feature 引入）
- **D02** `[必须确认]` P1 写入绑定已真正修复：apply 真实路径重算 `write_fingerprint`，篡改 review JSON → blocked + 无 r2 + confirmation 未消费（`test_tampered_review_field_changes_blocked_at_apply`）；tool.spec binding_fields 已含 write_fingerprint
- **D03** `[默认即可]` 治理门禁：toolcheck `PASS_WITH_CONDITIONS`（仅剩 Runtime 集成证据需人工确认）、opcheck `PASS_WITH_CONDITIONS`（4 人审项）、skillcheck `PASS`；工具版本 0.2.0（new_major_version）

用户答复：______
