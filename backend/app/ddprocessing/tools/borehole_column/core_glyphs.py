"""Clip the bundled M/L legend paths to their original one-unit tile."""

import re

_NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
_POINT = re.compile(rf"([ML])\s*({_NUMBER})\s*,\s*({_NUMBER})")
_SEPARATORS = re.compile(r"\s*")


def _clip_segment(x: float, y: float, dx: float, dy: float) -> tuple[float, float] | None:
    start, end = 0.0, 1.0
    for direction, distance in ((-dx, x), (dx, 1 - x), (-dy, y), (dy, 1 - y)):
        if direction == 0:
            if distance < 0:
                return None
            continue
        ratio = distance / direction
        if direction < 0:
            start = max(start, ratio)
        else:
            end = min(end, ratio)
        if start > end:
            return None
    return start, end


def clip_legend_paths(paths: tuple[str, ...]) -> str:
    """Return vector strokes within [0, 1]² from the bundled viewBox 0 -1 1 1."""
    segments = []
    for path in paths:
        prior = None
        cursor = 0
        for point in _POINT.finditer(path):
            if not _SEPARATORS.fullmatch(path[cursor:point.start()]):
                raise ValueError("岩性图例只支持已登记的折线路径。")
            cursor = point.end()
            command, x_raw, y_raw = point.groups()
            x, y = float(x_raw), float(y_raw) + 1
            if command == "L" and prior is not None:
                x0, y0 = prior
                dx, dy = x - x0, y - y0
                clipped = _clip_segment(x0, y0, dx, dy)
                if clipped is not None:
                    start, end = clipped
                    segments.append(f"M{x0 + dx * start:.6g},{y0 + dy * start:.6g}L{x0 + dx * end:.6g},{y0 + dy * end:.6g}")
            prior = (x, y)
        if not _SEPARATORS.fullmatch(path[cursor:]):
            raise ValueError("岩性图例只支持已登记的折线路径。")
    if not segments:
        raise ValueError("岩性图例在绘制范围内没有路径。")
    return " ".join(segments)
