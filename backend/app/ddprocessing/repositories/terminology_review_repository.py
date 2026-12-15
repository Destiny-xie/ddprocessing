"""Persistence for immutable terminology-normalization review artifacts."""

from __future__ import annotations

import json
import pathlib
import re

from app.ddprocessing.repositories._scope import repository_path
from app.ddprocessing.schemas.terminology import TerminologyReview

_REVIEWS_DIR = pathlib.Path(".deer-flow/ddprocessing/results/terminology_reviews")


def _review_path(review_id: str) -> pathlib.Path:
    if not re.fullmatch(r"termreview_[0-9a-f]{12}", review_id):
        raise ValueError("非法术语审查 ID。")
    return repository_path(_REVIEWS_DIR, f"{review_id}.json", category="results/terminology_reviews")


def save_terminology_review(review: TerminologyReview) -> str:
    path = _review_path(review.review_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(
        json.dumps(review.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temp_path.replace(path)
    return review.review_id


def load_terminology_review(review_id: str) -> TerminologyReview:
    path = _review_path(review_id)
    if not path.exists():
        raise FileNotFoundError(f"术语规范化审查不存在: {review_id}")
    return TerminologyReview(**json.loads(path.read_text(encoding="utf-8")))


def mark_terminology_review_applied(
    review_id: str,
    applied_revision: int,
    applied_artifact_hash: str,
) -> TerminologyReview:
    """标记审查已应用：绑定新表 revision 与内容 hash。"""
    review = load_terminology_review(review_id)
    review.status = "applied"
    review.applied_revision = applied_revision
    review.applied_artifact_hash = applied_artifact_hash
    save_terminology_review(review)
    return review
