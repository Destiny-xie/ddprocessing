# DDProcessing v2.0 异常处理全流程数据流转

## 流程总览

```
S0: 数据接入 → S1: 质控检测 → S2: 异常处理（三路线）
                                  ├── 路线1: 自动修复 → 新版本快照
                                  ├── 路线2: 隔离继续 → clean + quarantine
                                  └── 路线3: 修改重传 → 标记废弃
```

---

## 示例数据

以 `merged_test_data.csv`（180行/10孔/28列）为例，其中 ZKTEST002 存在样长偏差。

---

## S0: 数据接入

### Step 1: 展示预处理报告

| 工具 | `preview_preprocessing_report` |
|------|------|
| 输入 | 无（读取固定 mock JSON） |
| 输出 | 数据统计 + 4 项待确认清洗方案 |
| 写入文件 | 无（纯展示） |

### Step 2: 确认清洗方案

| 工具 | `confirm_cleaning_strategy` |
|------|------|
| 输入 | `dataset_id="merged_test_data.csv"`, `cleaning_overrides=None` |
| 写入 | `results/cleaning_034bcf92.json` |

```json
{
  "report_id": "preproc_20260609_001",
  "dataset_id": "merged_test_data.csv",
  "overrides": {},
  "confirmed_at": "2026-06-15T10:00:00Z"
}
```

### Step 3: 获取清洗后数据

| 工具 | `fetch_cleaned_dataset` |
|------|------|
| 写入 | `datasets/cleaned_f3d6f9d302c0/meta.json` |
| 写入 state | `active_dataset_id = "cleaned_f3d6f9d302c0"` |

```
datasets/cleaned_f3d6f9d302c0/
└── meta.json          ← 数据集元数据（来源=cleaned, 180行, 33列）
```

> `active_dataset_id` 存入 Agent State，后续所有工具通过 `_resolve_dataset_id()` 从 state 读取，确保操作同一数据集。

---

## S1: 质控检测

### 全面质控

| 工具 | `run_drillhole_qc_summary_tool` |
|------|------|
| 读取 state | `active_dataset_id = "cleaned_f3d6f9d302c0"` |
| 写入 | `results/quality_41e26413.json`（11 项检测结果） |

```
results/
└── quality_41e26413.json
    ├── dataset_id: "cleaned_f3d6f9d302c0"
    ├── summary: {fatal:1, high:3, medium:5, low:1}
    ├── issues[0]: {rule_id:"SAMPLE_LENGTH_001", hole_id:"ZKTEST002",
    │               level:"low", machine_fixable:true, detail:"样长 2.60 应为 2.50"}
    ├── issues[1]: {rule_id:"INTERVAL_CONTINUITY_001", hole_id:"ZKTEST003",
    │               level:"medium", machine_fixable:true, detail:"重叠 0.20m"}
    └── ...
```

Agent 将 11 项异常按 `machine_fixable` 分组展示：

```
✅ 可自动修复（2 项）:
  [low] ZKTEST002 10-12.5m: 样长 2.60 应为 2.50
  [medium] ZKTEST003 20-22m: 重叠 0.20m

⚠️ 需人工处理（9 项）:
  [fatal] ZKTEST010 5.0→4.5m: 起始深度>=终止深度，无法判断正确值
  [high] ZKTEST004 25-30m: 岩心长5.8>样长5.0，无法判断哪项有误
  [high] ZKTEST005 全孔: Y坐标量级不一致，需核实坐标系
  ...
```

---

## S2: 异常处理 — 路线1（自动修复）

### Step 1: 预览修复

| 工具 | `preview_auto_fix_tool` |
|------|------|
| 读取 state | `active_dataset_id = "cleaned_f3d6f9d302c0"` |
| 筛选 | 所有 `machine_fixable=True` 的 issue（不限制 level） |
| 写入 | `confirmations/fca94f35-...json` |

```
confirmations/
└── fca94f35-1905-4fc3-9d24-16e21d030083.json
    ├── confirmation_id: "fca94f35-1905-4fc3-9d24-16e21d030083"
    ├── action_type: "apply_auto_fix_tool"
    ├── consumed: false
    ├── preview_payload:
    │   ├── issue_count: 2
    │   ├── action_count: 3          ← 1个issue可能触发多个action
    │   ├── affected_holes: ["ZKTEST002", "ZKTEST003"]
    │   └── repair_actions:
    │       ├── {action_type:"fix_sample_length", hole_id:"ZKTEST002",
    │       │    before:"2.60", after:"2.50"}
    │       ├── {action_type:"fix_depth_overlap", hole_id:"ZKTEST003",
    │       │    before:"前段to=22.0,后段from=21.8",
    │       │    after:"前段to=21.90,后段from=21.90"}
    │       └── {action_type:"close_depth_gap", ...}
    ├── created_at: "2026-06-15T10:05:00Z"
    └── expires_at: "2026-06-15T11:05:00Z"   ← 1小时TTL
```

> Agent 看到的消息中**不含 `confirmation_id`**，无法自动执行。必须等待用户确认。

### Step 2: 用户确认（跨 run）

用户回复"确认" → 新的 run 启动 → Agent 调用 `apply_auto_fix_tool(confirmation_id="")`

### Step 3: Middleware 校验

```
middleware.wrap_tool_call
  → confirmation_id 为空
  → find_pending_confirmation("apply_auto_fix_tool")
  → 扫描 confirmations/*.json，找到 action_type 匹配 + 未消费 + 未过期
  → 找到 fca94f35-... → 注入 request.tool_call["args"]["confirmation_id"]
  → load_confirmation → 校验存在/过期/action_type/consumed
  → 校验通过 → 放行
```

### Step 4: 执行修复

| 工具 | `apply_auto_fix_tool` |
|------|------|
| 读取 | `confirmations/fca94f35-...json`（preview_payload 中的 repair_actions） |
| 读取 state | `active_dataset_id = "cleaned_f3d6f9d302c0"` |
| 写入 | `datasets/cleaned_f3d6f9d302c0/v1.csv`（180行修复后数据） |
| 写入 | `datasets/cleaned_f3d6f9d302c0/changelog.txt` |
| 写入 | `datasets/cleaned_f3d6f9d302c0/repair_logs/repair_xxx.json` |
| 更新 | `confirmations/fca94f35-...json` → `consumed: true` |

```
datasets/cleaned_f3d6f9d302c0/
├── meta.json
├── v1.csv                          ← 修复后完整数据快照（不可变）
├── changelog.txt                   ← "[2026-06-15T10:06:00Z] v1: apply_patch: 3 actions (180行)"
└── repair_logs/
    └── repair_0eb88e25.json        ← 每项修复的 before/after 详情
        ├── confirmation_id: "fca94f35-..."
        ├── applied_count: 3
        ├── skipped_count: 0
        ├── new_version: 1
        └── log: [{action_type:"fix_sample_length", before:"2.60", after:"2.50"}, ...]
```

> 如果再次确认修复：middleware → `consumed: true` → 返回 "已被消费，不可重复执行"。

---

## S2: 异常处理 — 路线2（隔离继续）

```
ZKTEST010 存在 fatal 级错误（深度颠倒 5.0→4.5m）
→ 无法自动修复 → 用户选择隔离
```

| 工具 | `quarantine_selected_rows_tool` |
|------|------|
| 参数 | `row_ids=["ZKTEST010:0:5.0:0", "ZKTEST010:5.0:4.5:1", "ZKTEST010:4.5:20.0:2"]` |
| 读取 state | `active_dataset_id = "cleaned_f3d6f9d302c0"` |
| 写入 | `datasets/cleaned_f3d6f9d302c0/v2.csv`（177行，移除 ZKTEST010） |
| 写入 | `datasets/quarantined_xxx/v1.csv`（3行，仅 ZKTEST010） |

```
datasets/cleaned_f3d6f9d302c0/
├── v1.csv                          ← 修复后（180行）
├── v2.csv                          ← 隔离后（177行，3行移到 quarantine）
└── changelog.txt
        "[...] v1: apply_patch: 3 actions (180行)"
        "[...] v2: quarantine: removed 3 rows (177行)"

datasets/quarantined_xxx/           ← 独立隔离数据集
├── meta.json                       ← source="quarantined", parent="cleaned_f3d6f9d302c0"
└── v1.csv                          ← 仅 ZKTEST010 的 3 行
```

---

## 完整文件产生时序（示例）

```
操作顺序:  S0_confirm → S0_fetch → S1_qc → S2_preview → S2_apply → S2_quarantine

产生的文件:
1. results/cleaning_034bcf92.json                    ← confirm_cleaning_strategy
2. datasets/cleaned_f3d6f9d302c0/meta.json            ← fetch_cleaned_dataset
3. results/quality_41e26413.json                      ← run_drillhole_qc_summary
4. confirmations/fca94f35-...json                     ← preview_auto_fix (consumed=false)
5. confirmations/fca94f35-...json                     ← apply_auto_fix  (consumed=true)
6. datasets/cleaned_f3d6f9d302c0/v1.csv               ← apply_auto_fix (修复后快照)
7. datasets/cleaned_f3d6f9d302c0/repair_logs/repair_0eb88e25.json
8. datasets/cleaned_f3d6f9d302c0/v2.csv               ← quarantine (隔离后快照)
9. datasets/quarantined_xxx/meta.json,v1.csv          ← quarantine (隔离数据集)

文件依赖关系:
  quality_41e26413.json  ← 读取 meta.json（通过 state.active_dataset_id）
  fca94f35-...json       ← 读取 quality_41e26413.json（获取 machine_fixable issue）
  v1.csv                 ← 读取 fca94f35-...json（获取 repair_actions）
  repair_0eb88e25.json   ← 读取 fca94f35-...json（获取 confirmation_id）
  v2.csv                 ← 读取 v1.csv（作为源数据）
  quarantined_xxx/v1.csv ← 读取 v1.csv（拆分隔离行）
```

---

## State 字段在流程中的作用

| 字段 | 写入者 | 读取者 |
|------|--------|--------|
| `active_dataset_id` | `fetch_cleaned_dataset` | `preview_auto_fix_tool`、`apply_auto_fix_tool`、`quarantine_selected_rows_tool` |
| `cleaning_profile_id` | `confirm_cleaning_strategy` | delivery（审计追溯） |
| `quarantine_dataset_id` | `quarantine_selected_rows_tool` | Agent（告知用户隔离数据集 ID） |
| `pending_confirmation` | `preview_auto_fix_tool`（Command） | middleware（回退，非主要来源） |
