"""Pure operators for dictionary-based geological terminology normalization.

The MVP deliberately performs one deterministic, literal replacement pass. It
does not infer missing terms, interpret geological meaning, or mutate source
records. Ambiguous dictionaries fail closed before any text is processed.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass


class ContractError(ValueError):
    """Stable contract failure for invalid or ambiguous lexicon input."""

    error_code = "TERMINOLOGY_CONTRACT_INVALID"


@dataclass(frozen=True, slots=True)
class LexiconEntry:
    """One provisional mapping from a recorded term to a preferred term."""

    alias: str
    canonical: str
    domain: str


@dataclass(frozen=True, slots=True)
class TerminologyChange:
    """A non-overlapping replacement span in surface-normalized source text."""

    domain: str
    source_term: str
    target_term: str
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class NormalizedText:
    """Normalized text plus auditable term-level changes."""

    text: str | None
    changes: tuple[TerminologyChange, ...]


def _surface_normalize(value: object) -> str | None:
    """Apply conservative compatibility normalization; preserve punctuation."""

    if value is None:
        return None
    text = str(value).replace("\u00a0", " ").replace("\u200b", "")
    # Whole-string NFKC rewrites Chinese commas and other editorial marks.
    # Normalize compatible letters/numbers one character at a time but retain
    # punctuation exactly as recorded so the MVP does not perform copy editing.
    return "".join(unicodedata.normalize("NFKC", char) if unicodedata.category(char)[:1] in {"L", "N"} else char for char in text)


def prepare_lexicon_entries(domain_mappings: Mapping[str, Mapping[str, str]]) -> tuple[LexiconEntry, ...]:
    """Validate and flatten domain dictionaries into deterministic entries.

    The same alias may occur in multiple domain files only when every domain
    points to the same canonical term. Mapping chains are rejected because a
    one-pass preview would otherwise be non-idempotent.
    """

    by_alias: dict[str, LexiconEntry] = {}
    for domain in sorted(domain_mappings):
        for raw_alias, raw_canonical in sorted(domain_mappings[domain].items()):
            alias = (_surface_normalize(raw_alias) or "").strip()
            canonical = (_surface_normalize(raw_canonical) or "").strip()
            if not alias or not canonical:
                raise ContractError(f"词典 {domain!r} 含空术语映射")
            existing = by_alias.get(alias)
            if existing is not None and existing.canonical != canonical:
                raise ContractError(f"术语 {alias!r} 在 {existing.domain!r} 与 {domain!r} 中映射冲突: {existing.canonical!r} != {canonical!r}")
            by_alias.setdefault(alias, LexiconEntry(alias=alias, canonical=canonical, domain=domain))

    for entry in by_alias.values():
        chained = by_alias.get(entry.canonical)
        if chained is not None and chained.canonical != entry.canonical:
            raise ContractError(f"词典含非幂等映射链: {entry.alias!r} -> {entry.canonical!r} -> {chained.canonical!r}")

    return tuple(sorted(by_alias.values(), key=lambda item: (-len(item.alias), item.alias, item.domain)))


def normalize_text(value: object, entries: Sequence[LexiconEntry]) -> NormalizedText:
    """Normalize one value with leftmost-longest, non-overlapping matching.

    A shorter alias is not replaced when the current text already contains its
    longer canonical form at the same position (for example ``黄铁`` inside
    ``黄铁矿``). This avoids the classic ``黄铁矿矿`` corruption.
    """

    text = _surface_normalize(value)
    if text is None:
        return NormalizedText(text=None, changes=())

    candidates: list[tuple[int, int, LexiconEntry]] = []
    for entry in entries:
        if entry.alias == entry.canonical:
            continue
        start = 0
        while True:
            start = text.find(entry.alias, start)
            if start < 0:
                break
            if entry.canonical.startswith(entry.alias) and text.startswith(entry.canonical, start):
                start += max(1, len(entry.alias))
                continue
            candidates.append((start, start + len(entry.alias), entry))
            start += max(1, len(entry.alias))

    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0]), item[2].alias, item[2].domain))
    accepted: list[tuple[int, int, LexiconEntry]] = []
    occupied_until = -1
    for start, end, entry in candidates:
        if start < occupied_until:
            continue
        accepted.append((start, end, entry))
        occupied_until = end

    normalized = text
    changes: list[TerminologyChange] = []
    for start, end, entry in reversed(accepted):
        normalized = normalized[:start] + entry.canonical + normalized[end:]
    for start, end, entry in accepted:
        changes.append(
            TerminologyChange(
                domain=entry.domain,
                source_term=entry.alias,
                target_term=entry.canonical,
                start=start,
                end=end,
            )
        )
    return NormalizedText(text=normalized, changes=tuple(changes))


def lexicon_fingerprint(entries: Sequence[LexiconEntry]) -> str:
    """Return a stable digest for the exact dictionary used in a preview."""

    payload = [asdict(entry) for entry in entries]
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def source_rows_fingerprint(rows: Iterable[Mapping[str, object]], fields: Sequence[str]) -> str:
    """Digest row identity and source fields so stale previews cannot be applied."""

    canonical_rows = []
    for row in rows:
        canonical_rows.append(
            {
                "row_id": _surface_normalize(row.get("row_id")),
                **{field: _surface_normalize(row.get(field)) for field in fields},
            }
        )
    raw = json.dumps(canonical_rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
