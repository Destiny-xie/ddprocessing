"""
数据集访问仓储

负责合并宽表加载、按钻孔筛选、不可变根级版本管理，以及表级不可变 revision 管理。
以本地 CSV 文件为存储后端。

表级 revision 约定（地质术语规范化等单表写入使用）：
- 权威文件位于 datasets/{dataset_id}/tables/{table_name}/r{revision}.csv
- revision 指针位于 datasets/{dataset_id}/tables/{table_name}_revisions.json
- 指针记录 latest_revision、每版 path/sha256/columns/reason/created_at
- 写入采用临时文件 + 原子替换；指针在 CSV 写入成功后才更新
- load_table_revision(dataset_id, table_name, revision=None) 统一解析 latest
"""

import hashlib
import json
import pathlib
import re as _re
import threading
import uuid
from datetime import UTC, datetime

import pandas as pd

from app.ddprocessing.schemas.common import DatasetRef, DatasetVersionRef

_FIXTURES_DIR = pathlib.Path(__file__).parent.parent / "tests" / "fixtures"
_DEFAULT_CSV = _FIXTURES_DIR / "merged_test_data.csv"
_DATASETS_DIR = pathlib.Path(".deer-flow/ddprocessing/datasets")

# Per-thread context so _resolve_path can scope version lookup to the
# current conversation without threading thread_id through every caller.
_thread_ctx = threading.local()


def set_thread_id(thread_id: str | None) -> None:
    """Set the thread_id for the current request context."""
    _thread_ctx.thread_id = thread_id


def _get_thread_id() -> str | None:
    return getattr(_thread_ctx, "thread_id", None)


def _safe_dataset_name(dataset_id: str) -> str:
    """将 dataset_id 归一化为安全的目录名。

    /mnt/user-data/uploads/merged_test_data.csv → merged_test_data
    merged_test_data.csv                         → merged_test_data
    cleaned_abc123def456                         → cleaned_abc123def456
    """
    if "/" in dataset_id or "\\" in dataset_id:
        return pathlib.Path(dataset_id).stem
    if dataset_id.endswith(".csv"):
        return pathlib.Path(dataset_id).stem
    return dataset_id


def _find_in_user_uploads(filename: str) -> pathlib.Path | None:
    """在用户上传目录中搜索文件。

    Agent 传入的是 sandbox 虚拟路径（如 /mnt/user-data/uploads/xxx.csv），
    在 Windows 上 /mnt/user-data/ 不是真实文件系统路径，sandbox 工具通过
    path_mappings 翻译虚拟路径，但 DDProcessing 工具不走 sandbox，
    因此需要在 .deer-flow/users/ 目录树中查找实际文件。
    """
    base = pathlib.Path(".deer-flow/users")
    if not base.exists():
        return None
    for uploads_dir in base.glob("*/threads/*/user-data/uploads/"):
        candidate = uploads_dir / filename
        if candidate.exists():
            return candidate
    return None


def load_dataset(dataset_id: str | None = None) -> pd.DataFrame:
    """加载数据集，所有列读取为字符串保留原始值。

    dataset_id 支持：
    - 已注册的 UUID（"cleaned_xxx"）→ 加载 datasets 目录最新版本
    - 文件路径 → 直接加载该 CSV
    - None → 加载默认 fixture
    """
    csv_path = _resolve_path(dataset_id)
    if not csv_path.exists():
        raise FileNotFoundError(f"数据集文件不存在: {csv_path}")
    return pd.read_csv(csv_path, dtype=str)


def load_samples(dataset_id: str | None = None, hole_ids: list[str] | None = None) -> pd.DataFrame:
    """按钻孔筛选加载数据。hole_ids=None 返回全部行。"""
    df = load_dataset(dataset_id)
    if hole_ids:
        df = df[df["hole_id"].isin(hole_ids)]
    return df


def load_collar_summary(dataset_id: str | None = None) -> pd.DataFrame:
    """返回孔级摘要表（hole_id + x/y/z/total_depth/exploration_id 去重）。"""
    df = load_dataset(dataset_id)
    collar_cols = ["hole_id", "x", "y", "z", "total_depth", "exploration_id"]
    available = [c for c in collar_cols if c in df.columns]
    return df[available].drop_duplicates(subset="hole_id")


def _resolve_path(dataset_id: str | None) -> pathlib.Path:
    """解析数据集路径。

    支持的模式（按优先级）：
    0. 已注册的 UUID 数据集（"cleaned_xxx", "quarantined_xxx"）→ datasets 目录最新版本
    1. 文件路径（含 "/" 或 "\\" 或以 ".csv" 结尾）→ 直接加载
    2. None → 默认 fixture
    """
    if dataset_id:
        # 模式0: 已注册的数据集 UUID（有 meta.json 的才是注册数据集）
        # Snapshots may live in per-thread subdirectories, so search recursively.
        ds_dir = _DATASETS_DIR / dataset_id
        meta = ds_dir / "meta.json"
        if meta.exists():
            existing = list(ds_dir.glob("**/v*.csv"))
            if existing:
                latest = sorted(existing, key=lambda p: int(_re.search(r"v(\d+)", p.stem).group(1)))[-1]
                return latest

        # 模式0.5: 版本快照（仅当前会话，不跨会话）
        safe_name = _safe_dataset_name(dataset_id)
        thread_id = _get_thread_id()
        if thread_id:
            scoped = list((_DATASETS_DIR / safe_name / thread_id).glob("v*.csv"))
            if scoped:
                latest = sorted(scoped, key=lambda p: int(_re.search(r"v(\d+)", p.stem).group(1)))[-1]
                return latest

        # 模式1: 文件路径
        if "/" in dataset_id or "\\" in dataset_id or dataset_id.endswith(".csv"):
            p = pathlib.Path(dataset_id)
            # Must use is_file() — on Windows, sandbox virtual paths
            # like /mnt/user-data/uploads/foo.csv may exist as directories.
            if p.is_file():
                return p
            alt = pathlib.Path("/mnt/user-data/uploads") / pathlib.Path(dataset_id).name
            if alt.is_file():
                return alt
            filename = pathlib.Path(dataset_id).name
            found = _find_in_user_uploads(filename)
            if found:
                # Prefer versioned snapshots over the original upload.
                safe_name = _safe_dataset_name(dataset_id)
                thread_id = _get_thread_id()
                if thread_id:
                    existing = list((_DATASETS_DIR / safe_name / thread_id).glob("v*.csv"))
                    if existing:
                        latest = sorted(existing, key=lambda p: int(_re.search(r"v(\d+)", p.stem).group(1)))[-1]
                        return latest
                return found
            raise FileNotFoundError(f"指定的数据文件不存在: {dataset_id}（也尝试了 {alt}）\n如果是用户上传的文件，请确认文件路径正确。\n如果不指定文件路径，留空 dataset_id 可使用默认测试数据集。")
    # 模式2: None → 开发测试用 fixture；非 None 到这里说明解析失败 → 报错
    if dataset_id is None:
        return _DEFAULT_CSV
    raise FileNotFoundError(f"无法解析数据集标识: {dataset_id!r}\n请确认数据集已注册或文件路径正确。\n开发测试时传入 dataset_id=None 可使用默认 fixture。")


# ── v2.0 新增：数据集注册、行 ID、不可变版本 ────────────────────────────────────


def register_dataset(path: str, source: str, parent_dataset_id: str | None = None) -> DatasetRef:
    """注册数据集，生成 dataset_id 和 row_id 列。

    元数据写入 .deer-flow/ddprocessing/datasets/{dataset_id}/meta.json
    数据文件不复制——仅记录源路径引用。

    Args:
        path: CSV 文件路径
        source: 数据来源 — fixture / upload / cleaned / patched / quarantined / lexicon_mapped
        parent_dataset_id: 父数据集 ID（版本派生时使用）

    Returns:
        DatasetRef（含 dataset_id、版本号、行列数等）
    """
    df = pd.read_csv(path, dtype=str)
    dataset_id = f"{source}_{uuid.uuid4().hex[:12]}"

    # 持久化元数据
    meta_dir = _DATASETS_DIR / dataset_id
    meta_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "dataset_id": dataset_id,
        "source": source,
        "parent_dataset_id": parent_dataset_id,
        "path": str(pathlib.Path(path).resolve()),
        "row_count": len(df),
        "column_count": len(df.columns),
        "created_at": datetime.now(UTC).isoformat(),
    }
    with open(meta_dir / "meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    return DatasetRef(
        dataset_id=dataset_id,
        name=pathlib.Path(path).stem,
        version=1,
        source=source,
        parent_dataset_id=parent_dataset_id,
        row_count=len(df),
        column_count=len(df.columns),
        created_at=datetime.now(UTC),
    )


def ensure_row_ids(df: pd.DataFrame, dataset_id: str) -> pd.DataFrame:
    """为 DataFrame 添加稳定 row_id 列。

    格式: {dataset_id}:{hole_id}:{from_depth}:{to_depth}:{seq}
    同孔同深度重复时用递增序号消歧。

    如果 df 已有 row_id 列，则直接返回不重复生成。
    """
    if "row_id" in df.columns:
        return df

    df = df.copy()
    keys = df.groupby(["hole_id", "from_depth", "to_depth"]).cumcount()
    df["row_id"] = dataset_id + ":" + df["hole_id"].astype(str) + ":" + df["from_depth"].astype(str) + ":" + df["to_depth"].astype(str) + ":" + keys.astype(str)
    return df


def save_dataset_snapshot(
    df: pd.DataFrame,
    dataset_id: str,
    reason: str,
    parent_version: int | None = None,
    thread_id: str | None = None,
) -> DatasetVersionRef:
    """保存不可变快照为 CSV，版本号递增。不覆盖旧版本。

    路径: .deer-flow/ddprocessing/datasets/{safe_name}[/{thread_id}]/v{version}.csv
    thread_id 用于区分不同对话的版本，避免多对话混用同一版本号。
    """
    safe_name = _safe_dataset_name(dataset_id)
    ds_dir = _DATASETS_DIR / safe_name
    if thread_id:
        ds_dir = ds_dir / thread_id
    ds_dir.mkdir(parents=True, exist_ok=True)

    existing = list(ds_dir.glob("v*.csv"))
    new_version = len(existing) + 1
    path = ds_dir / f"v{new_version}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")

    ref = DatasetVersionRef(
        dataset_id=safe_name,
        version=new_version,
        path=str(path.resolve()),
        reason=reason,
        parent_version=parent_version,
        created_at=datetime.now(UTC),
    )

    # 记录变更日志
    log_path = ds_dir / "changelog.txt"
    timestamp = ref.created_at.isoformat()
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] v{new_version}: {reason} ({len(df)}行)\n")

    return ref


def load_dataset_version(dataset_id: str, version: int | None = None) -> pd.DataFrame:
    """加载指定版本的数据集。version=None 加载最新版本。"""
    ds_dir = _DATASETS_DIR / _safe_dataset_name(dataset_id)
    if not ds_dir.exists():
        raise FileNotFoundError(f"数据集不存在: {dataset_id}")

    if version is not None:
        path = ds_dir / f"v{version}.csv"
        if not path.exists():
            raise FileNotFoundError(f"版本不存在: {dataset_id} v{version}")
        return pd.read_csv(path, dtype=str)

    # 加载最新版本
    existing = list(ds_dir.glob("v*.csv"))
    if not existing:
        raise FileNotFoundError(f"数据集 {dataset_id} 没有任何版本快照")

    latest = sorted(existing, key=lambda p: int(_re.search(r"v(\d+)", p.stem).group(1)))[-1]
    return pd.read_csv(latest, dtype=str)


def split_dataset_by_row_ids(dataset_id: str, row_ids: list[str], reason: str) -> dict:
    """按 row_ids 隔离数据。被隔离的行从主数据集中移除，另存为 quarantine 数据集。

    返回 {"clean_dataset_ref": DatasetRef, "quarantine_dataset_ref": DatasetRef}
    """
    df = load_dataset_version(dataset_id)
    row_ids_set = set(row_ids)

    q_mask = df["row_id"].isin(row_ids_set)
    clean_df = df[~q_mask].copy()
    quarantine_df = df[q_mask].copy()

    # 保存 clean 为新版本
    clean_ref = save_dataset_snapshot(
        clean_df,
        dataset_id,
        reason=f"quarantine: {reason}",
        parent_version=None,
    )

    # 创建 quarantine 数据集
    q_ref = register_dataset(
        path=str(_DATASETS_DIR / dataset_id / f"v{clean_ref.version}.csv"),
        source="quarantined",
        parent_dataset_id=dataset_id,
    )
    # 覆盖 quarantine 的 CSV 为实际隔离行
    q_path = _DATASETS_DIR / q_ref.dataset_id / "v1.csv"
    q_path.parent.mkdir(parents=True, exist_ok=True)
    quarantine_df.to_csv(q_path, index=False, encoding="utf-8-sig")

    return {
        "clean_dataset_ref": clean_ref,
        "quarantine_dataset_ref": q_ref,
    }


# ── 表级不可变 revision（地质术语规范化等单表写入）──────────────────────────


def _table_base(dataset_id: str, table_name: str) -> pathlib.Path:
    """返回数据集表目录基础路径：datasets/{dataset_id}/tables。"""
    return _DATASETS_DIR / _safe_dataset_name(dataset_id) / "tables"


def _revision_pointer_path(dataset_id: str, table_name: str) -> pathlib.Path:
    return _table_base(dataset_id, table_name) / f"{table_name}_revisions.json"


def _file_sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_write_text(path: pathlib.Path, text: str) -> None:
    """临时文件 + 原子替换。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _load_revision_pointer(dataset_id: str, table_name: str) -> dict:
    """读取表 revision 指针；不存在返回空 dict（此时可尝试惰性初始化 r1）。"""
    ptr_path = _revision_pointer_path(dataset_id, table_name)
    if not ptr_path.exists():
        return {}
    try:
        return json.loads(ptr_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        raise FileNotFoundError(f"{table_name} 表 revision 指针损坏: {ptr_path}")


def load_table_revision(
    dataset_id: str,
    table_name: str,
    revision: int | None = None,
) -> tuple[pd.DataFrame, dict]:
    """加载指定表的指定 revision（默认 latest）。

    返回 (DataFrame, revision_info)。revision_info 为指针中该版本的元数据
    （path/sha256/columns/reason/created_at 等）。

    - revision=None → 读取 latest；
    - revision 指定 → 读取该版本，缺失时报错；
    - 指针不存在时尝试惰性初始化 r1（把平铺兼容 CSV 复制为权威 r1）；
    - 表/文件不存在 → FileNotFoundError（调用方应 fail closed，不回退 fixture）。
    """
    ptr = _load_revision_pointer(dataset_id, table_name)

    if not ptr:
        # 惰性初始化 r1：平铺兼容 CSV → tables/{table_name}/r1.csv + 指针
        ptr = _lazy_init_r1(dataset_id, table_name)

    if revision is None:
        latest = ptr.get("latest_revision")
        if not latest:
            raise FileNotFoundError(f"{table_name} 表无可用 revision")
        revision = int(latest)

    revision = int(revision)
    rev_info = dict(ptr.get("revisions", {}).get(str(revision)))
    if not rev_info:
        raise FileNotFoundError(f"{table_name} 表 revision {revision} 不存在")
    rev_info["revision"] = revision
    rel_path = str(rev_info["path"])
    rev_path = (_table_base(dataset_id, table_name) / rel_path).resolve()
    if not rev_path.exists():
        raise FileNotFoundError(f"{table_name} 表 revision {revision} 文件缺失: {rev_path}")
    return pd.read_csv(rev_path, dtype=str), rev_info


def _lazy_init_r1(dataset_id: str, table_name: str) -> dict:
    """指针缺失时，将平铺兼容 CSV 复制为权威 r1 并创建指针。"""
    base = _table_base(dataset_id, table_name)
    flat_path = base / f"{table_name}.csv"
    if not flat_path.exists():
        raise FileNotFoundError(f"{table_name} 表不存在（无平铺 CSV 可初始化为 r1）: {flat_path}")
    rev_dir = base / table_name
    rev_dir.mkdir(parents=True, exist_ok=True)
    r1_path = rev_dir / "r1.csv"
    # 先复制到临时文件再原子替换，避免半写入
    import shutil

    tmp = rev_dir / "r1.csv.tmp"
    shutil.copy2(flat_path, tmp)
    tmp.replace(r1_path)

    df = pd.read_csv(r1_path, dtype=str)
    ptr = {
        "schema_version": 1,
        "dataset_id": dataset_id,
        "table_name": table_name,
        "latest_revision": 1,
        "revisions": {
            "1": {
                "path": f"{table_name}/r1.csv",
                "parent_revision": None,
                "sha256": _file_sha256(r1_path),
                "row_count": len(df),
                "columns": list(df.columns),
                "reason": "data_ingestion",
                "created_at": datetime.now(UTC).isoformat(),
            }
        },
    }
    _atomic_write_text(_revision_pointer_path(dataset_id, table_name), json.dumps(ptr, ensure_ascii=False, indent=2))
    return ptr


def save_table_revision(
    dataset_id: str,
    table_name: str,
    df: pd.DataFrame,
    expected_revision: int,
    reason: str,
    review_id: str | None = None,
    confirmation_id: str | None = None,
) -> dict:
    """原子写入表的新 revision，返回 revision_info。

    - expected_revision=0：指针不存在时，直接用 ``df`` 初始化 r1（数据接入场景）；
    - expected_revision=N>0：必须等于当前 latest，否则抛 ValueError（并发冲突）；
    - CSV 写入临时文件后原子替换为 r{N+1}.csv，先写 CSV 再更新指针；
    - 指针同样原子替换；
    - 写入后回读并校验文件存在、row_count、sha256，返回新 revision_info。
    """
    ptr = _load_revision_pointer(dataset_id, table_name)

    if int(expected_revision) == 0:
        if ptr:
            raise ValueError(f"{table_name} 表 revision 指针已存在，无法以 expected_revision=0 初始化 r1")
        rev_dir = _table_base(dataset_id, table_name) / table_name
        rev_dir.mkdir(parents=True, exist_ok=True)
        r1_path = rev_dir / "r1.csv"
        tmp_path = rev_dir / "r1.csv.tmp"
        df.to_csv(tmp_path, index=False, encoding="utf-8-sig")
        tmp_path.replace(r1_path)
        written = pd.read_csv(r1_path, dtype=str)
        rev_info = {
            "revision": 1,
            "path": f"{table_name}/r1.csv",
            "parent_revision": None,
            "sha256": _file_sha256(r1_path),
            "row_count": len(written),
            "columns": list(written.columns),
            "reason": reason,
            "review_id": review_id,
            "confirmation_id": confirmation_id,
            "created_at": datetime.now(UTC).isoformat(),
        }
        ptr = {
            "schema_version": 1,
            "dataset_id": dataset_id,
            "table_name": table_name,
            "latest_revision": 1,
            "revisions": {"1": rev_info},
        }
        _atomic_write_text(_revision_pointer_path(dataset_id, table_name), json.dumps(ptr, ensure_ascii=False, indent=2))
        return rev_info

    if not ptr:
        ptr = _lazy_init_r1(dataset_id, table_name)
    current_latest = int(ptr.get("latest_revision", 0))
    if int(expected_revision) != current_latest:
        raise ValueError(f"{table_name} 表 revision 冲突: 期望 {expected_revision}，当前 latest 为 {current_latest}；请重新 preview")

    new_revision = current_latest + 1
    rev_dir = _table_base(dataset_id, table_name) / table_name
    rev_dir.mkdir(parents=True, exist_ok=True)
    csv_path = rev_dir / f"r{new_revision}.csv"
    tmp_path = rev_dir / f"r{new_revision}.csv.tmp"
    df.to_csv(tmp_path, index=False, encoding="utf-8-sig")
    tmp_path.replace(csv_path)

    # 写入后回读校验
    written = pd.read_csv(csv_path, dtype=str)
    rev_info = {
        "revision": new_revision,
        "path": f"{table_name}/r{new_revision}.csv",
        "parent_revision": current_latest,
        "sha256": _file_sha256(csv_path),
        "row_count": len(written),
        "columns": list(written.columns),
        "reason": reason,
        "review_id": review_id,
        "confirmation_id": confirmation_id,
        "created_at": datetime.now(UTC).isoformat(),
    }

    # 更新指针（原子）
    ptr["latest_revision"] = new_revision
    ptr.setdefault("revisions", {})[str(new_revision)] = rev_info
    _atomic_write_text(_revision_pointer_path(dataset_id, table_name), json.dumps(ptr, ensure_ascii=False, indent=2))

    return rev_info
