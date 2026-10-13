"""Deterministic terminology normalization primitives."""

from .operator import (
    ContractError,
    LexiconEntry,
    NormalizedText,
    TerminologyChange,
    lexicon_fingerprint,
    normalize_text,
    prepare_lexicon_entries,
    source_rows_fingerprint,
)

__all__ = [
    "LexiconEntry",
    "ContractError",
    "NormalizedText",
    "TerminologyChange",
    "lexicon_fingerprint",
    "normalize_text",
    "prepare_lexicon_entries",
    "source_rows_fingerprint",
]
