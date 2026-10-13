#!/usr/bin/env python3
"""toolcheck - generate and verify Tool implementation facts and contract candidates."""
from __future__ import annotations

import argparse
import ast
import glob
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required") from exc

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = Path(__file__).with_name("tool-config.yaml")


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def dump_yaml(data: Any) -> str:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def config() -> dict[str, Any]:
    return load_yaml(CONFIG_PATH) or {}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ast_facts(path: Path) -> tuple[list[str], list[str], list[str]]:
    imports: set[str] = set()
    calls: set[str] = set()
    symbols: list[str] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except Exception:
        return [], [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.append(node.name)
        elif isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Name):
                calls.add(fn.id)
            elif isinstance(fn, ast.Attribute):
                parts=[]
                cur=fn
                while isinstance(cur, ast.Attribute):
                    parts.append(cur.attr); cur=cur.value
                if isinstance(cur, ast.Name):
                    parts.append(cur.id)
                    calls.add(".".join(reversed(parts)))
    return sorted(imports), sorted(calls), sorted(symbols)


def discover_tools(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    base = ROOT / cfg.get("tools_root", "examples/tools")
    layout = cfg.get("layout", {})
    out=[]
    if not base.is_dir():
        return out
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        sp=d/layout.get("spec_file","tool.spec.yaml")
        if not sp.is_file():
            continue
        spec=load_yaml(sp) or {}
        rp=d/layout.get("registry_file","registry.record.yaml")
        reg=load_yaml(rp) if rp.is_file() else None
        ep=d/layout.get("test_evidence_file","tool-test-evidence.yaml")
        evidence=load_yaml(ep) if ep.is_file() else None
        out.append({"path":d,"id":spec.get("tool_id",d.name),"spec":spec,"registry":reg,"evidence":evidence})
    return out


def active_capabilities(spec: dict[str, Any]) -> list[str]:
    caps=spec.get("capabilities",{}) or {}
    out=[]
    for k,v in caps.items():
        if k=="execution_mode":
            if v and v!="inline": out.append(f"execution_mode.{v}")
        elif v is True:
            out.append(k)
    return sorted(out)


def implementation_facts(cfg: dict[str, Any], tool: dict[str, Any]) -> dict[str, Any]:
    layout=cfg.get("layout",{})
    d:Path=tool["path"]
    classes={"core":layout.get("core_glob","core*.py"),"adapter":layout.get("adapter_glob","adapter*.py"),"binding":layout.get("binding_glob","binding*.py")}
    facts={}
    all_imports=set()
    for kind,pattern in classes.items():
        entries=[]
        for name in sorted(glob.glob(str(d/pattern))):
            p=Path(name); imports,calls,symbols=ast_facts(p); all_imports.update(imports)
            entries.append({"path":str(p.relative_to(ROOT)),"sha256":sha256(p),"imports":imports,"calls":calls,"symbols":symbols})
        facts[kind]=entries
    reg=tool.get("registry") or {}
    return {"schema_version":1,"tool_id":tool["id"],"version":reg.get("version"),"implementation":facts,"all_imports":sorted(all_imports),"derived_capabilities":active_capabilities(tool["spec"])}


def contract_snapshot(tool: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    layout=cfg.get("layout",{})
    d:Path=tool["path"]
    schema_path=d/layout.get("contract_schema_file","contract.schema.json")
    contract_schema=json.loads(schema_path.read_text(encoding="utf-8")) if schema_path.is_file() else None
    reg=tool.get("registry") or {}
    return {"schema_version":1,"tool_id":tool["id"],"version":reg.get("version"),"tool_spec":tool["spec"],"contract_schema":contract_schema,"exposure":reg.get("exposure",{})}


def build_manifest(cfg: dict[str, Any], tools: list[dict[str, Any]]) -> dict[str, Any]:
    items=[]
    for t in tools:
        reg=t.get("registry") or {}
        items.append({"tool_id":t["id"],"version":reg.get("version"),"business_goal":t["spec"].get("business_goal"),"lifecycle":reg.get("lifecycle","experimental"),"risk_tier":reg.get("risk_tier"),"capabilities":active_capabilities(t["spec"]),"path":str(t["path"].relative_to(ROOT))})
    return {"schema_version":1,"generated_by":"toolcheck","tools":items}


def write_generated(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.suffix==".json":
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    else:
        path.write_text("# GENERATED by toolcheck; do not edit manually.\n"+dump_yaml(data),encoding="utf-8")


def generate(cfg: dict[str, Any]) -> list[Path]:
    tools=discover_tools(cfg); art=ROOT/cfg.get("artifacts_dir","artifacts"); written=[]
    mp=art/"tool_manifest.json"; write_generated(mp,build_manifest(cfg,tools)); written.append(mp)
    for t in tools:
        ver=(t.get("registry") or {}).get("version","unversioned")
        cp=art/"tool_contract_candidates"/f"{t['id']}@{ver}.yaml"; write_generated(cp,contract_snapshot(t,cfg)); written.append(cp)
        fp=art/"tool_implementation_facts"/f"{t['id']}@{ver}.yaml"; write_generated(fp,implementation_facts(cfg,t)); written.append(fp)
    return written


def required_tests(spec: dict[str, Any], reg: dict[str, Any] | None, matrix: dict[str, Any]) -> set[str]:
    req=set(matrix.get("baseline",{}).get("required_tests",[])); caps=spec.get("capabilities",{}) or {}
    for k,v in caps.items():
        key=f"execution_mode.{v}" if k=="execution_mode" and v!="inline" else k
        if (k=="execution_mode" and v!="inline") or v is True:
            req.update((matrix.get("capabilities",{}).get(key) or {}).get("required_tests",[]))
    lifecycle=(reg or {}).get("lifecycle")
    if lifecycle in set(matrix.get("caller_regression",{}).get("required_when",{}).get("lifecycle",[])):
        req.update(matrix.get("caller_regression",{}).get("required_tests",[]))
    return req


def compare_file(path: Path, expected: Any) -> bool:
    if not path.is_file(): return False
    if path.suffix==".json": actual=json.loads(path.read_text(encoding="utf-8"))
    else: actual=load_yaml(path)
    return actual==expected


def check(cfg: dict[str, Any]) -> tuple[str,list[str],list[str]]:
    tools=discover_tools(cfg); blocking=[]; conditions=[]; layout=cfg.get("layout",{}); art=ROOT/cfg.get("artifacts_dir","artifacts")
    matrix=load_yaml(ROOT/cfg.get("matrix_file","standards/tool/capability-test-matrix.yaml")) or {}
    expected_manifest=build_manifest(cfg,tools)
    if not compare_file(art/"tool_manifest.json",expected_manifest): blocking.append("TOOL-GOV-004: tool_manifest.json missing or stale; run toolcheck generate")
    forbid_imp=tuple(cfg.get("forbidden_core_import_prefixes",[])); forbid_calls=set(cfg.get("forbidden_core_calls",[]))
    for t in tools:
        d:Path=t["path"]; reg=t.get("registry"); spec=t["spec"]
        if not reg: blocking.append(f"TOOL-GOV-003 {t['id']}: missing RegistryRecord"); continue
        if reg.get("tool_id")!=t["id"]: blocking.append(f"TOOL-ID-001 {t['id']}: spec/registry tool_id mismatch")
        schema=d/layout.get("contract_schema_file","contract.schema.json")
        if not schema.is_file(): blocking.append(f"TOOL-CTR-001 {t['id']}: missing contract schema")
        core_files=[Path(x) for x in glob.glob(str(d/layout.get("core_glob","core*.py")))]
        if not core_files: blocking.append(f"TOOL-ARCH-001 {t['id']}: no Core implementation")
        for p in core_files:
            imports,calls,_=ast_facts(p)
            for imp in imports:
                if any(imp==x or imp.startswith(x+".") for x in forbid_imp): blocking.append(f"TOOL-ARCH-002 {t['id']}: forbidden Core import {imp} in {p.name}")
            for call in calls:
                if call in forbid_calls: blocking.append(f"TOOL-ARCH-002 {t['id']}: forbidden Core call {call} in {p.name}")
        ver=reg.get("version","unversioned")
        if not compare_file(art/"tool_contract_candidates"/f"{t['id']}@{ver}.yaml",contract_snapshot(t,cfg)): blocking.append(f"TOOL-FACT-002 {t['id']}: contract candidate missing or stale")
        if not compare_file(art/"tool_implementation_facts"/f"{t['id']}@{ver}.yaml",implementation_facts(cfg,t)): blocking.append(f"TOOL-FACT-001 {t['id']}: ImplementationFacts missing or stale")
        evidence=t.get("evidence") or {}; indexed={x.get("id"):x for x in evidence.get("tests",[]) if isinstance(x,dict)}
        req=required_tests(spec,reg,matrix); missing=sorted(req-set(indexed))
        if missing: blocking.append(f"TOOL-TST-002 {t['id']}: missing test evidence {missing}")
        failed=sorted(x for x in req if x in indexed and (indexed[x].get("status")!="passed" or not indexed[x].get("evidence")))
        if failed: blocking.append(f"TOOL-TST-002 {t['id']}: tests without passed evidence {failed}")
        if reg.get("lifecycle") in {"stable","deprecated"} and (reg.get("approval") or {}).get("status")!="approved": blocking.append(f"TOOL-LFC-001 {t['id']}: lifecycle requires human approval")
        caps=set(active_capabilities(spec))
        if caps & {"external_io","mutating","security_sensitive","untrusted_external_content","retryable","streaming","execution_mode.long_running","execution_mode.durable_task"}:
            conditions.append(f"{t['id']}: Runtime integration evidence requires repository-specific enforcement")
    result="FAIL" if blocking else ("PASS_WITH_CONDITIONS" if conditions else "PASS")
    return result,blocking,conditions


def promote(cfg: dict[str, Any], tool_id: str) -> Path:
    matches=[x for x in discover_tools(cfg) if x["id"]==tool_id]
    if len(matches)!=1: raise ValueError("tool not found or ambiguous")
    t=matches[0]; reg=t.get("registry") or {}; approval=reg.get("approval") or {}
    if approval.get("status")!="approved": raise ValueError("snapshot promotion requires human-approved RegistryRecord")
    ver=reg.get("version"); target=ROOT/cfg.get("artifacts_dir","artifacts")/"tool_contract_snapshots"/f"{tool_id}@{ver}.yaml"
    if target.exists(): raise ValueError("approved snapshot already exists and is immutable")
    write_generated(target,contract_snapshot(t,cfg)); return target


def main() -> int:
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest="cmd",required=True)
    sub.add_parser("generate"); pc=sub.add_parser("check"); pc.add_argument("--json",action="store_true")
    p=sub.add_parser("promote-snapshot"); p.add_argument("--tool",required=True)
    args=parser.parse_args(); cfg=config()
    if args.cmd=="generate":
        for p in generate(cfg): print(p.relative_to(ROOT))
        return 0
    if args.cmd=="check":
        result,blocking,conditions=check(cfg)
        if args.json:
            print(json.dumps({"result":result,"blocking":blocking,"conditions":conditions},ensure_ascii=False,indent=2))
        else:
            print("RESULT:",result)
            for x in blocking: print("BLOCKING:",x)
            for x in conditions: print("REVIEW:",x)
        return 1 if blocking else 0
    try:
        print(promote(cfg,args.tool).relative_to(ROOT)); return 0
    except ValueError as exc:
        print("BLOCKED:",exc); return 2


if __name__=="__main__":
    raise SystemExit(main())