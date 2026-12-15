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
import io
import json
import pathlib
import re as _re
import shutil
import tempfile
import threading
import uuid
from datetime import UTC, datetime

import pandas as pd

from app.ddprocessing.repositories._scope import repository_path
from app.ddprocessing.repositories._file_lock import FileLock
from app.ddprocessing.schemas.common import DatasetRef, DatasetVersionRef

_FIXTURES_DIR = pathlib.Path(__file__).parent.parent / "tests" / "fixtures"
_DEFAULT_CSV = _FIXTURES_DIR / "merged_test_data.csv"
_DATASETS_DIR = pathlib.Path(".deer-flow/ddprocessing/datasets")


def _table_revision_lock(dataset_id: str, table_name: str) -> "FileLock":
    return FileLock(_table_base(dataset_id, table_name) / f"{table_name}_revisions.lock")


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


def _validate_dataset_id(dataset_id: str) -> str:
    """限制 dataset_id 为安全名称，拒绝路径分隔符、上级目录与纯点号。"""
    if not dataset_id or not _re.fullmatch(r"[A-Za-z0-9_-]+", dataset_id):
        raise ValueError(f"非法数据集 ID（禁止路径分隔符/逃逸）: {dataset_id!r}")
    return dataset_id


def register_structured_dataset(
    tables: dict[str, pd.DataFrame],
    summary: dict,
    *,
    retain_legacy_files: bool = False,
    thread_id: str | None = None,
) -> str:
    """Publish a structured dataset after all its tables have been written."""
    dataset_id = f"ingestion_{uuid.uuid4().hex[:12]}"
    directory = repository_path(_DATASETS_DIR, dataset_id)
    directory.mkdir(parents=True)
    try:
        table_metadata = {}
        for name, table in tables.items():
            _validate_table_name(name)
            table_metadata[name] = {"row_count": len(table), "columns": list(table.columns)}
            if name == "geological_event":
                table_metadata[name]["materialization_state"] = "not_requested"
            if retain_legacy_files:
                _atomic_write_csv(table, directory / "tables" / f"{name}.csv")
                if name != "geology_interval" or table.empty:
                    continue
            save_table_revision(dataset_id, name, table, expected_revision=0, reason="data_ingestion")

        metadata = {"dataset_id": dataset_id, "source": "ingestion", "created_at": datetime.now(UTC).isoformat()}
        if retain_legacy_files:
            primary = next(
                (tables[name] for name in ("geology_interval", "hole_record", "sample_assay") if not tables[name].empty),
                tables["hole_record"],
            )
            primary_path = directory / "v1.csv"
            _atomic_write_csv(primary, primary_path)
            save_dataset_snapshot(primary, dataset_id, reason="data_ingestion", thread_id=thread_id)
            metadata.update(path=str(primary_path.resolve()), row_count=len(primary), column_count=len(primary.columns))

        _atomic_write_text(
            directory / "tables" / "tables_meta.json",
            json.dumps({"dataset_id": dataset_id, "tables": table_metadata, "summary": summary}, ensure_ascii=False, indent=2),
        )
        _atomic_write_text(directory / "meta.json", json.dumps(metadata, ensure_ascii=False, indent=2))
    except Exception:
        shutil.rmtree(directory)
        raise
    return dataset_id


def _validate_table_name(table_name: str) -> str:
    """限制表名为安全名称（字母数字下划线）。"""
    if not table_name or not _re.fullmatch(r"[A-Za-z0-9_]+", table_name):
        raise ValueError(f"非法表名: {table_name!r}")
    return table_name


def _table_base(dataset_id: str, table_name: str) -> pathlib.Path:
    """返回数据集表目录基础路径：datasets/{dataset_id}/tables。"""
    _validate_dataset_id(dataset_id)
    _validate_table_name(table_name)
    return repository_path(_DATASETS_DIR, dataset_id, "tables")


def _revision_pointer_path(dataset_id: str, table_name: str) -> pathlib.Path:
    return _table_base(dataset_id, table_name) / f"{table_name}_revisions.json"


def _file_sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_write_text(path: pathlib.Path, text: str) -> None:
    """临时文件 + 原子替换（目标若已存在则覆盖为原子替换语义）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _atomic_write_csv(df: pd.DataFrame, path: pathlib.Path) -> None:
    """用唯一临时名写 CSV 后原子替换到正式 revision 文件。

    若正式目标文件已存在则拒绝覆盖（不可变 revision 契约）。
    """
    if path.exists():
        raise FileExistsError(f"revision 文件已存在，禁止覆盖: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp", prefix=f".{path.stem}.")
    import os

    tmp_path = pathlib.Path(tmp_name)
    os.close(fd)
    try:
        df.to_csv(tmp_path, index=False, encoding="utf-8-sig")
        if path.exists():
            raise FileExistsError(f"revision 文件已存在，禁止覆盖: {path}")
        tmp_path.replace(path)
    finally:
        tmp_path.unlink(missing_ok=True)


def _load_revision_pointer(dataset_id: str, table_name: str) -> dict:
    """读取表 revision 指针；不存在返回空 dict（此时可尝试惰性初始化 r1）。"""
    ptr_path = _revision_pointer_path(dataset_id, table_name)
    if not ptr_path.exists():
        return {}
    try:
        ptr = json.loads(ptr_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        raise ValueError(f"{table_name} 表 revision 指针损坏（无法解析）: {ptr_path}")
    _validate_pointer(ptr, dataset_id, table_name)
    return ptr


def _validate_pointer(ptr: object, dataset_id: str, table_name: str) -> dict:
    """严格校验 revision 指针的根对象、revisions、latest_revision 结构。

    - 根必须是 dict，且含 schema_version / dataset_id / table_name / latest_revision / revisions；
    - dataset_id、table_name 必须与实际请求一致；
    - latest_revision 必须是正整数；
    - revisions 必须是 dict，latest 指向的版本必须存在；
    - 每个版本条目必须是 dict 且含非空 path / sha256 / columns（row_count 可为 0）。
    任何结构不符都抛 ValueError（fail closed），绝不静默跳过。
    """
    if not isinstance(ptr, dict):
        raise ValueError(f"{table_name} 表 revision 指针根对象必须是对象")
    if ptr.get("schema_version") != 1:
        raise ValueError(f"{table_name} 表 revision 指针 schema_version 不受支持: {ptr.get('schema_version')!r}")
    if ptr.get("dataset_id") != dataset_id:
        raise ValueError(f"{table_name} 表 revision 指针 dataset_id 与请求不符")
    if ptr.get("table_name") != table_name:
        raise ValueError(f"{table_name} 表 revision 指针 table_name 与请求不符")
    latest = ptr.get("latest_revision")
    if not isinstance(latest, int) or latest < 1:
        raise ValueError(f"{table_name} 表 revision 指针 latest_revision 非法: {latest!r}")
    revisions = ptr.get("revisions")
    if not isinstance(revisions, dict) or not revisions:
        raise ValueError(f"{table_name} 表 revision 指针缺少 revisions")
    if str(latest) not in revisions:
        raise ValueError(f"{table_name} 表 revision 指针 latest_revision={latest} 无对应版本记录")
    # 版本链必须连续：revisions key 恰好为 {"1", ..., str(latest)}
    expected_keys = {str(i) for i in range(1, latest + 1)}
    if set(revisions.keys()) != expected_keys:
        raise ValueError(f"{table_name} 表 revision 指针版本链不连续: {sorted(revisions.keys())} != {sorted(expected_keys)}")
    for rev_key, rev in revisions.items():
        if not _re.fullmatch(r"[1-9]\d*", str(rev_key)):
            raise ValueError(f"{table_name} 表 revision key 必须是正整数: {rev_key!r}")
        if not isinstance(rev, dict):
            raise ValueError(f"{table_name} 表 revision {rev_key} 条目必须是对象")
        # path 必须精确等于 {table_name}/r{revision}.csv（相对 tables/ 目录）
        expected_path = f"{table_name}/r{int(rev_key)}.csv"
        if rev.get("path") != expected_path:
            raise ValueError(f"{table_name} 表 revision {rev_key} path 非法: {rev.get('path')!r}，应为 {expected_path!r}")
        sha = rev.get("sha256")
        if not isinstance(sha, str) or not _re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError(f"{table_name} 表 revision {rev_key} sha256 非法（应为 64 位十六进制）")
        if not isinstance(rev.get("row_count"), int) or rev["row_count"] < 0:
            raise ValueError(f"{table_name} 表 revision {rev_key} row_count 缺失或非法")
        cols = rev.get("columns")
        if not isinstance(cols, list) or not all(isinstance(c, str) for c in cols):
            raise ValueError(f"{table_name} 表 revision {rev_key} columns 必须是字符串列表")
        # parent_revision 与版本链一致：r1 无 parent，rN (N>1) 的 parent 为 N-1
        n = int(rev_key)
        parent = rev.get("parent_revision")
        if n == 1:
            if parent is not None:
                raise ValueError(f"{table_name} 表 revision 1 不应有 parent_revision")
        else:
            if parent != n - 1:
                raise ValueError(f"{table_name} 表 revision {n} parent_revision 应为 {n - 1}，实际 {parent!r}")
    return ptr


def load_table_revision(
    dataset_id: str,
    table_name: str,
    revision: int | None = None,
) -> tuple[pd.DataFrame, dict]:
    """加载指定表的指定 revision（默认 latest）。

    返回 (DataFrame, revision_info)。revision_info 为指针中该版本的元数据
    （path/sha256/columns/reason/created_at 等）。

    - 入口即校验 dataset_id / table_name 安全名；
    - revision=None → 读取 latest；
    - revision 指定 → 读取该版本，缺失时报错；
    - 指针不存在时尝试惰性初始化 r1（把平铺兼容 CSV 复制为权威 r1）；
    - 表/文件不存在 → 报错（调用方 fail closed，不回退 fixture）；
    - 读取时**重新计算文件哈希**并与指针 sha256 比对，另校验 row_count / columns。
    """
    _validate_dataset_id(dataset_id)
    _validate_table_name(table_name)
    ptr = _load_revision_pointer(dataset_id, table_name)

    if not ptr:
        # 惰性初始化 r1：进入文件锁后**重新检查指针**，避免两进程同时初始化
        with _table_revision_lock(dataset_id, table_name):
            ptr = _load_revision_pointer(dataset_id, table_name)
            if not ptr:
                ptr = _lazy_init_r1(dataset_id, table_name)
        _validate_pointer(ptr, dataset_id, table_name)

    return _read_table_revision(dataset_id, table_name, ptr, revision)


def _read_table_revision(dataset_id: str, table_name: str, ptr: dict, revision: int | None) -> tuple[pd.DataFrame, dict]:
    if revision is None:
        revision = int(ptr["latest_revision"])

    revision = int(revision)
    rev_info = ptr.get("revisions", {}).get(str(revision))
    if not rev_info or not isinstance(rev_info, dict):
        raise ValueError(f"{table_name} 表 revision {revision} 不存在")
    rev_info = dict(rev_info)
    rev_info["revision"] = revision
    rel_path = str(rev_info.get("path", ""))
    # path 为 {table_name}/r{revision}.csv（相对 tables/）；_validate_pointer 已强制格式
    tables_base = _table_base(dataset_id, table_name).resolve()
    rev_path = (tables_base / rel_path).resolve()
    rev_dir = (tables_base / table_name).resolve()
    if rev_path.parent != rev_dir:
        raise ValueError(f"{table_name} 表 revision 路径越界: {rel_path}")
    if not rev_path.exists():
        raise ValueError(f"{table_name} 表 revision {revision} 文件缺失: {rev_path}")
    # 重新计算哈希，与指针比对；sha256 缺失已在 _validate_pointer 拦截，此处必存在
    actual_hash = _file_sha256(rev_path)
    if actual_hash != str(rev_info["sha256"]):
        raise ValueError(f"{table_name} 表 revision {revision} 文件哈希与指针不一致（内容可能被修改），请检查存储完整性")
    df = pd.read_csv(rev_path, dtype=str)
    if len(df) != int(rev_info.get("row_count", -1)):
        raise ValueError(f"{table_name} 表 revision {revision} 行数与指针不一致")
    if list(df.columns) != list(rev_info.get("columns", [])):
        raise ValueError(f"{table_name} 表 revision {revision} 列与指针不一致")
    return df, rev_info


def read_structured_table(dataset_id: str, table_name: str) -> tuple[pd.DataFrame, dict]:
    """Read the current named table without initializing a revision."""
    base = _table_base(dataset_id, table_name)
    if not (base.parent / "meta.json").is_file():
        raise FileNotFoundError(f"数据集未登记: {dataset_id}")
    if pointer := _load_revision_pointer(dataset_id, table_name):
        return _read_table_revision(dataset_id, table_name, pointer, revision=None)

    contents = (base / f"{table_name}.csv").read_bytes()
    return pd.read_csv(io.BytesIO(contents), dtype=str), {
        "revision": None,
        "sha256": hashlib.sha256(contents).hexdigest(),
    }


def _lazy_init_r1(
    dataset_id: str,
    table_name: str,
    df: pd.DataFrame | None = None,
    *,
    publish: bool = True,
) -> dict:
    """指针缺失时，将平铺兼容 CSV 复制为权威 r1 并创建指针。

    必须在 _table_revision_lock 内调用（load_table_revision 已加锁）。
    使用 _atomic_write_csv 保证唯一临时名 + 正式 r1 已存在则拒绝覆盖。
    """
    base = _table_base(dataset_id, table_name)
    flat_path = base / f"{table_name}.csv"
    if not flat_path.exists():
        raise FileNotFoundError(f"{table_name} 表不存在（无平铺 CSV 可初始化为 r1）: {flat_path}")
    rev_dir = base / table_name
    rev_dir.mkdir(parents=True, exist_ok=True)
    r1_path = rev_dir / "r1.csv"
    if df is None:
        df = pd.read_csv(flat_path, dtype=str)
    _atomic_write_csv(df, r1_path)  # 已存在则拒绝覆盖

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
    if publish:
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
    - expected_revision=N>0：必须等于当前 latest，否则抛 ValueError（并发冲突 / stale）；
    - 全程持有 (dataset, table) 级跨进程锁，覆盖 读取指针→校验→写 rN+1→更新指针；
    - CSV 用唯一临时名写入后原子替换，正式目标已存在则拒绝覆盖（不可变契约）；
    - 指针在 CSV 写入成功后才原子更新；写入后回读校验 row_count/sha256；
    - revision 冲突 / 指针损坏 / 覆盖冲突 均抛稳定领域异常，调用方映射为 blocked/stale。
    """
    _validate_dataset_id(dataset_id)
    table_name = _validate_table_name(table_name)
    with _table_revision_lock(dataset_id, table_name):
        ptr = _load_revision_pointer(dataset_id, table_name)

        if int(expected_revision) == 0:
            if ptr:
                raise ValueError(f"{table_name} 表 revision 指针已存在，无法以 expected_revision=0 初始化 r1")
            rev_dir = _table_base(dataset_id, table_name) / table_name
            rev_dir.mkdir(parents=True, exist_ok=True)
            r1_path = rev_dir / "r1.csv"
            _atomic_write_csv(df, r1_path)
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

        return _append_table_revision(dataset_id, table_name, ptr, df, reason, review_id, confirmation_id)


def _append_table_revision(
    dataset_id: str,
    table_name: str,
    pointer: dict,
    df: pd.DataFrame,
    reason: str,
    review_id: str | None,
    confirmation_id: str | None,
    quarantine: dict | None = None,
) -> dict:
    """Append under the table lock and publish only after the artifacts exist."""
    parent = pointer["latest_revision"]
    parent_sha256 = pointer["revisions"][str(parent)]["sha256"]
    revision = parent + 1
    path = f"{table_name}/r{revision}.csv"
    csv_path = _table_base(dataset_id, table_name) / path
    _atomic_write_csv(df, csv_path)
    try:
        written = pd.read_csv(csv_path, dtype=str)
        info = {
            "revision": revision,
            "path": path,
            "parent_revision": parent,
            "parent_sha256": parent_sha256,
            "sha256": _file_sha256(csv_path),
            "row_count": len(written),
            "columns": list(written.columns),
            "reason": reason,
            "review_id": review_id,
            "confirmation_id": confirmation_id,
            "created_at": datetime.now(UTC).isoformat(),
        }
        if quarantine is not None:
            info["quarantine"] = quarantine
        pointer["latest_revision"] = revision
        pointer["revisions"][str(revision)] = info
        _atomic_write_text(_revision_pointer_path(dataset_id, table_name), json.dumps(pointer, ensure_ascii=False, indent=2))
    except Exception:
        csv_path.unlink(missing_ok=True)
        raise
    return info


def _publish_quarantine(
    dataset_id: str,
    table_name: str,
    parent_info: dict,
    rows: pd.DataFrame,
    confirmation_id: str,
) -> dict:
    quarantine_id = f"quarantined_{uuid.UUID(confirmation_id).hex}"
    destination = repository_path(_DATASETS_DIR, quarantine_id)
    revision_path = f"{table_name}/r1.csv"
    relative_path = f"tables/{revision_path}"
    with tempfile.TemporaryDirectory(prefix=".quarantine-", dir=destination.parent) as work:
        staged = pathlib.Path(work) / quarantine_id
        _atomic_write_csv(rows, staged / relative_path)
        ref = {
            "dataset_id": quarantine_id,
            "table_name": table_name,
            "path": relative_path,
            "revision": 1,
            "sha256": _file_sha256(staged / relative_path),
            "row_count": len(rows),
        }
        metadata = {
            **ref,
            "source": "quarantined",
            "parent_dataset_id": dataset_id,
            "source_revision": parent_info["revision"],
            "source_sha256": parent_info["sha256"],
            "confirmation_id": confirmation_id,
            "column_count": len(rows.columns),
            "created_at": datetime.now(UTC).isoformat(),
        }
        revision = {
            "path": revision_path,
            "parent_revision": None,
            "sha256": ref["sha256"],
            "row_count": ref["row_count"],
            "columns": list(rows.columns),
            "confirmation_id": confirmation_id,
            "reason": "quality_quarantine",
            "created_at": metadata["created_at"],
        }
        pointer = {
            "schema_version": 1,
            "dataset_id": quarantine_id,
            "table_name": table_name,
            "latest_revision": 1,
            "revisions": {"1": revision},
        }
        _atomic_write_text(staged / "tables" / f"{table_name}_revisions.json", json.dumps(pointer, ensure_ascii=False, indent=2))
        _atomic_write_text(staged / "meta.json", json.dumps(metadata, ensure_ascii=False, indent=2))
        staged.rename(destination)
    return ref


def save_structured_table_change(
    dataset_id: str,
    table_name: str,
    df: pd.DataFrame,
    *,
    expected_revision: int | None,
    expected_sha256: str,
    reason: str,
    confirmation_id: str,
    isolated_rows: pd.DataFrame | None = None,
) -> dict:
    """Compare and write a confirmed table change and optional isolated rows."""
    with _table_revision_lock(dataset_id, table_name):
        original, source = read_structured_table(dataset_id, table_name)
        if source["revision"] != expected_revision or source["sha256"] != expected_sha256:
            raise ValueError("来源表版本或内容已变化，请重新预览。")

        pointer = _load_revision_pointer(dataset_id, table_name)
        bootstrapping = not pointer
        if bootstrapping:
            pointer = _lazy_init_r1(dataset_id, table_name, original, publish=False)
        parent = pointer["revisions"][str(pointer["latest_revision"])]
        quarantine = None
        try:
            if isolated_rows is not None:
                parent_info = {**parent, "revision": pointer["latest_revision"]}
                quarantine = _publish_quarantine(dataset_id, table_name, parent_info, isolated_rows, confirmation_id)
            return _append_table_revision(dataset_id, table_name, pointer, df, reason, None, confirmation_id, quarantine)
        except Exception:
            if bootstrapping:
                (_table_base(dataset_id, table_name) / table_name / "r1.csv").unlink(missing_ok=True)
            if quarantine is not None:
                shutil.rmtree(repository_path(_DATASETS_DIR, quarantine["dataset_id"]))
            raise
