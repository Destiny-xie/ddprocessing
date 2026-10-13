"""
阶段3 Step3.2 — 规则访问仓储

负责加载质控规则配置、矿化识别规则和默认参数。
第一版返回硬编码的默认值（与 operators 中的默认关键词对齐），
阶段8 将从 config/*.yaml 加载替换。
"""

from app.ddprocessing.schemas.mineralization import MineralizationRule, RuleMode


def load_quality_rules() -> list[dict]:
    """返回质控规则注册表。

    每条规则包含 rule_id, rule_name, module, risk_level, machine_fixable。
    后续将从 config/quality_rules.yaml 加载。
    """
    return [
        {
            "rule_id": "SAMPLE_LENGTH_001",
            "rule_name": "样长=终止深度-起始深度",
            "module": "sample_qc",
            "risk_level": "low",
            "machine_fixable": True,
            "tolerance_m": 0.01,
        },
        {
            "rule_id": "INTERVAL_CONTINUITY_001",
            "rule_name": "孔段连续性 gap/overlap/duplicate",
            "module": "sample_qc",
            "risk_level": "medium",
            "machine_fixable": False,
            "tolerance_m": 0.01,
        },
        {
            "rule_id": "CORE_LENGTH_001",
            "rule_name": "岩矿心长不得大于样长",
            "module": "sample_qc",
            "risk_level": "high",
            "machine_fixable": False,
            "tolerance_m": 0.01,
        },
        {
            "rule_id": "COLLAR_COORD_001",
            "rule_name": "孔位坐标量级/范围检查",
            "module": "collar_qc",
            "risk_level": "high",
            "machine_fixable": False,
        },
        {
            "rule_id": "SURVEY_XANGLE_001",
            "rule_name": "X轴夹角范围检查",
            "module": "survey_qc",
            "risk_level": "high",
            "machine_fixable": False,
        },
        {
            "rule_id": "LENGTH_CONSISTENCY_001",
            "rule_name": "三表孔长一致性检查",
            "module": "integrated_qc",
            "risk_level": "medium",
            "machine_fixable": False,
            "tolerance_m": 0.05,
        },
        {
            "rule_id": "MINERAL_AU_001",
            "rule_name": "Au阈值识别疑似矿化段",
            "module": "mineralization",
            "risk_level": "review",
            "machine_fixable": False,
        },
    ]


def load_default_params() -> dict:
    """返回全局默认参数。后续将从 config/default_params.yaml 加载。"""
    return {
        "quality": {
            "tolerance_m": 0.01,
            "coord_anomaly_factor": 10.0,
            "angle_min": 0,
            "angle_max": 180,
            "length_inconsistency_tolerance_m": 0.05,
        },
        "preprocessing": {
            "au_grade_fill_value": 0.001,
            "half_detection_limit": True,
        },
        "mineralization": {
            "conservative": {
                "au_threshold": 1.0,
                "waste_thickness_m": 1.0,
            },
            "liberal": {
                "au_threshold": 0.5,
                "waste_thickness_m": 2.0,
            },
        },
    }


def load_mineralization_rule(rule_id: str) -> MineralizationRule:
    """加载矿化识别规则。后续将从 config/rules/{rule_id}.yaml 加载。

    当前支持的 rule_id: conservative, liberal
    """
    params = load_default_params()["mineralization"]
    if rule_id == "conservative":
        p = params["conservative"]
        return MineralizationRule(
            rule_id="conservative",
            mode=RuleMode.conservative,
            au_threshold=p["au_threshold"],
            waste_thickness_m=p["waste_thickness_m"],
            required_lithology_keywords=["金矿化碎裂岩", "含金碎裂岩"],
            required_alteration_keywords=["黄铁矿化", "硅化"],
            description="高品位保守规则，严控连续性，夹石容忍度低（1m），适用于工业品位评估",
        )
    if rule_id == "liberal":
        p = params["liberal"]
        return MineralizationRule(
            rule_id="liberal",
            mode=RuleMode.liberal,
            au_threshold=p["au_threshold"],
            waste_thickness_m=p["waste_thickness_m"],
            required_lithology_keywords=[
                "金矿化碎裂岩",
                "碎裂蚀变泥岩",
                "硅化碎裂岩",
                "含炭硅质岩",
            ],
            required_alteration_keywords=[
                "黄铁矿化",
                "石英脉",
                "硅化",
                "褐铁矿化",
            ],
            description="低品位宽松规则，强调厚度连续性，夹石容忍度高（2m），适用于异常筛查",
        )
    raise ValueError(f"未知规则: {rule_id}，支持: conservative, liberal")


def load_user_rule(rule_path: str) -> MineralizationRule:
    """加载用户自定义规则 YAML/JSON。待阶段8 实现。"""
    raise NotImplementedError("用户自定义规则加载将在阶段8 实现（YAML 解析）")
