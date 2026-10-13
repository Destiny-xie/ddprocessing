#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'FILE-MANIFEST.json'


def record(path: Path) -> dict:
    raw = path.read_bytes()
    try:
        lines = len(raw.decode('utf-8').splitlines())
    except UnicodeDecodeError:
        lines = None
    return {
        'path': path.relative_to(ROOT).as_posix(),
        'bytes': len(raw),
        'lines': lines,
        'sha256': hashlib.sha256(raw).hexdigest(),
    }


def main() -> int:
    files = []
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file() or path == OUT or '.git' in path.parts:
            continue
        if '__pycache__' in path.parts or '.pytest_cache' in path.parts or path.suffix == '.pyc':
            continue
        files.append(record(path))
    payload = {
        'package': 'deepmine-coding-agent-control-system-v1.2-candidate-20260817',
        'standard_version': '1.2',
        'file_count': len(files),
        'files': files,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'updated {OUT.name}: {len(files)} files')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
