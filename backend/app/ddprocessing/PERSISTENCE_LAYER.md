# DDProcessing v2.0 持久化文件说明

## 目录结构总览

```
.deer-flow/ddprocessing/
├── confirmations/              ← 确认操作记录
├── datasets/                   ← 数据集注册与版本快照
│   └── {dataset_id}/
│       ├── meta.json
│       ├── v{n}.csv
│       ├── changelog.txt
│       └── repair_logs/
│           └── repair_{id}.json
├── results/                    ← 分析结果报告
│   ├── quality_{id}.json
│   ├── repair_{id}.json
│   ├── cleaning_{id}.json
│   ├── mineralization_{id}.json
│   ├── statistics_{id}.json
│   ├── profile_{id}.json
│   └── artifact_{id}.json
└── versions/                   ← v1.0 遗留（已废弃）
    └── merged_v1.csv
```

> **生命周期**：所有文件为全局持久化，不随前端对话删除而清理。
> `confirmations/` 中的已消费记录会在 7 天后自动清理。

---

## 1. confirmations/ — 确认操作记录

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/confirmations/{confirmation_id}.json` |
| **来源** | `repositories/confirmation_repository.py` → `save_confirmation()` |
| **触发工具** | `preview_auto_fix_tool` |
| **内容** | `PendingConfirmation` 对象 |

```json
{
  "confirmation_id": "fca94f35-...",
  "action_type": "apply_auto_fix_tool",
  "preview_payload": {
    "issue_count": 1,
    "action_count": 3,
    "affected_holes": ["ZKTEST002"],
    "repair_actions": [
      {"action_type": "fix_sample_length", "before_value": "2.6", "after_value": "2.50", ...}
    ],
    "estimated_changes": "..."
  },
  "created_at": "2026-06-15T06:29:00Z",
  "expires_at": "2026-06-15T07:29:00Z",
  "consumed": true
}
```

| 字段 | 说明 |
|------|------|
| `confirmation_id` | UUID，唯一标识一次确认操作 |
| `action_type` | 对应的写工具名，middleware 校验时比对 |
| `preview_payload` | 预览时的修复方案数据，apply 时用于执行 |
| `created_at` | 创建时间 |
| `expires_at` | 过期时间（默认 1 小时 TTL），过期后 middleware 拒绝 |
| `consumed` | 是否已被消费，已消费的不可重复使用 |

**作用**：
- middleware 校验 `apply_*` 工具调用的安全门禁
- 跨 run 持久化——preview 在 run 1 写入，run 2 的 middleware 从文件校验
- 一次性消费防重放

**清理**：已消费超过 7 天的自动删除（`save_confirmation()` 时触发）

---

## 2. datasets/ — 数据集注册与版本快照

### 2.1 数据集元数据

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/datasets/{dataset_id}/meta.json` |
| **来源** | `repositories/dataset_repository.py` → `register_dataset()` |
| **触发工具** | `fetch_cleaned_dataset` |

```json
{
  "dataset_id": "cleaned_3dbff3633e79",
  "source": "cleaned",
  "parent_dataset_id": null,
  "path": "D:\\...\\merged_test_data.csv",
  "row_count": 180,
  "column_count": 33,
  "created_at": "2026-06-12T06:27:00Z"
}
```

### 2.2 数据版本快照

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/datasets/{dataset_id}/v{n}.csv` |
| **来源** | `repositories/dataset_repository.py` → `save_dataset_snapshot()` |
| **触发工具** | `apply_auto_fix_tool`、`quarantine_selected_rows_tool` |
| **内容** | 完整的不可变 CSV 数据副本 |
| **版本规则** | 每次修复递增版本号（v1 → v2 → v3...），旧版本不覆盖 |

### 2.3 版本变更日志

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/datasets/{dataset_id}/changelog.txt` |
| **来源** | `save_dataset_snapshot()` |
| **内容** | 每行一条版本记录 |

```
[2026-06-15T06:29:02Z] v1: apply_patch: 3 actions (180行)
[2026-06-15T10:24:00Z] v2: apply_patch: 1 actions (180行)
```

### 2.4 修复日志

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/datasets/{dataset_id}/repair_logs/repair_{id}.json` |
| **来源** | `repositories/result_repository.py` → `save_repair_log()`（带 dataset_id 参数） |
| **触发工具** | `apply_auto_fix_tool` |
| **内容** | `RepairResult` 对象 |

```json
{
  "confirmation_id": "fca94f35-...",
  "applied_count": 3,
  "skipped_count": 0,
  "log": [
    {
      "hole_id": "ZKTEST002",
      "from_depth": 10.0, "to_depth": 12.5,
      "action_type": "fix_sample_length",
      "before_value": "2.6",
      "after_value": "2.50",
      "reason": "样长 2.6 与计算值 2.50 不一致，已修正"
    }
  ],
  "new_version": 1,
  "created_at": "2026-06-15T06:29:02Z"
}
```

---

## 3. results/ — 分析结果报告

所有报告由 `repositories/result_repository.py` 的 `_save_json()` 写入。

### 3.1 质控报告

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/results/quality_{id}.json` |
| **来源** | `save_quality_report()` |
| **触发工具** | `run_drillhole_qc_summary_tool` |
| **内容** | `QualityReport`：全部 11 项检测结果 + `QualityIssueSummary`（fatal/high/medium/low 计数） |

### 3.2 修复日志（v1.0 遗留路径）

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/results/repair_{id}.json` |
| **来源** | `save_repair_log()`（不带 dataset_id 参数时） |
| **触发工具** | v1.0 `apply_quality_fix`（已废弃） |
| **状态** | 不再新增，现有文件可安全清理 |

### 3.3 清洗确认记录

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/results/cleaning_{id}.json` |
| **来源** | `save_cleaning_profile()` |
| **触发工具** | `confirm_cleaning_strategy` |
| **内容** | `CleaningConfirmation`：report_id、dataset_id、用户选择的清洗方式覆盖 |

### 3.4 矿化识别结果

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/results/mineralization_{id}.json` |
| **来源** | `save_mineralization_result()` |
| **触发工具** | `run_mineralization` |
| **内容** | `MineralizationReport`：矿化段列表、置信等级、类型分类 |

### 3.5 统计结果

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/results/statistics_{id}.json` |
| **来源** | `save_statistics_result()` |
| **触发工具** | 分组统计 / 特征分析工具 |
| **内容** | `StatisticsResult`：分组统计表、图表数据、洞察摘要 |

### 3.6 数据画像报告（v1.0 遗留）

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/results/profile_{id}.json` |
| **来源** | `save_profile_report()` |
| **触发工具** | v1.0 `profile_dataset`（已废弃） |
| **状态** | 不再新增，功能由 data-ingestion 流程替代 |

### 3.7 图件 Artifact

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/results/artifact_{id}.json` / `.csv` / `.zip` |
| **来源** | `repositories/artifact_repository.py` |
| **状态** | 待 A8 阶段实现 |

---

## 4. versions/ — v1.0 遗留

| 项 | 说明 |
|----|------|
| **路径** | `.deer-flow/ddprocessing/versions/merged_v1.csv` |
| **来源** | v1.0 `save_dataset_version()` |
| **状态** | **已废弃**，v2.0 使用 `datasets/` 替代。可安全删除 |

---

## 5. 工具 → 文件对照表

| 工具 | 写入的文件 |
|------|-----------|
| `preview_auto_fix_tool` | `confirmations/{cid}.json` |
| `apply_auto_fix_tool` | `datasets/{ds_id}/v{n}.csv`、`datasets/{ds_id}/changelog.txt`、`datasets/{ds_id}/repair_logs/repair_{id}.json` |
| `quarantine_selected_rows_tool` | `datasets/{ds_id}/v{n}.csv`、`datasets/{q_id}/v1.csv` |
| `fetch_cleaned_dataset` | `datasets/{ds_id}/meta.json` |
| `confirm_cleaning_strategy` | `results/cleaning_{id}.json` |
| `run_drillhole_qc_summary_tool` | `results/quality_{id}.json` |
| `run_mineralization` | `results/mineralization_{id}.json` |
| 统计工具 | `results/statistics_{id}.json` |

## 6. 文件清理策略

| 目录 | 策略 |
|------|------|
| `confirmations/` | 已消费超过 7 天 → 自动删除（`save_confirmation()` 时触发） |
| `datasets/` | 无自动清理，建议在对话结束后由用户决定是否保留 |
| `results/` | 无自动清理，`delivery` 打包时会聚合使用 |
| `versions/` | 可安全删除整个目录 |
