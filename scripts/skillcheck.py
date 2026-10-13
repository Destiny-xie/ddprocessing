#!/usr/bin/env python3
"""skillcheck - generate and verify Skill implementation facts and contract candidates."""
from __future__ import annotations

import argparse
import ast
import glob
import hashlib
import json
import re
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required") from exc

ROOT=Path(__file__).resolve().parents[1]
CONFIG_PATH=Path(__file__).with_name("skill-config.yaml")
LINK_RE=re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FRONT_RE=re.compile(r"\A---\s*\n(.*?)\n---\s*\n",re.S)


def load_yaml(p:Path)->Any: return yaml.safe_load(p.read_text(encoding="utf-8"))
def dump_yaml(x:Any)->str: return yaml.safe_dump(x,allow_unicode=True,sort_keys=False)
def cfg()->dict[str,Any]: return load_yaml(CONFIG_PATH) or {}
def sha(p:Path)->str: return hashlib.sha256(p.read_bytes()).hexdigest()

def parse_frontmatter(path:Path)->tuple[dict[str,Any],str]:
    text=path.read_text(encoding="utf-8"); m=FRONT_RE.search(text)
    if not m: return {},text
    data=yaml.safe_load(m.group(1)) or {}; return data,text[m.end():]

def discover(c:dict[str,Any])->list[dict[str,Any]]:
    base=ROOT/c.get("skills_root","examples/skills"); l=c.get("layout",{}); out=[]
    if not base.is_dir(): return out
    for d in sorted(x for x in base.iterdir() if x.is_dir()):
        sp=d/l.get("spec_file","skill.spec.yaml")
        if not sp.is_file(): continue
        spec=load_yaml(sp) or {}; rp=d/l.get("registry_file","registry.record.yaml"); ep=d/l.get("test_evidence_file","skill-test-evidence.yaml")
        out.append({'path':d,'id':spec.get('skill_id',d.name),'spec':spec,'registry':load_yaml(rp) if rp.is_file() else None,'evidence':load_yaml(ep) if ep.is_file() else None})
    return out

def script_facts(path:Path)->dict[str,Any]:
    imports=set(); calls=set()
    try: tree=ast.parse(path.read_text(encoding="utf-8"))
    except Exception: tree=None
    if tree:
        for n in ast.walk(tree):
            if isinstance(n,ast.Import): imports.update(a.name for a in n.names)
            elif isinstance(n,ast.ImportFrom) and n.module: imports.add(n.module)
            elif isinstance(n,ast.Call):
                if isinstance(n.func,ast.Name): calls.add(n.func.id)
                elif isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name): calls.add(n.func.value.id+'.'+n.func.attr)
    return {'path':str(path.relative_to(ROOT)),'sha256':sha(path),'imports':sorted(imports),'calls':sorted(calls)}

def capabilities(spec:dict[str,Any])->list[str]: return sorted(k for k,v in (spec.get('capabilities') or {}).items() if v is True)

def implementation_facts(c:dict[str,Any],s:dict[str,Any])->dict[str,Any]:
    l=c.get('layout',{}); d:Path=s['path']; ep=d/l.get('entrypoint_file','SKILL.md'); fm,body=parse_frontmatter(ep) if ep.is_file() else ({},'')
    refs=[p for p in sorted((d/l.get('references_dir','references')).rglob('*')) if p.is_file()] if (d/l.get('references_dir','references')).is_dir() else []
    scripts=[p for p in sorted((d/l.get('scripts_dir','scripts')).rglob('*')) if p.is_file()] if (d/l.get('scripts_dir','scripts')).is_dir() else []
    assets=[p for p in sorted((d/l.get('assets_dir','assets')).rglob('*')) if p.is_file()] if (d/l.get('assets_dir','assets')).is_dir() else []
    links=LINK_RE.findall(body)
    reg=s.get('registry') or {}
    return {'schema_version':1,'skill_id':s['id'],'version':reg.get('version'),'entrypoint':{'path':str(ep.relative_to(ROOT)) if ep.exists() else None,'name':fm.get('name'),'description':fm.get('description'),'lines':len(ep.read_text(encoding='utf-8').splitlines()) if ep.exists() else 0},'resources':{'references':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in refs],'scripts':[script_facts(p) for p in scripts if p.suffix=='.py'],'assets':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in assets]},'links':links,'derived_capabilities':capabilities(s['spec'])}

def snapshot(s:dict[str,Any],c:dict[str,Any])->dict[str,Any]:
    l=c.get('layout',{}); ep=s['path']/l.get('entrypoint_file','SKILL.md'); fm,_=parse_frontmatter(ep) if ep.is_file() else ({},''); reg=s.get('registry') or {}
    return {'schema_version':1,'skill_id':s['id'],'version':reg.get('version'),'skill_spec':s['spec'],'entrypoint_frontmatter':fm}

def manifest(c:dict[str,Any],skills:list[dict[str,Any]])->dict[str,Any]:
    items=[]
    for s in skills:
        r=s.get('registry') or {}; items.append({'skill_id':s['id'],'version':r.get('version'),'entrypoint_name':r.get('entrypoint_name'),'task_goal':s['spec'].get('task_goal'),'lifecycle':r.get('lifecycle','experimental'),'capabilities':capabilities(s['spec']),'path':str(s['path'].relative_to(ROOT))})
    return {'schema_version':1,'generated_by':'skillcheck','skills':items}

def write_gen(p:Path,x:Any)->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix=='.json': p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    else: p.write_text('# GENERATED by skillcheck; do not edit manually.\n'+dump_yaml(x),encoding='utf-8')

def generate(c:dict[str,Any])->list[Path]:
    ss=discover(c); a=ROOT/c.get('artifacts_dir','artifacts'); out=[]; mp=a/'skill_manifest.json'; write_gen(mp,manifest(c,ss)); out.append(mp)
    for s in ss:
        v=(s.get('registry') or {}).get('version','unversioned'); cp=a/'skill_contract_candidates'/f"{s['id']}@{v}.yaml"; fp=a/'skill_implementation_facts'/f"{s['id']}@{v}.yaml"; write_gen(cp,snapshot(s,c)); write_gen(fp,implementation_facts(c,s)); out += [cp,fp]
    return out

def read_gen(p:Path)->Any:
    if not p.is_file(): return None
    return json.loads(p.read_text(encoding='utf-8')) if p.suffix=='.json' else load_yaml(p)

def required(spec:dict[str,Any],reg:dict[str,Any]|None,matrix:dict[str,Any])->set[str]:
    out=set(matrix.get('baseline',{}).get('required_tests',[])); caps=spec.get('capabilities') or {}
    for k,v in caps.items():
        if v is True: out.update(matrix.get('capabilities',{}).get(k,[]))
    if (reg or {}).get('lifecycle') in set(matrix.get('caller_regression',{}).get('required_when',{}).get('lifecycle',[])): out.update(matrix.get('caller_regression',{}).get('required_tests',[]))
    return out

def check(c:dict[str,Any])->tuple[str,list[str],list[str]]:
    ss=discover(c); a=ROOT/c.get('artifacts_dir','artifacts'); l=c.get('layout',{}); matrix=load_yaml(ROOT/c.get('matrix_file','standards/skill/capability-test-matrix.yaml')) or {}; blocking=[]; cond=[]
    if read_gen(a/'skill_manifest.json')!=manifest(c,ss): blocking.append('SKILL-GOV-004: skill_manifest.json missing or stale; run skillcheck generate')
    forbid_imp=tuple(c.get('forbidden_script_import_prefixes',[])); forbid_calls=set(c.get('forbidden_script_calls',[]))
    for s in ss:
        d:Path=s['path']; spec=s['spec']; reg=s.get('registry'); ep=d/l.get('entrypoint_file','SKILL.md')
        if not reg: blocking.append(f"SKILL-GOV-003 {s['id']}: missing RegistryRecord"); continue
        if reg.get('skill_id')!=s['id']: blocking.append(f"SKILL-ID-001 {s['id']}: spec/registry skill_id mismatch")
        if not ep.is_file(): blocking.append(f"SKILL-TRG-001 {s['id']}: missing SKILL.md"); continue
        fm,body=parse_frontmatter(ep)
        if set(fm)!={'name','description'} or not fm.get('name') or not fm.get('description'): blocking.append(f"SKILL-TRG-001 {s['id']}: frontmatter must contain only name and description")
        if fm.get('name')!=reg.get('entrypoint_name'): blocking.append(f"SKILL-ID-001 {s['id']}: entrypoint name mismatch")
        target=(spec.get('context_policy') or {}).get('entrypoint_target_lines',500); lines=len(ep.read_text(encoding='utf-8').splitlines())
        if lines>target: cond.append(f"SKILL-CTX-003 {s['id']}: SKILL.md has {lines} lines, target {target}")
        declared=spec.get('resources') or {}
        for kind in ('references','scripts','assets'):
            for rel in declared.get(kind,[]):
                if not (d/rel).is_file(): blocking.append(f"SKILL-TST-003 {s['id']}: missing declared resource {rel}")
        for link in LINK_RE.findall(body):
            if '://' not in link and not link.startswith('#') and not (d/link).exists(): blocking.append(f"SKILL-TST-003 {s['id']}: broken SKILL.md link {link}")
        sdir=d/l.get('scripts_dir','scripts')
        if sdir.is_dir():
            for p in sdir.rglob('*.py'):
                f=script_facts(p)
                for imp in f['imports']:
                    if any(imp==x or imp.startswith(x+'.') for x in forbid_imp): blocking.append(f"SKILL-RES-003 {s['id']}: forbidden script import {imp}")
                for call in f['calls']:
                    if call in forbid_calls: blocking.append(f"SKILL-RES-003 {s['id']}: forbidden script call {call}")
        v=reg.get('version','unversioned')
        if read_gen(a/'skill_contract_candidates'/f"{s['id']}@{v}.yaml")!=snapshot(s,c): blocking.append(f"SKILL-GOV-004 {s['id']}: contract candidate missing or stale")
        if read_gen(a/'skill_implementation_facts'/f"{s['id']}@{v}.yaml")!=implementation_facts(c,s): blocking.append(f"SKILL-GOV-004 {s['id']}: ImplementationFacts missing or stale")
        evidence=s.get('evidence') or {}; idx={x.get('id'):x for x in evidence.get('tests',[]) if isinstance(x,dict)}; req=required(spec,reg,matrix); miss=sorted(req-set(idx))
        if miss: blocking.append(f"SKILL-TST-001 {s['id']}: missing test evidence {miss}")
        fail=sorted(x for x in req if x in idx and (idx[x].get('status')!='passed' or not idx[x].get('evidence')))
        if fail: blocking.append(f"SKILL-TST-001 {s['id']}: tests without passed evidence {fail}")
        if reg.get('lifecycle') in {'stable','deprecated'} and (reg.get('approval') or {}).get('status')!='approved': blocking.append(f"SKILL-LFC-001 {s['id']}: lifecycle requires human approval")
    result='FAIL' if blocking else ('PASS_WITH_CONDITIONS' if cond else 'PASS'); return result,blocking,cond

def promote(c:dict[str,Any],skill_id:str)->Path:
    ms=[x for x in discover(c) if x['id']==skill_id]
    if len(ms)!=1: raise ValueError('skill not found or ambiguous')
    s=ms[0]; reg=s.get('registry') or {}; ap=reg.get('approval') or {}
    if ap.get('status')!='approved': raise ValueError('snapshot promotion requires human-approved RegistryRecord')
    v=reg.get('version'); p=ROOT/c.get('artifacts_dir','artifacts')/'skill_contract_snapshots'/f"{skill_id}@{v}.yaml"
    if p.exists(): raise ValueError('approved snapshot already exists and is immutable')
    write_gen(p,snapshot(s,c)); return p

def main()->int:
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest='cmd',required=True); sub.add_parser('generate'); pc=sub.add_parser('check'); pc.add_argument('--json',action='store_true'); pp=sub.add_parser('promote-snapshot'); pp.add_argument('--skill',required=True); args=ap.parse_args(); c=cfg()
    if args.cmd=='generate':
        for p in generate(c): print(p.relative_to(ROOT))
        return 0
    if args.cmd=='check':
        r,b,w=check(c)
        if args.json: print(json.dumps({'result':r,'blocking':b,'conditions':w},ensure_ascii=False,indent=2))
        else:
            print('RESULT:',r)
            for x in b: print('BLOCKING:',x)
            for x in w: print('REVIEW:',x)
        return 1 if b else 0
    try: print(promote(c,args.skill).relative_to(ROOT)); return 0
    except ValueError as exc: print('BLOCKED:',exc); return 2

if __name__=='__main__': raise SystemExit(main())