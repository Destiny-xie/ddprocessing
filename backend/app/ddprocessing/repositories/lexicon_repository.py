"""
知识词典持久化仓储

负责岩性/蚀变/矿物/构造四个领域词典的加载、更新和变更日志。
词典存储在 config/lexicons/{domain}.json。
"""

import json
import pathlib
import uuid
from datetime import UTC, datetime

_LEXICONS_DIR = pathlib.Path(__file__).parent.parent / "config" / "lexicons"
_CHANGE_LOG_DIR = pathlib.Path(".deer-flow/ddprocessing/results")


def load_lexicon(domain: str) -> dict[str, str]:
    """加载指定领域的词典。返回 {variant → standard_term} 映射表。

    domain: lithology / alteration / mineral / structure
    """
    path = _LEXICONS_DIR / f"{domain}.json"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("entries", {})


def save_lexicon(domain: str, entries: dict[str, str]) -> None:
    """覆盖保存整个词典文件（原子写入），并记录变更日志。"""
    path = _LEXICONS_DIR / f"{domain}.json"
    # 保留原有的 domain 和 description
    existing = {}
    if path.exists():
        with open(path, encoding="utf-8") as f:
            existing = json.load(f)
    data = {
        "domain": domain,
        "description": existing.get("description", ""),
        "entries": entries,
    }
    # 原子写入：先写临时文件再 rename
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(path)


def append_lexicon_mapping(domain: str, source_term: str, target_term: str, confirmed_by: str | None = None) -> str:
    """向词典追加一条映射。返回变更 ID。"""
    entries = load_lexicon(domain)
    entries[source_term] = target_term
    save_lexicon(domain, entries)

    change_id = f"lexicon_{uuid.uuid4().hex[:8]}"
    save_lexicon_change_log(
        {
            "change_id": change_id,
            "domain": domain,
            "source_term": source_term,
            "target_term": target_term,
            "confirmed_by": confirmed_by or "agent",
            "created_at": datetime.now(UTC).isoformat(),
        }
    )
    return change_id


def save_lexicon_change_log(change: dict) -> str:
    """保存词典变更日志。返回 change_id。"""
    log_path = _CHANGE_LOG_DIR / "lexicon_changes.jsonl"
    _CHANGE_LOG_DIR.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(change, ensure_ascii=False) + "\n")
    return change.get("change_id", "")
