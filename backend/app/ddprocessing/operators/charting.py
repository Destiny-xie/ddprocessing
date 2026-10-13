"""A8 图表算子 — 3D 瀑布图、岩性分布矩阵。

生成 ECharts option dict 或自包含 HTML 文件。"""

import json

import pandas as pd

_ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5.6.0/dist/echarts.min.js"
_ECHARTS_GL_CDN = "https://cdn.jsdelivr.net/npm/echarts-gl@2.0.9/dist/echarts-gl.min.js"


def build_depth_lithology_matrix(
    df: pd.DataFrame,
    depth_bin_size: float = 10.0,
    depth_col: str = "from_depth",
    lith_col: str = "lithology",
) -> dict:
    """构建 深度分箱 × 岩性 × 频数 矩阵。

    Args:
        df: 已预处理的 DataFrame。
        depth_bin_size: 深度分箱步长(m)。
        depth_col: 深度列名。
        lith_col: 岩性列名。

    Returns:
        {
            "depth_bins": ["0-10m", "10-20m", ...],
            "lithologies": ["金矿化碎裂岩", "变质粉砂质泥岩", ...],
            "frequencies": [[5, 3, 0, ...], [2, 8, 1, ...], ...],
              # frequencies[lith_idx][depth_bin_idx] = count
        }
    """
    df = df.copy()
    df["depth"] = pd.to_numeric(df[depth_col], errors="coerce")
    df = df.dropna(subset=["depth", lith_col])

    if df.empty:
        return {"depth_bins": [], "lithologies": [], "frequencies": []}

    # 分箱
    max_depth = df["depth"].max()
    bins = list(range(0, int(max_depth) + int(depth_bin_size), int(depth_bin_size)))
    if len(bins) < 2:
        bins = [0, int(depth_bin_size)]

    labels = [f"{bins[i]}-{bins[i + 1]}m" for i in range(len(bins) - 1)]
    df["depth_bin"] = pd.cut(df["depth"], bins=bins, labels=labels, right=False)

    # 交叉表
    cross = pd.crosstab(df[lith_col], df["depth_bin"])
    # 按频数降序排列岩性（Top 岩性靠前）
    cross = cross.loc[cross.sum(axis=1).sort_values(ascending=False).index]

    depth_bins = list(cross.columns)
    lithologies = list(cross.index)
    frequencies = cross.values.tolist()  # list of lists

    return {
        "depth_bins": depth_bins,
        "lithologies": lithologies,
        "frequencies": frequencies,
    }


def build_echarts_waterfall_option(matrix: dict) -> dict:
    """根据深度-岩性频数矩阵，生成 ECharts bar3D option。

    X 轴 = 深度分箱，Y 轴 = 岩性，Z 轴 = 频数。

    Args:
        matrix: build_depth_lithology_matrix 的返回。

    Returns:
        ECharts option dict，可直接赋给 ChartObject.echarts_option。
    """
    depth_bins = matrix["depth_bins"]
    lithologies = matrix["lithologies"]
    frequencies = matrix["frequencies"]

    if not depth_bins or not lithologies:
        return {
            "title": {"text": "钻孔岩性-深度 3D 分布", "subtext": "无数据"},
            "xAxis3D": {},
            "yAxis3D": {},
            "zAxis3D": {},
            "series": [{"type": "bar3D", "data": []}],
        }

    # 构建 data: [[x_idx, y_idx, value], ...]
    data = []
    max_freq = 0
    for y_idx, row in enumerate(frequencies):
        for x_idx, val in enumerate(row):
            if val > 0:
                data.append([x_idx, y_idx, int(val)])
                if val > max_freq:
                    max_freq = val

    _axis_text_color = "#b0b0b0"
    _axis_name_color = "#d0d0d0"

    return {
        "title": {
            "text": "钻孔岩性-深度 3D 分布",
            "subtext": f"{len(depth_bins)} 个深度段 × {len(lithologies)} 种岩性",
            "textStyle": {"color": "#e0e0e0"},
            "subtextStyle": {"color": "#b0b0b0"},
        },
        "tooltip": {},
        "xAxis3D": {
            "name": "深度",
            "type": "category",
            "data": depth_bins,
            "axisLabel": {"rotate": 45, "color": _axis_text_color},
            "nameTextStyle": {"color": _axis_name_color},
        },
        "yAxis3D": {
            "name": "岩性",
            "type": "category",
            "data": lithologies,
            "axisLabel": {"rotate": 30, "color": _axis_text_color},
            "nameTextStyle": {"color": _axis_name_color},
        },
        "zAxis3D": {
            "name": "频数",
            "type": "value",
            "max": max_freq + 1 if max_freq > 0 else 10,
            "axisLabel": {"color": _axis_text_color},
            "nameTextStyle": {"color": _axis_name_color},
        },
        "grid3D": {
            "viewControl": {"autoRotate": True},
            "boxWidth": min(100, len(depth_bins) * 12),
            "boxDepth": min(100, len(lithologies) * 12),
        },
        "visualMap": {
            "max": max_freq if max_freq > 0 else 1,
            "inRange": {"color": ["#313695", "#4575b4", "#74add1", "#abd9e9", "#fdae61", "#f46d43", "#d73027", "#a50026"]},
        },
        "series": [
            {
                "type": "bar3D",
                "data": data,
                "shading": "lambert",
                "barSize": 0.8,
                "emphasis": {
                    "label": {"fontSize": 12},
                    "itemStyle": {"color": "#FFD700"},
                },
            }
        ],
    }


def build_echarts_html(option: dict, title: str = "图表", use_gl: bool = False) -> str:
    """将 ECharts option 嵌入自包含 HTML，前端可在 iframe 中直接展示。

    Args:
        option: ECharts option dict（与 ChartObject.echarts_option 格式一致）。
        title: HTML 页面标题。
        use_gl: 是否加载 echarts-gl（bar3D/surface 等 3D 图表需要）。

    Returns:
        完整 HTML 字符串。
    """
    option_json = json.dumps(option, ensure_ascii=False)
    gl_import = f'<script src="{_ECHARTS_GL_CDN}"></script>' if use_gl else ""

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<script src="{_ECHARTS_CDN}"></script>
{gl_import}
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ background: #1a1a2e; display: flex; justify-content: center; align-items: center; min-height: 100vh; }}
  #chart {{ width: 95vw; height: 95vh; }}
</style>
</head>
<body>
<div id="chart"></div>
<script>
  var chart = echarts.init(document.getElementById('chart'), null, {{ renderer: 'canvas' }});
  chart.setOption({option_json});
  window.addEventListener('resize', function() {{ chart.resize(); }});
</script>
</body>
</html>"""
