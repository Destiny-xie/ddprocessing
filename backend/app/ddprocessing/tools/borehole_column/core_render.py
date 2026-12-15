"""Render standard-table drillhole data as a standalone engineering sheet."""

import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from unicodedata import east_asian_width
from xml.etree.ElementTree import Element, SubElement, tostring

from app.ddprocessing.schemas.borehole_column import BoreholeColumn, ColumnGeology, ColumnInterval

from .core_geology_layout import fit_geology_rows
from .core_glyphs import clip_legend_paths

SVG_NS = "http://www.w3.org/2000/svg"
_XLINK_NS = "http://www.w3.org/1999/xlink"
_LEGEND = (
    ("fragmented", "碎裂岩"),
    ("silt", "粉砂岩"),
    ("mud", "泥岩"),
    ("limestone", "灰岩"),
    ("rhyolite", "流纹岩"),
    ("porphyry", "斑岩"),
)
LEGEND_KEYS = tuple(key for key, _ in _LEGEND)
TRACK_LABELS = {
    "geology_interval": "分层情况",
    "sample_assay": "采样情况",
    "survey_record": "测斜",
    "hole_structure": "孔结构",
}
DIAGNOSTIC_LABELS = {
    "missing_table": "缺少标准表",
    "empty_track": "此孔无记录",
    "invalid_interval": "无效深度区间",
    "invalid_row_id": "缺失或重复来源行 ID",
    "missing_values": "必需显示值缺失",
    "overlapping_intervals": "重叠测深区间并列绘制",
    "beyond_total_depth": "记录超出声明终孔深",
    "missing_elements": "请求的元素列缺失",
}
_XML_INVALID = re.compile(r"[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
_SCALE_DENOMINATOR = 200
_UNIT_MM = .5
_UNITS_PER_METRE = 1000 / (_SCALE_DENOMINATOR * _UNIT_MM)
_SCALE_LABEL = f"1:{_SCALE_DENOMINATOR}"
_MARGIN = 20
_HEADER_TOP = 148
_HEADER_HEIGHT = 68
_BODY_TOP = _HEADER_TOP + _HEADER_HEIGHT
_RULER_WIDTH = 56
_LAYER_FIELDS = 5
_ROCK_WIDTH = 68
_LEADER_GUTTER = 24
_DESCRIPTION_FONT = 9.5
_DESCRIPTION_LINE = 12
_DESCRIPTION_PAD = 5
_LINE_END_PUNCTUATION = "、。，．：；！？）》】〕〉」』）％%"

_GEOLOGY_COLUMNS = (
    ("分层号", 42), ("孔深 (m)", 58), ("厚度 (m)", 55), ("岩矿芯长 (m)", 65), ("采取率 (%)", 62),
    ("柱状图", _ROCK_WIDTH + 2 * _LEADER_GUTTER), ("地质描述", 350), ("轴心夹角", 54), ("标本号", 48),
)
_SAMPLE_COLUMNS = (
    ("样品号", 68), ("化验号", 54), ("自 (m)", 60), ("至 (m)", 60),
    ("样长 (m)", 58), ("岩矿芯长 (m)", 65), ("采取率 (%)", 62),
)
_STRUCTURE_WIDTH = 95
_HYDRO_WIDTH = 76
_REMARK_WIDTH = 56
_LINE = "#444"
_MUTED = "#555"


@dataclass(frozen=True)
class _GeologyText:
    record: ColumnGeology
    title: str
    lines: list[str]

    @property
    def height(self) -> float:
        return _DESCRIPTION_LINE * len(self.lines) + 2 * _DESCRIPTION_PAD


def _xml(value: object) -> str:
    return _XML_INVALID.sub("�", str(value))


def _value(value: object, unit: str = "") -> str:
    if value is None:
        return "—"
    formatted = f"{value:.14g}" if isinstance(value, float) else str(value)
    return f"{formatted}{unit}"


def _node(parent: Element, tag: str, **attrs: object) -> Element:
    return SubElement(parent, tag, {key.replace("_", "-"): _xml(value) for key, value in attrs.items()})


def _text(parent: Element, x: float, y: float, text: str, **attrs: object) -> None:
    _node(parent, "text", x=x, y=y, **attrs).text = _xml(text)


def _rule(parent: Element, x1: float, y1: float, x2: float, y2: float, weight: float = .55, **attrs: object) -> None:
    _node(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=_LINE, stroke_width=weight, **attrs)


def _frame(parent: Element, x: float, y: float, width: float, height: float, weight: float = .55, **attrs: object) -> None:
    _node(parent, "rect", x=x, y=y, width=width, height=height, stroke=_LINE, stroke_width=weight, fill="none", **attrs)


def _center(parent: Element, x: float, y: float, width: float, height: float, text: str, size: float = 10) -> None:
    if not text or height < 3.5:
        return
    text_units = sum(_character_width(char) for char in text)
    size = min(size, height * .73, max(5.0, (width - 4) / text_units))
    if text_units * size > width - 4:
        text = _wrap(text, width - 6, size)[0].rstrip() + "…"
    _text(parent, x + width / 2, y + height / 2 + size * .32, text, text_anchor="middle", font_size=size)


def _character_width(char: str) -> float:
    return 1.0 if east_asian_width(char) in {"F", "W"} else .57


def _wrap(text: str, width: float, size: float) -> list[str]:
    """Wrap Chinese and Latin text to the available cell width without external fonts."""
    capacity = width / size
    lines = []
    line = []
    length = 0.0
    for char in " ".join(text.split()):
        units = _character_width(char)
        if line and length + units > capacity:
            carry = []
            if char in _LINE_END_PUNCTUATION and len(line) > 1 and _character_width(line[-1]) + units <= capacity:
                carried = line.pop()
                carry.append(carried)
            lines.append("".join(line))
            line = carry
            length = sum(_character_width(part) for part in carry)
        line.append(char)
        length += units
    if line:
        lines.append("".join(line))
    return lines


def _pattern_for(rock: str | None) -> str:
    return next((key for key, label in _LEGEND if label in (rock or "")), "unknown")


def _add_patterns(defs: Element, paths: Mapping[str, tuple[str, ...]], used: set[str]) -> None:
    for key in sorted(used):
        tile = _node(defs, "g", id=f"rock-{key}")
        if key == "unknown":
            for point in (.25, .75):
                _node(tile, "circle", cx=point, cy=point, r=.027, fill=_MUTED)
            continue
        _node(tile, "path", d=clip_legend_paths(paths[key]), fill="none", stroke=_LINE, stroke_width=".027")


def _rock_fill(group: Element, key: str, x: float, y: float, width: float, height: float) -> None:
    if height <= 0:
        return
    size = min(16, height, width)
    cols = max(1, int(width / size)) if size >= 2 else 1
    rows = min(2000, max(1, int(height / size)))
    pitch_x, pitch_y = width / cols, height / rows
    for row in range(rows):
        for col in range(cols):
            left = x + (col + .5) * pitch_x - size / 2
            top = y + (row + .5) * pitch_y - size / 2
            _node(group, "use", **{"xlink:href": f"#rock-{key}", "transform": f"translate({left:.6f} {top:.6f}) scale({size:.6f})"})


def _width(columns: Sequence[tuple[str, int]]) -> int:
    return sum(width for _, width in columns)


def _column_x(columns: Sequence[tuple[str, int]], x: float, index: int) -> float:
    return x + _width(columns[:index])


def _cell_data(
    group: Element, columns: Sequence[tuple[str, int]], values: Sequence[object],
    x: float, top: float, height: float,
) -> None:
    for (_, width), value in zip(columns, values, strict=True):
        _center(group, x, top, width, height, _value(value) if value is not None else "")
        x += width


def _depth_y(depth: float) -> float:
    return _BODY_TOP + depth * _UNITS_PER_METRE


def _interval_group(group: Element, record: ColumnInterval, title: str) -> Element:
    item = _node(group, "g", data_row_id=record.row_id, data_from_depth=record.from_depth, data_to_depth=record.to_depth)
    _node(item, "title").text = _xml(f"{record.from_depth:.14g}–{record.to_depth:.14g} m | {title}")
    return item


def _row(group: Element, record: ColumnInterval, x: float, width: float, title: str) -> tuple[Element, float, float]:
    top = _depth_y(record.from_depth)
    height = (record.to_depth - record.from_depth) * _UNITS_PER_METRE
    item = _interval_group(group, record, title)
    _frame(item, x, top, width, height, .45)
    return item, top, height


def _section(
    svg: Element, x: float, columns: Sequence[tuple[str, int]], groups: Sequence[tuple[str, int]], bottom: float,
    section: str, lane: int = 0,
) -> None:
    width = _width(columns)
    header = _node(svg, "g", data_header=section, data_lane=lane)
    index = 0
    for title, count in groups:
        if not count:
            continue
        start = _column_x(columns, x, index)
        span = _width(columns[index:index + count])
        full = count == 1 and columns[index][0] == title
        header_height = _HEADER_HEIGHT if full else 25
        _frame(header, start, _HEADER_TOP, span, header_height)
        _center(header, start, _HEADER_TOP, span, header_height, title, 10.5)
        if not full:
            for column in range(index, index + count):
                label, col_width = columns[column]
                left = _column_x(columns, x, column)
                _frame(header, left, _HEADER_TOP + 25, col_width, _HEADER_HEIGHT - 25)
                _center(header, left, _HEADER_TOP + 25, col_width, _HEADER_HEIGHT - 25, label, 9.5)
        index += count
    for column in range(1, len(columns)):
        left = _column_x(columns, x, column)
        _rule(svg, left, _BODY_TOP, left, bottom, .38)
    _frame(svg, x, _BODY_TOP, width, bottom - _BODY_TOP, .65)


def _empty_track(group: Element, profile: BoreholeColumn, table: str, x: float, bottom: float) -> None:
    if bottom > _BODY_TOP + 18:
        missing = any(item.table == table and item.code == "missing_table" for item in profile.diagnostics)
        _text(group, x + 6, _BODY_TOP + 14, "缺少标准表" if missing else "无可绘记录", font_size=9, fill=_MUTED)


def _prepare_geology(records: Sequence[ColumnGeology]) -> dict[int, list[_GeologyText]]:
    tracks: dict[int, list[_GeologyText]] = {}
    width = _GEOLOGY_COLUMNS[_LAYER_FIELDS + 1][1] - 2 * _DESCRIPTION_PAD
    for record in records:
        title = f"{_value(record.layer_no)} · {_value(record.rock_name)}"
        description = f"{title}。{record.description}" if record.description else title
        lines = _wrap(description, width, _DESCRIPTION_FONT)
        tracks.setdefault(record.lane, []).append(_GeologyText(record, description, lines))
    return tracks


def _layer_connectors(
    section: Element, x: float, rock_x: float, text_x: float, boundaries: Sequence[tuple[float, float]],
) -> None:
    rock_right = rock_x + _ROCK_WIDTH
    for measured, displayed in dict.fromkeys(boundaries):
        _rule(section, x, displayed, rock_x, measured, .55, data_role="layer_boundary_connector", data_side="left")
        _rule(section, rock_right, measured, text_x, displayed, .55, data_role="layer_boundary_connector", data_side="right")


def _geology_rows(
    svg: Element, profile: BoreholeColumn, tracks: dict[int, list[_GeologyText]], start: float, bottom: float,
) -> float:
    width = _width(_GEOLOGY_COLUMNS)
    lanes = max(tracks, default=0) + 1
    groups = (("分层情况", _LAYER_FIELDS), *[(label, 1) for label, _ in _GEOLOGY_COLUMNS[_LAYER_FIELDS:]])
    section = _node(svg, "g", data_track="geology_interval")
    if not tracks:
        _empty_track(section, profile, "geology_interval", start, bottom)
    for lane in range(lanes):
        x = start + width * lane
        _section(svg, x, _GEOLOGY_COLUMNS, groups, bottom, "geology_interval", lane)
        leaders_x = _column_x(_GEOLOGY_COLUMNS, x, _LAYER_FIELDS)
        rock_x = leaders_x + _LEADER_GUTTER
        text_x = _column_x(_GEOLOGY_COLUMNS, x, _LAYER_FIELDS + 1)
        layers = tracks.get(lane, [])
        intervals = [(_depth_y(row.record.from_depth), _depth_y(row.record.to_depth), row.height) for row in layers]
        slots = fit_geology_rows(intervals, _BODY_TOP, bottom)
        boundaries = []
        for row, (top, end, _), (display_top, display_end) in zip(layers, intervals, slots, strict=True):
            record = row.record
            item = _interval_group(section, record, row.title)
            _frame(item, rock_x, top, _ROCK_WIDTH, end - top, .55, data_role="measured_lithology")
            _rock_fill(item, _pattern_for(record.rock_name), rock_x, top, _ROCK_WIDTH, end - top)
            display_height = display_end - display_top
            _frame(item, x, display_top, leaders_x - x, display_height, .45, data_role="layer_fields")
            values = (record.layer_no, record.to_depth, record.thickness, None, record.recovery)
            _cell_data(item, _GEOLOGY_COLUMNS[:_LAYER_FIELDS], values, x, display_top, display_height)
            description = _node(item, "g", data_role="geology_description")
            _frame(description, text_x, display_top, x + width - text_x, display_height, .45)
            for index, line in enumerate(row.lines):
                _text(description, text_x + _DESCRIPTION_PAD,
                      display_top + _DESCRIPTION_PAD + _DESCRIPTION_FONT + index * _DESCRIPTION_LINE, line, font_size=_DESCRIPTION_FONT)
            boundaries.extend(((top, display_top), (end, display_end)))
        _layer_connectors(section, leaders_x, rock_x, text_x, boundaries)

    return start + width * lanes


def _sample_rows(svg: Element, profile: BoreholeColumn, start: float, bottom: float) -> float:
    columns = (*_SAMPLE_COLUMNS, *((element, max(55, 7 * len(element))) for element in profile.elements))
    width = _width(columns)
    lanes = max((row.lane for row in profile.sample_assay), default=0) + 1
    groups = (("采样情况", len(_SAMPLE_COLUMNS)), ("分析结果", len(profile.elements)))
    for lane in range(lanes):
        _section(svg, start + width * lane, columns, groups, bottom, "sample_assay", lane)

    section = _node(svg, "g", data_track="sample_assay")
    if not profile.sample_assay:
        _empty_track(section, profile, "sample_assay", start, bottom)
    for record in profile.sample_assay:
        x = start + width * record.lane
        grades = " · ".join(f"{element} {_value(record.assays[element])}" for element in profile.elements)
        title = f"样品号 {_value(record.sample_no)} · 样长 {_value(record.sample_length, ' m')} · {grades}"
        item, top, height = _row(section, record, x, width, title)
        values = (
            record.sample_no, None, record.from_depth, record.to_depth, record.sample_length, record.core_length,
            record.recovery, *(record.assays[element] for element in profile.elements),
        )
        _cell_data(item, columns, values, x, top, height)
    return start + width * lanes


def _structure_rows(svg: Element, profile: BoreholeColumn, start: float, bottom: float) -> float:
    lanes = max((row.lane for row in profile.hole_structure), default=0) + 1
    for lane in range(lanes):
        left = start + _STRUCTURE_WIDTH * lane
        _section(svg, left, (("孔结构", _STRUCTURE_WIDTH),), (("孔结构", 1),), bottom, "hole_structure", lane)
    section = _node(svg, "g", data_track="hole_structure")
    if not profile.hole_structure:
        _empty_track(section, profile, "hole_structure", start, bottom)
    max_diameter = max((row.diameter for row in profile.hole_structure if row.diameter and row.diameter > 0), default=1)
    for record in profile.hole_structure:
        left = start + _STRUCTURE_WIDTH * record.lane
        title = f"{_value(record.type)} · 孔径 {_value(record.diameter, ' mm')} · {_value(record.remark)}"
        item, top, height = _row(section, record, left, _STRUCTURE_WIDTH, title)
        if record.diameter is not None and record.diameter > 0:
            breadth = 22 * record.diameter / max_diameter
            _frame(item, left + 18 - breadth / 2, top, breadth, height, .6)
        if record.type and height >= 34:
            _center(item, left + 32, top, _STRUCTURE_WIDTH - 32, height / 2, record.type)
            _center(item, left + 32, top + height / 2, _STRUCTURE_WIDTH - 32, height / 2, _value(record.diameter, " mm"))
        else:
            _center(item, left + 32, top, _STRUCTURE_WIDTH - 32, height, _value(record.diameter, " mm"))
    return start + _STRUCTURE_WIDTH * lanes


def _draw_header(svg: Element, profile: BoreholeColumn, width: float) -> None:
    collar = profile.collar
    header = _node(svg, "g", data_section="collar")
    _text(header, width / 2, 37, f"{collar.hole_id} 钻孔综合柱状图", text_anchor="middle", font_size=28)
    _text(header, width / 2, 62, f"比 例 尺    {_SCALE_LABEL}", text_anchor="middle", font_size=16)
    for i, line in enumerate((f"开孔日期    {_value(collar.open_date)}", f"终孔日期    {_value(collar.close_date)}",
                              f"终孔深度    {_value(collar.total_depth, ' m')}")):
        _text(header, 56, 80 + 23 * i, line, font_size=14)
    _text(header, width / 2, 91, f"勘探线号    {_value(collar.exploration_line)}", text_anchor="middle", font_size=14)
    _text(header, width / 2, 117, f"孔    号    {collar.hole_id}", text_anchor="middle", font_size=14)
    right = width - 290
    for i, line in enumerate((f"孔口坐标    X  {_value(collar.x)}", f"                 Y  {_value(collar.y)}",
                              f"                 Z  {_value(collar.z)}", f"钻孔倾角   {_value(collar.dip, '°')}",
                              f"钻孔方位   {_value(collar.azimuth, '°')}")):
        _text(header, right, 71 + 15 * i, line, font_size=12, style="white-space:pre")


def _ruler(svg: Element, depth: float, bottom: float) -> None:
    x = _MARGIN + _RULER_WIDTH
    _section(svg, _MARGIN, (("深度 (m)", _RULER_WIDTH),), (("深度 (m)", 1),), bottom, "depth_ruler")
    measured_bottom = _depth_y(depth)
    if measured_bottom - _BODY_TOP < 24:
        return
    power = 10 ** math.floor(math.log10(max(.25, depth / 32)))
    step = next((power * mantissa for mantissa in (1, 2, 5) if power * mantissa >= depth / 32), 10 * power)
    count = int(depth // step)
    ticks = [i * step for i in range(count + 1)]
    if not math.isclose(ticks[-1], depth, rel_tol=1e-12):
        ticks.append(depth)
    for value in ticks:
        y = _BODY_TOP + value * _UNITS_PER_METRE
        _rule(svg, x - 11, y, x, y, .8)
        baseline = min(measured_bottom - 3, max(_BODY_TOP + 10, y + 4))
        _text(svg, x - 15, baseline, _value(value), text_anchor="end", font_size=10)


def _footer_table(
    svg: Element, x: float, top: float, title: str, columns: Sequence[tuple[str, int]],
    rows: Sequence[Sequence[object]], name: str,
) -> float:
    group = _node(svg, "g", data_section=name)
    width = _width(columns)
    _text(group, x + width / 2, top, title, text_anchor="middle", font_size=14)
    lines = (tuple(header for header, _ in columns), *rows)
    for index, values in enumerate(lines):
        y = top + 9 + index * 20
        _frame(group, x, y, width, 20)
        _cell_data(group, columns, values, x, y, 20)
    for index in range(1, len(columns)):
        left = _column_x(columns, x, index)
        _rule(group, left, top + 9, left, top + 9 + 20 * len(lines), .42)
    return top + 9 + 20 * len(lines)


def _draw_footer(
    svg: Element, profile: BoreholeColumn, width: float, bottom: float,
    used: set[str],
) -> float:
    top = bottom + 37
    survey_columns = (("序号", 40), ("测段自 (m)", 79), ("测段至 (m)", 79), ("孔斜 (°)", 65), ("方位 (°)", 65))
    survey_rows = tuple((i, row.from_depth, row.to_depth, row.inclination, row.azimuth) for i, row in enumerate(profile.survey_record, 1))
    survey_end = _footer_table(svg, 48, top, "钻孔弯曲度测量结果表", survey_columns, survey_rows or (("资料缺失", None, None, None, None),), "survey_record")
    correction_end = _footer_table(
        svg, (width - 300) / 2, top, "孔深校正结果表",
        (("记录孔深 (m)", 92), ("校测孔深 (m)", 92), ("误差 (m)", 62), ("误差率 (%)", 62)),
        ((None, None, None, None), (None, None, None, None)), "depth_check",
    )
    title_end = _footer_table(
        svg, width - 338, top, "工程图签",
        (("项目", 70), ("填写内容", 226)),
        (("图名", "钻孔综合柱状图"), ("孔号", profile.collar.hole_id), ("比例尺", _SCALE_LABEL),
         ("图号", None), ("制图 / 审核", None), ("出图日期", None), ("资料来源", "钻孔标准表")), "title_block",
    )
    tail = max(survey_end, correction_end, title_end) + 26
    legends = dict(_LEGEND) | {"unknown": "未匹配图例"}
    x = _MARGIN
    for key, label in legends.items():
        if key in used:
            _frame(svg, x, tail - 11, 20, 13, .45)
            _rock_fill(svg, key, x, tail - 11, 20, 13)
            _text(svg, x + 25, tail, label, font_size=10)
            x += 100
    tail += 20
    _text(svg, _MARGIN, tail, "空栏表示来源资料未提供。分析结果按标准表原值展示。打印请选择原始大小。", font_size=10, fill=_MUTED)
    for diagnostic in profile.diagnostics:
        tail += 14
        detail = "、".join(diagnostic.fields) or (f"{diagnostic.count} 条" if diagnostic.count else "")
        track = TRACK_LABELS.get(diagnostic.table, diagnostic.table)
        _text(svg, _MARGIN, tail, f"{track} · {DIAGNOSTIC_LABELS[diagnostic.code]} {detail}".rstrip(), font_size=10, fill=_MUTED)
    return tail + 25


def render_svg(profile: BoreholeColumn, sources: dict, patterns: Mapping[str, tuple[str, ...]]) -> str:
    """Draw the independently measured tracks at 1:200 vertical scale."""
    geology = _prepare_geology(profile.geology_interval)
    description_height = max((sum(row.height for row in lane) for lane in geology.values()), default=0)
    bottom = max(_depth_y(profile.plot_depth), _BODY_TOP + description_height)
    if not math.isfinite(bottom):
        raise ValueError("孔深超出 SVG 可绘范围。")
    svg = Element("svg", {
        "xmlns": SVG_NS, "xmlns:xlink": _XLINK_NS, "role": "img",
        "font-family": "Songti SC, SimSun, Noto Serif CJK SC, serif", "fill": "#151515",
    })
    _node(svg, "title").text = _xml(f"{profile.collar.hole_id} 钻孔综合柱状图")
    metadata = dict(sources, drawing_layout={"style": "engineering_sheet", "depth_scale": _SCALE_LABEL, "mm_per_svg_unit": _UNIT_MM})
    _node(svg, "metadata").text = _xml(json.dumps(metadata, ensure_ascii=False, allow_nan=False))
    defs = _node(svg, "defs")
    used = {_pattern_for(row.rock_name) for row in profile.geology_interval}
    _add_patterns(defs, patterns, used)
    paper = _node(svg, "rect", fill="white")

    _ruler(svg, profile.plot_depth, bottom)
    x = _geology_rows(svg, profile, geology, _MARGIN + _RULER_WIDTH, bottom)
    x = _sample_rows(svg, profile, x, bottom)
    x = _structure_rows(svg, profile, x, bottom)
    _section(svg, x, (("简易水文", _HYDRO_WIDTH), ("备注", _REMARK_WIDTH)), (("简易水文", 1), ("备注", 1)), bottom, "hydrology_and_remarks")
    right = x + _HYDRO_WIDTH + _REMARK_WIDTH
    width = right + _MARGIN

    _frame(svg, _MARGIN, _HEADER_TOP, right - _MARGIN, bottom - _HEADER_TOP, .9)
    if profile.plot_depth > profile.collar.total_depth:
        y = _BODY_TOP + profile.collar.total_depth * _UNITS_PER_METRE
        _rule(svg, _MARGIN, y, right, y, .8, stroke_dasharray="5 3")
    _draw_header(svg, profile, width)
    height = _draw_footer(svg, profile, width, bottom, used)
    svg.attrib.update(width=f"{width * _UNIT_MM:.8g}mm", height=f"{height * _UNIT_MM:.12g}mm", viewBox=f"0 0 {width} {height:.14g}")
    paper.attrib.update(width=str(width), height=str(height))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(svg, encoding="unicode")
