# DDProcessing 自定义前端集成开发计划

## 架构总览

```
自定义前端（独立项目）
     │
     ├── REST API ──→ Gateway :8001 ──→ tools/*.py 裸函数 ──→ operators/*.py
     │
     └── SSE stream ──→ Gateway :8001 ──→ Agent + @tool 包装层 + StreamWriter
```

核心设计：「定义-装饰」同文件模式。每个 `@tool` 之上定义一个同名裸函数（`run_xxx`），
API 路由和 `@tool` 包装层都调裸函数。裸函数不含 StreamWriter，`@tool` 包装层含。

```
tools/quality_check.py
    ├── run_depth_overlap_check(...)     ← 裸函数（API 路由和 @tool 共用）
    ├── @tool check_depth_overlap(...)   ← 1行调裸函数 + StreamWriter 推送
    ├── run_quality_fix_preview(...)     ← 裸函数（复杂管道）
    └── @tool preview_quality_fix(...)   ← 1行调裸函数 + StreamWriter 推送
```

---

## 工具复杂度分类

| 类别 | 数量 | 特征 | 文件 |
|------|------|------|------|
| 简单工具 | 27 | load → prep → 1个operator → return（3~5行） | data_profile(5), quality_check(8), mineralization(3), feature_extract(3), statistics(6), delivery(2) |
| 复杂管道 | 6 | 多个operator组装 → 保存report → return（20~50行） | quality_check(2): preview/apply_fix, mineralization(1): run_mineralization, feature_extract(2): run_feature_strength/run_wallrock_analysis, delivery(1): build_delivery_package |
| 只读检查 | 1 | 检查文件状态，无计算 | delivery(1): validate_delivery_readiness |

---

## 开发步骤

### 阶段 0：重构 Tool 文件 — 「定义-装饰」同文件模式

**目标**：在每个 `tools/*.py` 中，`@tool` 装饰器之上定义可复用的裸函数。
API 路由和 Agent Tool 共享同一段计算逻辑，零重复。

#### 0.1 新增公共推送函数

**新建文件**：`app/ddprocessing/tools/_stream.py`

提供两套推送策略，起步选方案 A，后续可按需切换到方案 B。

##### 方案 A：手动摘要推送 `push_event`（推荐起步）

思路：在 `@tool` 包装层手动提取关键字段组装轻量 payload。灵活但需手动同步。

```python
"""StreamWriter 公共推送函数。仅供 @tool 包装层调用。"""
import logging

logger = logging.getLogger(__name__)


def push_event(stage: str, check: str, payload: dict) -> None:
    """向 SSE 流出推送 custom event。非 stream 上下文静默跳过。"""
    try:
        from langgraph.config import get_stream_writer
        writer = get_stream_writer()
        writer({"event": "data_updated", "stage": stage, "check": check, "payload": payload})
    except Exception:
        pass
```

##### 方案 B：Schema-Driven 自动推送 `push_tool_result`（备选）

思路：利用 `model_dump()` 返回的 dict 天然就是 schema 契约，推送层无需手动提取字段。
小结果（≤20 条）直接带数据推送；大结果只推摘要，前端调 REST API 拿全量。

```python
"""StreamWriter 公共推送函数。仅供 @tool 包装层调用。"""
import logging
from typing import Any

logger = logging.getLogger(__name__)

_MAX_INLINE_ITEMS = 20


def push_tool_result(stage: str, tool_name: str, result: Any) -> None:
    """Schema-driven 自动推送。结果 dict 字段与 Pydantic model 一致。"""
    payload: dict[str, Any] = {"tool": tool_name}

    if isinstance(result, list):
        payload["count"] = len(result)
        if len(result) <= _MAX_INLINE_ITEMS:
            payload["items"] = result      # 直接带数据，前端无需二次请求
        else:
            payload["items"] = None         # 大结果：前端调 GET /api/ddprocessing/results/... 拿全量
    elif isinstance(result, dict):
        payload.update(result)
        payload.setdefault("count", 1)
    else:
        payload["result"] = str(result)

    try:
        from langgraph.config import get_stream_writer
        writer = get_stream_writer()
        writer({"event": "data_updated", "stage": stage, "check": tool_name, "payload": payload})
    except Exception:
        pass
```

##### 方案对比

| 维度 | 方案 A (`push_event`) | 方案 B (`push_tool_result`) |
|------|----------------------|---------------------------|
| 新增 schema 字段时 | 需手动同步 push_event 调用 | **自动同步，模型变更即生效** |
| 大结果处理 | 需手动判断 | **自动分流（>20 条只推摘要）** |
| 前端字段理解 | 靠约定 | **字段名与 Pydantic JSON Schema 一致** |
| 灵活性 | 高（payload 完全自定义） | 中（受制于原始返回结构） |
| 实现复杂度 | 极低 | 低

#### 0.2 简单工具改造（27 个）

**模式**（以 `check_depth_overlap` 为例）。推送方式二选一：

```python
# tools/quality_check.py

# ── 裸函数：供 API 路由和 Agent Tool 共用 ──

def run_depth_overlap_check(
    dataset_id: str | None = None, tolerance_m: float = 0.01
) -> list[dict]:
    """深度重叠检测（计算核心）。"""
    df = load_dataset(dataset_id)
    issues = detect_depth_overlap(_prep(df), tolerance_m)
    return [i.model_dump(mode="json") for i in issues]


# ── @tool 包装层：Agent 入口 ──

@tool
def check_depth_overlap(
    dataset_id: str | None = None, tolerance_m: float = 0.01
) -> list[dict]:
    """检测相邻采样段深度重叠。"""
    result = run_depth_overlap_check(dataset_id, tolerance_m)

    # 方案 A：手动摘要
    push_event("quality", "depth_overlap", {
        "issues": len(result),
        "high": sum(1 for i in result if i.get("level") == "high"),
    })

    # 方案 B：schema-driven（二选一，注释掉另一个）
    # push_tool_result("quality", "check_depth_overlap", result)

    return result
```

**注意事项**：
- `@tool` 保持返回结构化数据（`list[dict]`），LLM 需要细节回答后续追问
- `@tool` 的名称和签名不变，`config.yaml` 无需修改
- 每个 `@tool` 末尾加一行 `push_event(...)` 或 `push_tool_result(...)`

#### 0.3 复杂管道改造（6 个）

**模式**（以 `run_mineralization` 为例）：

```python
# tools/mineralization.py

# ── 裸函数：完整矿化识别管道 ──

def run_mineralization_pipeline(
    dataset_id: str | None = None,
    au_threshold: float = 0.5,
    waste_thickness_m: float = 2.0,
) -> list[dict]:
    """完整矿化识别管道（供 API 路由和 Agent Tool 共用）。

    品位筛选 → 合并 → 岩性/蚀变/描述加权 → 置信评分 → 类型判定 → 质控降级 → 保存。
    """
    df = load_dataset(dataset_id)
    df = _prep(df)
    df = identify_by_grade(df, au_threshold=au_threshold)
    intervals = merge_continuous_intervals(df, waste_thickness_m=waste_thickness_m)
    if not intervals:
        return []
    intervals = apply_lithology_weight(intervals, df)
    intervals = apply_alteration_weight(intervals, df)
    intervals = apply_description_weight(intervals, df)
    for iv in intervals:
        iv["confidence"] = score_confidence(iv)
        iv["interval_type"] = classify_interval_type(iv, au_threshold)

    # 质控降级
    from app.ddprocessing.operators.quality_rules import (
        detect_angle_out_of_range, detect_coord_anomaly, detect_core_gt_sample,
        detect_depth_overlap, detect_invalid_depth_order, detect_sample_length_mismatch,
    )
    from app.ddprocessing.operators.preprocessing import compute_sample_length
    df_qc = load_dataset(dataset_id)
    df_qc = standardize_depth_types(df_qc)
    df_qc = compute_sample_length(df_qc)
    qc = (
        detect_depth_overlap(df_qc) + detect_sample_length_mismatch(df_qc)
        + detect_coord_anomaly(df_qc) + detect_angle_out_of_range(df_qc)
        + detect_core_gt_sample(df_qc) + detect_invalid_depth_order(df_qc)
    )
    intervals = downgrade_for_quality_issues(intervals, qc)
    objs = build_mineralized_intervals(intervals)

    # 保存结果（供 validate_delivery_readiness 检测）
    from app.ddprocessing.repositories.result_repository import save_mineralization_result
    from app.ddprocessing.schemas.mineralization import MineralizationReport, MineralizationSummary
    save_mineralization_result(MineralizationReport(
        dataset_id=dataset_id or "default",
        rule_id=f"au_{au_threshold}",
        intervals=objs,
        summary=MineralizationSummary(
            total_intervals=len(objs),
            high_confidence_count=sum(1 for o in objs if o.confidence.value == "high"),
            medium_confidence_count=sum(1 for o in objs if o.confidence.value == "medium"),
            low_confidence_count=sum(1 for o in objs if o.confidence.value == "low"),
            review_required_count=sum(1 for o in objs if o.confidence.value == "review_required"),
            total_thickness_m=round(sum(o.thickness_m for o in objs), 3),
            avg_thickness_m=round(sum(o.thickness_m for o in objs) / len(objs), 3) if objs else 0,
            avg_au=round(sum(o.avg_au for o in objs) / len(objs), 4) if objs else 0,
        ),
    ))
    return [o.model_dump(mode="json") for o in objs]


# ── @tool 包装层：Agent 入口 ──

@tool
def run_mineralization(
    dataset_id: str | None = None,
    au_threshold: float = 0.5,
    waste_thickness_m: float = 2.0,
) -> list[dict]:
    """完整矿化识别流程：品位筛选→合并→加权→置信评分→质量降级。"""
    result = run_mineralization_pipeline(dataset_id, au_threshold, waste_thickness_m)
    push_event("mineralization", "run_mineralization", {
        "intervals": len(result),
    })
    return result
```

**复杂管道清单**：

| 文件 | 裸函数 | @tool |
|------|--------|-------|
| `tools/quality_check.py` | `run_quality_fix_preview(...)` | `preview_quality_fix` |
| `tools/quality_check.py` | `run_quality_fix_apply(...)` | `apply_quality_fix` |
| `tools/mineralization.py` | `run_mineralization_pipeline(...)` | `run_mineralization` |
| `tools/feature_extract.py` | `run_feature_strength_pipeline(...)` | `run_feature_strength` |
| `tools/feature_extract.py` | `run_wallrock_analysis_pipeline(...)` | `run_wallrock_analysis` |
| `tools/delivery.py` | `run_delivery_build(...)` | `build_delivery_package` |

#### 0.4 确认类工具（preview / validate）保留原结构

`preview_delivery_package`、`validate_delivery_readiness` 等只读确认工具的逻辑极简（5 行内），
无需单独抽取裸函数。API 路由直接调同名 operator 即可。

---

### 阶段 1：新增 Gateway API 路由（给前端按钮用）

**新建文件**：`app/gateway/routers/ddprocessing.py`

API 路由从 `app.ddprocessing.tools.*` 中 import 裸函数，实现与 Agent Tool 共享计算逻辑。

```python
"""DDProcessing REST API — 自定义前端右侧面板按钮后端

每个端点 = 从 tools 模块 import 裸函数 + HTTP 200 JSON 返回。
StreamWriter 推送仅发生在 Agent 路径（@tool 包装层），API 路由不触发。
"""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/ddprocessing", tags=["ddprocessing"])


# ── 公共请求体 ──

class DatasetRequest(BaseModel):
    dataset_id: str | None = None
    thread_id: str | None = None  # 预留，未来线程级隔离用


class ConfirmationRequest(DatasetRequest):
    confirmation_id: str


# ── 数据画像 ──

@router.post("/profile/dataset")
async def api_profile_dataset(body: DatasetRequest):
    from app.ddprocessing.tools.data_profile import profile_dataset
    return profile_dataset.func(body.dataset_id)


# ── 数据质控（每个 check 一个端点）──

@router.post("/quality/check-overlap")
async def api_check_overlap(body: DatasetRequest):
    from app.ddprocessing.tools.quality_check import run_depth_overlap_check
    return {"status": "ok", "issues": run_depth_overlap_check(body.dataset_id)}


@router.post("/quality/check-length")
async def api_check_length(body: DatasetRequest):
    from app.ddprocessing.tools.quality_check import run_sample_length_check
    return {"status": "ok", "issues": run_sample_length_check(body.dataset_id)}


# ... 其余 6 个 check_* 端点同理 ...

@router.post("/quality/preview-fix")
async def api_preview_fix(body: DatasetRequest):
    from app.ddprocessing.tools.quality_check import run_quality_fix_preview
    return {"status": "ok", **run_quality_fix_preview(body.dataset_id)}


@router.post("/quality/apply-fix")
async def api_apply_fix(body: ConfirmationRequest):
    from app.ddprocessing.tools.quality_check import run_quality_fix_apply
    return run_quality_fix_apply(body.dataset_id, body.confirmation_id)


# ── 矿化识别 ──

@router.post("/mineralization/run")
async def api_run_mineralization(body: DatasetRequest):
    from app.ddprocessing.tools.mineralization import run_mineralization_pipeline
    return {"status": "ok", "intervals": run_mineralization_pipeline(body.dataset_id)}


# ── 特征提取 ──

@router.post("/feature/strength")
async def api_feature_strength(body: DatasetRequest):
    from app.ddprocessing.tools.feature_extract import run_feature_strength_pipeline
    return {"status": "ok", **run_feature_strength_pipeline(body.dataset_id)}


@router.post("/feature/wallrock")
async def api_wallrock(body: DatasetRequest):
    from app.ddprocessing.tools.feature_extract import run_wallrock_analysis_pipeline
    return {"status": "ok", "intervals": run_wallrock_analysis_pipeline(body.dataset_id)}


# ── 统计分析 ──

@router.post("/statistics/group-count")
async def api_group_count(body: DatasetRequest):
    from app.ddprocessing.tools.statistics import run_group_count
    return {"status": "ok", "data": run_group_count.func(body.dataset_id)}


# ... 其余 5 个统计端点同理 ...

# ── 成果打包 ──

@router.post("/delivery/preview")
async def api_delivery_preview(body: DatasetRequest):
    from app.ddprocessing.tools.delivery import preview_delivery_package
    return preview_delivery_package.func(body.dataset_id)


@router.post("/delivery/build")
async def api_delivery_build(body: ConfirmationRequest):
    from app.ddprocessing.tools.delivery import run_delivery_build
    result = run_delivery_build(body.dataset_id, body.confirmation_id)
    return {"status": "ok", **result}
```

##### Schema 契约暴露端点（前端类型生成）

利用已有的 Pydantic model，前端可自动生成与后端零偏差的 TypeScript 类型。

```python
# 在 ddprocessing.py 中追加

from app.ddprocessing.schemas.quality import QualityIssue, RepairResult
from app.ddprocessing.schemas.mineralization import MineralizedInterval

_SCHEMA_REGISTRY: dict[str, type] = {
    "QualityIssue": QualityIssue,
    "RepairResult": RepairResult,
    "MineralizedInterval": MineralizedInterval,
    # ... 按需注册
}


@router.get("/schemas/{name}")
async def get_json_schema(name: str):
    """返回 Pydantic model 的 JSON Schema。前端据此生成 TS 类型。

    前端用法:
        npx json2ts http://localhost:8001/api/ddprocessing/schemas/QualityIssue -o types.ts
    """
    model = _SCHEMA_REGISTRY.get(name)
    if model is None:
        from fastapi import HTTPException
        raise HTTPException(404, f"Schema '{name}' not found")
    return model.model_json_schema()
```

**API 端点汇总**：

```
POST /api/ddprocessing/profile/dataset           → 数据画像
POST /api/ddprocessing/quality/check-overlap      → 深度重叠
POST /api/ddprocessing/quality/check-length       → 样长偏差
POST /api/ddprocessing/quality/check-depth-order  → 深度顺序
POST /api/ddprocessing/quality/check-gap          → 深度空缺
POST /api/ddprocessing/quality/check-core-gt-sample → 岩心>样品
POST /api/ddprocessing/quality/check-coord-anomaly  → 坐标异常
POST /api/ddprocessing/quality/check-angle        → 钻孔角度
POST /api/ddprocessing/quality/check-length-inconsistency → 三表孔长一致性
POST /api/ddprocessing/quality/preview-fix        → 预览修复
POST /api/ddprocessing/quality/apply-fix          → 执行修复
POST /api/ddprocessing/mineralization/run         → 矿化识别
POST /api/ddprocessing/feature/strength           → 特征强度对比
POST /api/ddprocessing/feature/wallrock           → 围岩分析
POST /api/ddprocessing/statistics/group-count     → 分组计数
POST /api/ddprocessing/statistics/group-thickness → 累计厚度
POST /api/ddprocessing/statistics/group-avg-grade → 加权平均品位
POST /api/ddprocessing/statistics/group-max-grade → 最高品位
POST /api/ddprocessing/statistics/group-avg-thickness → 平均厚度
POST /api/ddprocessing/statistics/thickness-bins  → 厚度分箱
POST /api/ddprocessing/delivery/preview           → 预览成果包
POST /api/ddprocessing/delivery/build             → 生成成果包
GET  /api/ddprocessing/schemas/{name}              → Pydantic model JSON Schema
```

> **关于 `ConfirmationMiddleware`**：`apply_quality_fix` 和 `build_delivery_package` 的确认检查
> 在裸函数体内（`if not confirmation_id: return ...`），API 路由调裸函数时该检查依然生效。
> Agent 路径还有 `ConfirmationMiddleware`（`wrap_tool_call` 层）二次校验。

---

### 阶段 2：注册路由到 Gateway

**文件**：`app/gateway/app.py`

在第 13-29 行的 import 区域添加：

```python
from app.gateway.routers import ddprocessing
```

在第 334-377 行的 include_router 区域添加：

```python
app.include_router(ddprocessing.router)
```

---

### 阶段 3：CORS 配置（如果自定义前端端口不同）

```bash
# 环境变量
export GATEWAY_CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

Gateway 的 `CORSMiddleware`（`app.py:324-330`）已处理此逻辑。

---

### 阶段 4：前端集成指南（给自定义前端开发者）

#### 4.1 右侧面板按钮 → 调 API

```typescript
// 按钮点击 → 调 Gateway API
async function handleCheckOverlap(datasetId: string, threadId: string) {
  const res = await fetch("http://localhost:8001/api/ddprocessing/quality/check-overlap", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId, thread_id: threadId }),
  });
  const data = await res.json();
  // data.status === "ok"
  // data.issues → 渲染到右侧面板
}
```

#### 4.2 Agent 对话 → SSE 流（同步右侧面板）

```typescript
// 连接 SSE 流
const streamUrl = `http://localhost:8001/api/threads/${threadId}/runs/stream`;

const response = await fetch(streamUrl, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    input: { messages: [{ role: "user", content: userMessage }] },
    stream_mode: ["messages-tuple", "custom"],
  }),
});

const reader = response.body!.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  parseSSEAndDispatch(decoder.decode(value));
}
```

#### 4.3 SSE 事件分发

```typescript
function parseSSEAndDispatch(sseText: string) {
  for (const frame of sseText.split("\n\n")) {
    const eventMatch = frame.match(/^event: (.+)$/m);
    const dataMatch = frame.match(/^data: (.+)$/m);
    if (!eventMatch || !dataMatch) continue;

    const type = eventMatch[1];
    const data = JSON.parse(dataMatch[1]);

    switch (type) {
      case "messages-tuple":
        handleChatMessage(data);     // → 左侧聊天窗口
        break;
      case "custom":                 // → 右侧面板局部刷新
        handleDataUpdate(data);
        break;
    }
  }
}

function handleDataUpdate(data: { event: string; stage: string; check: string; payload: any }) {
  if (data.event !== "data_updated") return;

  switch (data.stage) {
    case "quality":
      updateQualityPanel(data.check, data.payload);         // 刷新质控面板
      break;
    case "mineralization":
      updateMineralizationPanel(data.payload);              // 刷新矿化面板
      break;
    case "statistics":
      updateStatisticsPanel(data.check, data.payload);      // 刷新统计面板
      break;
    // ...
  }
}
```

---

### 阶段 5：前端操作 → Agent 感知策略

**推荐方案**（不实时注入，零并发风险）：

```
前端按钮 → API 执行 → 结果保存 results/ 目录 + 返回渲染右侧面板
                              ↓
用户输入下一条消息 → Agent 通过 validate_delivery_readiness
检测到已有结果 → 自然引用
```

**可选实时方案**（需要时再加）：

```python
# 在 API 路由末尾加（需 thread_id）
from deerflow.client import DeerFlowClient
client = DeerFlowClient()
client.chat(
    message=f"[系统通知] 用户点击了「检测深度重叠」，结果: {len(result)}处异常。",
    thread_id=body.thread_id,
)
```

注意：这会触发一次 LLM 调用。如用户正在对话中，使用
`POST /api/threads/{thread_id}/runs` + `multitask_strategy="interrupt"` 中断当前 run。

---

## 文件清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `app/ddprocessing/tools/_stream.py` | **新建** | `push_event()` 公共推送函数 |
| `app/ddprocessing/tools/quality_check.py` | **修改** | 8 个裸函数 + 8 个 @tool 改 1 行 + 2 个复杂管道裸函数 |
| `app/ddprocessing/tools/mineralization.py` | **修改** | 3 个裸函数 + 3 个 @tool 改 1 行 + 1 个复杂管道裸函数 |
| `app/ddprocessing/tools/data_profile.py` | **修改** | 5 个裸函数 + 5 个 @tool 改 1 行 |
| `app/ddprocessing/tools/feature_extract.py` | **修改** | 3 个裸函数 + 3 个 @tool 改 1 行 + 2 个复杂管道裸函数 |
| `app/ddprocessing/tools/statistics.py` | **修改** | 6 个裸函数 + 6 个 @tool 改 1 行 |
| `app/ddprocessing/tools/delivery.py` | **修改** | 2 个裸函数 + 2 个 @tool 改 1 行 + 1 个复杂管道裸函数 |
| `app/gateway/routers/ddprocessing.py` | **新建** | REST API 路由（import 裸函数） |
| `app/gateway/app.py` | **修改** | 注册 ddprocessing 路由（+2 行） |
| 前端项目 | 另行开发 | 不在此仓库 |

---

## 关键设计决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| API 和 Tool 共享逻辑 | 「定义-装饰」同文件模式 | 裸函数在同一文件、零跨目录查找、`config.yaml` 不改 |
| StreamWriter 归属 | `@tool` 包装层 | 裸函数保持纯净（API 路由无 SSE 上下文） |
| 公共推送函数 | `tools/_stream.py` | 34 个 @tool 各加 1 行，不重复 try/except |
| 返回类型 | 保持结构化（list[dict]） | 简单工具数据量小，LLM 需要细节回答追问 |
| 复杂管道 | 裸函数封装完整管道 | `run_mineralization` 等 50 行管道，API 和 Tool 零重复 |
| 前端 → Agent 同步 | 暂不实时注入，依赖结果文件 | 最简单安全，Agent 下一轮自然感知 |
| 前端通信协议 | SSE（已有）+ REST API（新增） | SSE 用于 Agent 流同步面板，REST 用于按钮直调 |
| 依赖方向 | API → tools(裸函数) → operators | 单向，无循环 |
