"""Persistence for immutable terminology-normalization review artifacts."""

from __future__ import annotations

import json
import pathlib

from app.ddprocessing.schemas.terminology import TerminologyReview

_REVIEWS_DIR = pathlib.Path(".deer-flow/ddprocessing/results/terminology_reviews")


def save_terminology_review(review: TerminologyReview) -> str:
    _REVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    path = _REVIEWS_DIR / f"{review.review_id}.json"
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(
        json.dumps(review.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temp_path.replace(path)
    return review.review_id


def load_terminology_review(review_id: str) -> TerminologyReview:
    path = _REVIEWS_DIR / f"{review_id}.json"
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
