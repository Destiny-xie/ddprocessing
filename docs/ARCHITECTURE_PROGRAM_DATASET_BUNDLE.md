# Architecture Program: Dataset Bundle 化重构

> 状态：Program 级 ADR（HITL 决策已确认）
> 日期：2026-10-12
> 性质：**跨层公共能力重构**（非开发标准变更，依据 META-CHG-001）
> 关联：`terminology_normalization_manifest.yaml`（已冻结的定名 MVP，保持不动）

## 1. 目标

取消"单表代表整个数据集 + 统一 v1.csv 作为下游数据源"的概念，改为**六表作为数据集的权威事实源**，下游按需构造派生视图：

- 数据集对外使用**整体 Bundle Version**；
- 内部每张表使用**不可变 revision + lineage**；
- 定名审查显式绑定 `geology_interval`，缺失即阻塞，不回退；
- QC 按规则声明所需表，区分单表 QC / 跨表 QC；
- 柱状图、剖面图按业务构造专用视图；
- 旧宽表只作为**可重建的派生视图 / legacy 兼容**，不作为持久化权威。

## 2. 分层定位

依据 META-LAYER-002：Repository 不是新层，是 **Tool 的 Runtime Adapter / 持久化适配器**。

- 六表加载、Bundle 版本解析、持久化 → **Tool 的 IO/Adapter 段**；
- 表连接、区间匹配、轨迹计算等纯计算 → **Operator**；
- Repository 作为 Tool Adapter 的共享实现细节，不获得独立层身份。

## 3. 功能边界（拆分，不冻结为单一 Manifest）

按依赖顺序推进，每个 Feature 独立 Manifest、独立验收：

```text
F1 Dataset Bundle Foundation
   ↓（稳定后）
F2 Terminology Bundle Integration ┐ 可并行；先用 F2 验证版本链路（只改一张表，复杂度最低）
F3 Table-aware QC                ┘
   ↓
F4 Borehole Column View
   ↓
F5 Exploration Section View
```

- 现有 `terminology_normalization_manifest.yaml` 保持冻结；F2 适配另建 Manifest。
- 顶层本 Program 记录共同契约，不承载具体 Feature 验收。

## 4. 兼容策略（分阶段弃用，不按固定日期）

- **阶段 A 双轨兼容**：保留 `load_dataset()` / `save_dataset_snapshot()`，但限定仅支持 `legacy_flat` 数据集或显式派生视图，不再对六表 Bundle 自动选择主表；新增 `load_table()` / `load_tables()` / `load_bundle_manifest()` / `save_bundle_snapshot()`；新增/修改的 Tool 不得继续用 `load_dataset()` 读六表 Bundle。
- **阶段 B 调用方迁移**：逐个迁移 定名审查 / QC / 统计 / 矿化 / 品位对比 / 特征评分 / 成果交付 / 图表。
- **阶段 C 弃用**：仅当 全部六表消费方迁移完成 + 全仓无新增调用方 + legacy fixture 仍有兼容测试 + 新旧结果差异说明 + 人工批准 后，标记 deprecated。
- **阶段 D 删除**：至少跨过一个完整稳定迁移版本；删除属破坏性兼容变更，须人工批准（META-GOV-005），Coding Agent 不得自行批准。

不保留含义模糊的单一 `v1.csv`：旧 Tool 各自所需的宽表以显式 legacy 视图落位（如 `legacy_views/geology_interval_flat.csv`、`legacy_views/sample_analysis_flat.csv`），并标记 legacy。

## 5. 版本模型

- **外部身份**：`dataset_id` + `bundle_version`；
- **内部 lineage**：`table_name` + `table_revision` + `parent_revision` + `schema_version` + `content_hash`；
- **原子性**：同一 `bundle_version` 下六表 revision 构成一致快照；更新单表 → 产生新 `bundle_version`，仅该表 revision 递增，其余表 revision 不变（存储友好、回退友好、跨表操作安全）。

Manifest 示意：

```yaml
dataset_id: ingestion_xxx
bundle_version: 2
parent_bundle_version: 1
tables:
  hole_record:      { revision: 1, path: tables/hole_record/r1.csv, schema_version: 1, hash: ... }
  survey_record:    { revision: 1, path: tables/survey_record/r1.csv, schema_version: 1, hash: ... }
  geology_interval: { revision: 2, parent_revision: 1, path: tables/geology_interval/r2.csv, schema_version: 1, hash: ... }
  sample_assay:     { revision: 1, path: tables/sample_assay/r1.csv, schema_version: 1, hash: ... }
  hole_structure:   { revision: 1, path: tables/hole_structure/r1.csv, schema_version: 1, hash: ... }
  geological_event: { revision: 1, path: tables/geological_event/r1.csv, schema_version: 1, hash: ... }
```

## 6. QC 迁移（按规则声明所需表，不保留宽表列契约）

建议规则映射（Feature 3 内分阶段）：

```python
QC_RULE_INPUTS = {
    "collar_coordinate":      ("hole_record",),
    "survey_angle_range":     ("survey_record",),
    "geology_interval_continuity": ("geology_interval",),
    "sample_length":          ("sample_assay",),
    "sample_core_length":     ("sample_assay",),
    "length_consistency":     ("hole_record", "survey_record", "sample_assay"),
}
```

- **QC-1 契约冻结**：每条规则明确 输入表 / 必填字段 / 输出 issue 类型 / 缺表行为 / 来源 row_id / 单表或跨表；不改算法。
- **QC-2 迁移单表规则**：可用 Operator `compatible_extend` 或在语义差异较大时新建 Operator。
- **QC-3 重构跨表规则**（如 `detect_length_inconsistency` 输入从宽表变为三表）：改变 Operator 输入契约，按 `new_major_version` 或新 Operator 处理，不伪装兼容扩展。
- **QC-4 新旧对照**：旧宽表仅用于 characterization test / compatibility fixture / 差异报告，不作为生产数据源。
- 结果记录需区分：`executed` / `skipped_not_applicable` / `blocked_missing_table` / `failed`；缺表不得返回"0 个异常"。

## 7. 定名审查绑定（Feature 2）

- `preview` 与 `apply` 都读取**同一 bundle version**；
- 显式绑定 `geology_interval`，该表缺失 → 阻塞，不回退；
- apply 生成新 `bundle_version`，仅 `geology_interval` revision 递增，其余五表保持不变；
- 原字段不覆盖；审查记录绑定 表名 / 表 revision / bundle version。

## 8. 变更治理

每个 Feature 需：Feature Manifest + 层级决策 + 契约 + 测试 + ChangeRecord；不触发 StandardChangeRecord / Forward Conformance Eval。若过程中发现标准无法表达 Dataset Bundle 而需新增规则或 checker，单独发起标准变更。
