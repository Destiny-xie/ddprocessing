"""Fit adjacent geology rows around their depth positions without losing text."""

from collections.abc import Sequence


def _fit_ordered(targets: Sequence[float]) -> list[float]:
    """Fit nondecreasing offsets by pooling neighboring blocks that disagree."""
    blocks: list[tuple[float, int]] = []
    for target in targets:
        blocks.append((target, 1))
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            right, right_count = blocks.pop()
            left, left_count = blocks.pop()
            count = left_count + right_count
            blocks.append((left + (right - left) * (right_count / count), count))
    return [value for value, count in blocks for _ in range(count)]


def fit_geology_rows(
    intervals: Sequence[tuple[float, float, float]],
    top: float,
    bottom: float,
) -> list[tuple[float, float]]:
    """Place measured spans as display rows with a minimum height per row.

    Each tuple has the original top and bottom and the wrapped text height.
    Touching rows share a measured boundary and retain one shared display rule.
    """
    measured = [top]
    minimum = [0.0]
    span_indices = []
    for start, end, height in intervals:
        if start > measured[-1]:
            measured.append(start)
            minimum.append(minimum[-1])
        start_index = len(measured) - 1
        measured.append(end)
        minimum.append(minimum[-1] + height)
        span_indices.append((start_index, len(measured) - 1))

    # With the minimum row heights removed, offsets only have to stay ordered.
    offsets = _fit_ordered([actual - base for actual, base in zip(measured, minimum, strict=True)])
    upper = max(top, bottom - minimum[-1])
    fitted = [base + min(upper, max(top, offset)) for base, offset in zip(minimum, offsets, strict=True)]
    return [(fitted[start], fitted[end]) for start, end in span_indices]
