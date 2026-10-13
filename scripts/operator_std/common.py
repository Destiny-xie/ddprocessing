"""共享基础设施：配置加载、operator 发现、结果模型、极简 YAML 读取。

为保证零第三方依赖（CI 早期即可运行），内置一个仅支持本仓库模板所用
子集的 YAML 解析器。若环境已安装 PyYAML，则优先使用它。
"""
from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field
from typing import Any

try:  # 优先使用 PyYAML
    import yaml as _yaml  # type: ignore

    def load_yaml(path: str) -> Any:
        with open(path, "r", encoding="utf-8") as fh:
            return _yaml.safe_load(fh)
except Exception:  # pragma: no cover - 回退到内置解析器
    _yaml = None

    def load_yaml(path: str) -> Any:
        with open(path, "r", encoding="utf-8") as fh:
            return _MiniYaml(fh.read()).parse()


# ---------------------------------------------------------------------------
# 结果模型
# ---------------------------------------------------------------------------
LEVELS = ("MUST", "MUST_NOT", "SHOULD", "SHOULD_NOT", "MAY")


@dataclass
class Finding:
    """一条检查发现。level 决定是否阻断。"""

    rule: str          # 规则 ID，如 OP-BND-003
    level: str         # MUST / MUST_NOT / SHOULD / SHOULD_NOT / MAY / HUMAN
    operator: str      # 相关 operator_id 或路径
    message: str       # 说明
    where: str = ""    # 文件或字段定位

    @property
    def blocking(self) -> bool:
        return self.level in ("MUST", "MUST_NOT")

    def format(self) -> str:
        loc = f" [{self.where}]" if self.where else ""
        return f"  {self.level:9} {self.rule:12} {self.operator}{loc}\n             {self.message}"


@dataclass
class CheckResult:
    name: str
    findings: list[Finding] = field(default_factory=list)
    human_review: list[str] = field(default_factory=list)  # OP-CI-002 待人工判定项

    def add(self, f: Finding) -> None:
        self.findings.append(f)

    def needs_human(self, note: str) -> None:
        self.human_review.append(note)

    @property
    def blocking(self) -> list[Finding]:
        return [f for f in self.findings if f.blocking]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if not f.blocking]

    @property
    def passed(self) -> bool:
        return not self.blocking


# ---------------------------------------------------------------------------
# 配置与发现
# ---------------------------------------------------------------------------
@dataclass
class Operator:
    """一个已发现的 operator 目录及其结构化事实。"""

    path: str
    operator_id: str
    spec: dict | None = None
    registry: dict | None = None
    boundary_card: dict | None = None
    change_records: list[dict] = field(default_factory=list)
    py_files: list[str] = field(default_factory=list)
    test_files: list[str] = field(default_factory=list)

    @property
    def visibility(self) -> str:
        gov = (self.registry or {}).get("governance", {})
        return gov.get("visibility", "private")

    @property
    def scope(self) -> str:
        gov = (self.registry or {}).get("governance", {})
        return gov.get("scope", "")

    @property
    def lifecycle(self) -> str:
        gov = (self.registry or {}).get("governance", {})
        return gov.get("lifecycle", "experimental")

    @property
    def risk_tier(self) -> str:
        gov = (self.registry or {}).get("governance", {})
        return gov.get("risk_tier", "standard")


class Config:
    def __init__(self, root: str, data: dict):
        self.root = root
        self.data = data
        self.layout = data.get("layout", {})
        self.operators_root = os.path.join(root, data.get("operators_root", "operators"))
        self.artifacts_dir = os.path.join(root, data.get("artifacts_dir", "artifacts"))
        self.scope_order = data.get("scope_order", [])
        self.forbidden_import_prefixes = tuple(data.get("forbidden_import_prefixes", []))
        self.forbidden_io_calls = tuple(data.get("forbidden_io_calls", []))

    @classmethod
    def load(cls, root: str, config_path: str | None = None) -> "Config":
        path = config_path or os.path.join(root, "scripts", "config.yaml")
        return cls(root, load_yaml(path) or {})


def find_operators(cfg: Config) -> list[Operator]:
    ops: list[Operator] = []
    base = cfg.operators_root
    if not os.path.isdir(base):
        return ops
    spec_name = cfg.layout.get("spec_file", "operator.spec.yaml")
    reg_name = cfg.layout.get("registry_file", "registry.record.yaml")
    card_name = cfg.layout.get("boundary_card_file", "boundary-card.yaml")
    tests_dir = cfg.layout.get("tests_dir", "tests")
    for name in sorted(os.listdir(base)):
        d = os.path.join(base, name)
        if not os.path.isdir(d):
            continue
        spec_path = os.path.join(d, spec_name)
        if not os.path.isfile(spec_path):
            continue  # 非 operator 目录
        spec = load_yaml(spec_path)
        oid = ((spec or {}).get("identity", {}) or {}).get("operator_id") or name
        op = Operator(path=d, operator_id=oid, spec=spec)
        reg_path = os.path.join(d, reg_name)
        if os.path.isfile(reg_path):
            op.registry = load_yaml(reg_path)
        card_path = os.path.join(d, card_name)
        if os.path.isfile(card_path):
            op.boundary_card = load_yaml(card_path)
        for cr in sorted(glob.glob(os.path.join(d, cfg.layout.get("change_record_glob", "changes/*.yaml")))):
            op.change_records.append(load_yaml(cr))
        op.py_files = [
            p for p in sorted(glob.glob(os.path.join(d, "*.py")))
            if not os.path.basename(p).startswith("test_")
        ]
        tdir = os.path.join(d, tests_dir)
        if os.path.isdir(tdir):
            op.test_files = sorted(glob.glob(os.path.join(tdir, "*.py")))
        ops.append(op)
    return ops


# ---------------------------------------------------------------------------
# 内置极简 YAML 解析器（仅支持本仓库模板子集：映射、列表、标量、行内 [] {}）
# 生产环境请安装 PyYAML；此实现仅为在无依赖环境下也能跑通检查。
# ---------------------------------------------------------------------------
class _MiniYaml:
    def __init__(self, text: str):
        self.lines: list[tuple[int, str]] = []
        for raw in text.splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            self.lines.append((indent, raw.strip()))
        self.i = 0

    def parse(self) -> Any:
        if not self.lines:
            return {}
        return self._parse_block(self.lines[0][0])

    def _parse_block(self, indent: int) -> Any:
        if self.i < len(self.lines) and self.lines[self.i][1].startswith("- "):
            return self._parse_list(indent)
        return self._parse_map(indent)

    def _parse_map(self, indent: int) -> dict:
        result: dict = {}
        while self.i < len(self.lines):
            ind, content = self.lines[self.i]
            if ind < indent:
                break
            if ind > indent or content.startswith("- "):
                break
            if ":" not in content:
                self.i += 1
                continue
            key, _, rest = content.partition(":")
            key = key.strip().strip('"').strip("'")
            rest = rest.strip()
            self.i += 1
            if rest:
                result[key] = self._scalar(rest)
            else:
                if self.i < len(self.lines) and self.lines[self.i][0] > indent:
                    result[key] = self._parse_block(self.lines[self.i][0])
                else:
                    result[key] = None
        return result

    def _parse_list(self, indent: int) -> list:
        result: list = []
        while self.i < len(self.lines):
            ind, content = self.lines[self.i]
            if ind != indent or not content.startswith("- "):
                break
            item = content[2:].strip()
            self.i += 1
            if ":" in item and not item.startswith(("[", "{", '"', "'")):
                # 列表项是一个内联的映射首字段
                sub: dict = {}
                key, _, rest = item.partition(":")
                sub[key.strip()] = self._scalar(rest.strip()) if rest.strip() else None
                while self.i < len(self.lines) and self.lines[self.i][0] > indent:
                    cind, ccontent = self.lines[self.i]
                    if ccontent.startswith("- "):
                        break
                    k2, _, r2 = ccontent.partition(":")
                    self.i += 1
                    if r2.strip():
                        sub[k2.strip()] = self._scalar(r2.strip())
                    elif self.i < len(self.lines) and self.lines[self.i][0] > cind:
                        sub[k2.strip()] = self._parse_block(self.lines[self.i][0])
                    else:
                        sub[k2.strip()] = None
                result.append(sub)
            else:
                result.append(self._scalar(item))
        return result

    @staticmethod
    def _scalar(tok: str) -> Any:
        tok = tok.strip()
        if tok in ("null", "~", ""):
            return None
        if tok in ("true", "True"):
            return True
        if tok in ("false", "False"):
            return False
        if tok.startswith("[") and tok.endswith("]"):
            inner = tok[1:-1].strip()
            if not inner:
                return []
            return [_MiniYaml._scalar(x) for x in inner.split(",")]
        if tok.startswith("{") and tok.endswith("}"):
            return {}
        if (tok.startswith('"') and tok.endswith('"')) or (tok.startswith("'") and tok.endswith("'")):
            return tok[1:-1]
        try:
            return int(tok)
        except ValueError:
            pass
        try:
            return float(tok)
        except ValueError:
            pass
        return tok
