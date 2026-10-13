#!/usr/bin/env python3
"""opcheck — Operator standard integrated checker/generator."""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from operator_std import checks as C  # noqa: E402
from operator_std.common import Config, find_operators  # noqa: E402
from operator_std.generate import generate_all, promote_snapshot  # noqa: E402


def _select(stage: str):
    if stage == "1":
        keep = C.STAGE_1
    elif stage == "2":
        keep = C.STAGE_1 | C.STAGE_2
    else:
        keep = C.STAGE_1 | C.STAGE_2 | C.STAGE_3
    return [(n, fn, rules) for (n, fn, rules) in C.ALL_CHECKS if n in keep]


def cmd_check(args) -> int:
    cfg = Config.load(ROOT, os.path.join(HERE, "operator-config.yaml"))
    ops = find_operators(cfg)
    if args.operator:
        ops = [o for o in ops if o.operator_id == args.operator]
    results = [(rules, fn(cfg, ops)) for name, fn, rules in _select(args.stage)]
    total_blocking = sum(len(res.blocking) for _, res in results)
    total_human = sum(len(res.human_review) for _, res in results)
    final_result = "FAIL" if total_blocking else ("PASS_WITH_CONDITIONS" if total_human else "PASS")
    if args.json:
        payload = {
            "result": final_result,
            "operators_scanned": [o.operator_id for o in ops],
            "checks": [{
                "check": res.name,
                "blocking": [f.__dict__ for f in res.blocking],
                "warnings": [f.__dict__ for f in res.warnings],
                "human_review": res.human_review,
            } for _, res in results],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _print_report(ops, results, final_result)
    return 1 if total_blocking else 0


def _print_report(ops, results, final_result: str) -> None:
    print(f"扫描到 {len(ops)} 个 operator: {', '.join(o.operator_id for o in ops) or '(none)'}\n")
    total_block = total_warn = total_human = 0
    for rules, res in results:
        icon = "FAIL" if res.blocking else ("WARN" if (res.warnings or res.human_review) else "PASS")
        print(f"[{icon}] {res.name}  ({rules})")
        for f in res.blocking:
            print(f.format())
        for f in res.warnings:
            print(f.format())
        for h in res.human_review:
            print(f"  HUMAN     -            {h}")
        total_block += len(res.blocking); total_warn += len(res.warnings); total_human += len(res.human_review)
    print("\n" + "-" * 60)
    print(f"阻断(MUST) {total_block} | 警告(SHOULD/MAY) {total_warn} | 待人工审查 {total_human}")
    print(f"结论: {final_result}")


def cmd_generate(args) -> int:
    cfg = Config.load(ROOT, os.path.join(HERE, "operator-config.yaml"))
    written = generate_all(cfg)
    print("已生成候选事实（请勿手工编辑，OP-GOV-004）:")
    for w in written:
        print("  " + os.path.relpath(w, ROOT))
    return 0


def cmd_promote(args) -> int:
    cfg = Config.load(ROOT, os.path.join(HERE, "operator-config.yaml"))
    try:
        path = promote_snapshot(cfg, args.operator)
    except ValueError as exc:
        print(f"PROMOTE BLOCKED: {exc}")
        return 1
    print("已创建不可覆盖的批准契约基线:")
    print("  " + os.path.relpath(path, ROOT))
    return 0


def cmd_list(args) -> int:
    for name, _, rules in C.ALL_CHECKS:
        stage = "1" if name in C.STAGE_1 else ("2" if name in C.STAGE_2 else "3")
        print(f"[stage {stage}] {name:38} {rules}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="opcheck", description="Operator 标准检查与生成工具")
    sub = p.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("check")
    pc.add_argument("--stage", default="all", choices=["1", "2", "3", "all"])
    pc.add_argument("--operator", default=None)
    pc.add_argument("--json", action="store_true")
    pc.set_defaults(func=cmd_check)
    pg = sub.add_parser("generate")
    pg.set_defaults(func=cmd_generate)
    pp = sub.add_parser("promote-snapshot")
    pp.add_argument("--operator", required=True)
    pp.set_defaults(func=cmd_promote)
    pl = sub.add_parser("list")
    pl.set_defaults(func=cmd_list)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
