import openpyxl
import json
import os

EXCEL_PATH = r'D:\data\找矿数据\钻孔数据\总表.xlsx'
OUTPUT_DIR = r'D:\Pycharm\PythonProjects\DDProcessing\ZuanKong_web_demo\src\mock'

wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
names = wb.sheetnames

ws_sampling = wb[names[0]]
ws_location = wb[names[1]]
ws_survey = wb[names[2]]
ws_lithology = wb[names[3]]

# Read all data
holes = []
for row in ws_location.iter_rows(min_row=2, values_only=True):
    if row[0] is None: continue
    code = str(row[1]).strip() if row[1] else ''
    if not code: continue
    holes.append({
        'code': code,
        'x': float(row[2]) if row[2] else 0,
        'y': float(row[3]) if row[3] else 0,
        'z': float(row[4]) if row[4] else 0,
        'depth': float(row[5]) if row[5] else 0,
        'line': str(row[6]).strip() if row[6] else '',
    })

survey_rows = []
for row in ws_survey.iter_rows(min_row=2, values_only=True):
    if row[0] is None: continue
    code = str(row[1]).strip() if row[1] else ''
    if not code: continue
    survey_rows.append({
        'code': code,
        'range': float(row[2]) if row[2] else 0,
        'xAngle': int(row[3]) if row[3] else 0,
        'zAngle': int(row[4]) if row[4] else 0,
    })

sampling_rows = []
for row in ws_sampling.iter_rows(min_row=2, values_only=True):
    if row[0] is None: continue
    code = str(row[2]).strip() if row[2] else ''
    if not code: continue
    au_raw = str(row[7]).strip() if row[7] is not None else ''
    if au_raw == '<0.10' or au_raw == '':
        au_val = 0.0
    else:
        try: au_val = float(au_raw)
        except: au_val = 0.0
    sampling_rows.append({
        'id': int(row[0]),
        'lithology': str(row[1]).strip() if row[1] else '',
        'code': code,
        'fromDepth': float(row[3]) if row[3] else 0,
        'toDepth': float(row[4]) if row[4] else 0,
        'sampleLength': float(row[5]) if row[5] else 0,
        'coreLength': float(row[6]) if row[6] else 0,
        'au': au_val,
    })

# Read lithology data
litho_data = []
for row in ws_lithology.iter_rows(min_row=2, values_only=True):
    if row[0] is None: continue
    litho_data.append({
        'name': str(row[1]).strip() if row[1] else '',
        'desc': str(row[2]).strip() if row[2] else '',
    })

# Build unique lithology names
litho_names = sorted(set(r['lithology'] for r in sampling_rows if r['lithology']))
colors = [
    "#d9c8a9","#b9c0b2","#a5a79c","#8f9bb3","#cdd3dd",
    "#d8a08a","#c98f6f","#e8e3d5","#9aa88f","#7f8b93",
    "#c7b8a5","#e5b76a","#9aa0a8","#c9d3a6","#d4a76a",
    "#b8c5d6","#a8c0a8","#d0b8a8","#90a8b8","#c0a898",
    "#b8b8c8","#a8d0d0","#d0c8a0","#88a0b0","#c0b0a0",
    "#a0b0a0","#d0a0a0","#a0a0c0","#b0a0c0","#c0a0b0",
]
patterns = ['dots','diag','mud','brick','dol','granite','gd','qz','dior','slate','rhy','alt','mag','ser']

# ============================================================
# Build drillData.ts with ALL field names components expect
# ============================================================
lines = []
lines.append('// ============================================================')
lines.append('// 钻孔数据处理 · Mock 数据工厂')
lines.append('//   基于总表.xlsx 真实数据')
lines.append('// ============================================================')
lines.append('')
lines.append('export const ELEMENTS = [')
lines.append('  { key: "Au", unit: "g/t", label: "金 Au", color: "#d97706" },')
lines.append('  { key: "Cu", unit: "%", label: "铜 Cu", color: "#b45309" },')
lines.append('  { key: "Pb", unit: "%", label: "铅 Pb", color: "#64748b" },')
lines.append('  { key: "Zn", unit: "%", label: "锌 Zn", color: "#2563eb" },')
lines.append('  { key: "CaF2", unit: "%", label: "萤石 CaF₂", color: "#7c3aed" },')
lines.append('] as const;')
lines.append('')
lines.append('export type ElementKey = (typeof ELEMENTS)[number]["key"];')
lines.append('export const PRIMARY_ELEMENTS: ElementKey[] = ["Au", "Cu", "Pb", "Zn"];')
lines.append('')
lines.append('export const HOLE_CODES: string[] = ' + json.dumps([h['code'] for h in holes], ensure_ascii=False) + ';')
lines.append('')

# LITHOLOGIES
lines.append('export interface LithologyDef {')
lines.append('  code: string; name: string; short: string; desc: string;')
lines.append('  color: string; pattern: string; ore?: boolean; alteration?: string;')
lines.append('}')
lines.append('')
litho_defs = []
for i, name in enumerate(litho_names):
    litho_defs.append({
        'code': f'L{i:03d}',
        'name': name,
        'short': name[:6] if len(name) > 6 else name,
        'desc': f'{name}（钻孔编录数据）',
        'color': colors[i % len(colors)],
        'pattern': patterns[i % len(patterns)],
        'ore': False,
        'alteration': '',
    })
lines.append('export const LITHOLOGIES: LithologyDef[] = ' + json.dumps(litho_defs, ensure_ascii=False, indent=2) + ';')
lines.append('')

# lithoByCode as Record
litho_by_code = {d['code']: d for d in litho_defs}
lines.append('export const lithoByCode: Record<string, LithologyDef> = ' + json.dumps(litho_by_code, ensure_ascii=False, indent=2) + ';')
lines.append('')

# HoleLocation interface
lines.append('export interface HoleLocation {')
lines.append('  id: number;')
lines.append('  钻孔编号: string;')
lines.append('  X坐标: number;')
lines.append('  Y坐标: number;')
lines.append('  Z坐标: number;')
lines.append('  孔深: number;')
lines.append('  勘探线号: string;')
lines.append('}')
lines.append('')

# locationRows
loc_rows = []
for i, h in enumerate(holes):
    loc_rows.append({
        'id': i + 1,
        '钻孔编号': h['code'],
        'X坐标': h['x'],
        'Y坐标': h['y'],
        'Z坐标': h['z'],
        '孔深': h['depth'],
        '勘探线号': h['line'],
    })
lines.append('export const locationRows: HoleLocation[] = ' + json.dumps(loc_rows, ensure_ascii=False, indent=2) + ';')
lines.append('')

# SamplingRow interface
lines.append('export interface SamplingRow {')
lines.append('  id: number;')
lines.append('  钻孔编号: string;')
lines.append('  岩性: string;')
lines.append('  孔段起始: number;')
lines.append('  孔段终止: number;')
lines.append('  样长: number;')
lines.append('  岩矿心长: number;')
lines.append('  Au: number;')
lines.append('  Cu: number;')
lines.append('  Pb: number;')
lines.append('  Zn: number;')
lines.append('  CaF2: number;')
lines.append('  岩性描述: string;')
lines.append('}')
lines.append('')

# samplingRows
sampling_json = []
for r in sampling_rows:
    sampling_json.append({
        'id': r['id'],
        '钻孔编号': r['code'],
        '岩性': r['lithology'],
        '孔段起始': r['fromDepth'],
        '孔段终止': r['toDepth'],
        '样长': r['sampleLength'],
        '岩矿心长': r['coreLength'],
        'Au': r['au'],
        'Cu': 0,
        'Pb': 0,
        'Zn': 0,
        'CaF2': 0,
        '岩性描述': r['lithology'],
    })
lines.append('export const samplingRows: SamplingRow[] = ' + json.dumps(sampling_json, ensure_ascii=False, indent=2) + ';')
lines.append('')

# MorphologyRow interface
lines.append('export interface MorphologyRow {')
lines.append('  id: number;')
lines.append('  钻孔编号: string;')
lines.append('  孔段起始: number;')
lines.append('  孔段终止: number;')
lines.append('  X轴夹角: number;')
lines.append('  Z轴夹角: number;')
lines.append('}')
lines.append('')

# morphologyRows
morph_json = []
for i, r in enumerate(survey_rows):
    prev_range = survey_rows[i-1]['range'] if i > 0 else 0
    morph_json.append({
        'id': r['code'],
        '钻孔编号': r['code'],
        '孔段起始': round(prev_range, 2),
        '孔段终止': round(r['range'], 2),
        'X轴夹角': r['xAngle'],
        'Z轴夹角': r['zAngle'],
    })
lines.append('export const morphologyRows: MorphologyRow[] = ' + json.dumps(morph_json, ensure_ascii=False, indent=2) + ';')
lines.append('')

# BoreholeSummary interface
lines.append('export interface BoreholeSummary {')
lines.append('  holeCode: string; totalDepth: number; sampleCount: number;')
lines.append('  avgAu: number; maxAu: number;')
lines.append('  code: string; depth: number; x: number; y: number; z: number; line: string;')
lines.append('}')
lines.append('')

# boreholeSummaries
bs_json = []
for h in holes:
    hs = [s for s in sampling_rows if s['code'] == h['code']]
    total = len(hs)
    max_au = max(s['au'] for s in hs) if hs else 0
    avg_au = sum(s['au'] for s in hs) / max(total, 1)
    bs_json.append({
        'holeCode': h['code'],
        'totalDepth': h['depth'],
        'sampleCount': total,
        'avgAu': round(avg_au, 3),
        'maxAu': round(max_au, 3),
        'code': h['code'],
        'depth': h['depth'],
        'x': h['x'],
        'y': h['y'],
        'z': h['z'],
        'line': h['line'],
    })
lines.append('export const boreholeSummaries: BoreholeSummary[] = ' + json.dumps(bs_json, ensure_ascii=False, indent=2) + ';')
lines.append('')

# ColumnSegment interface
lines.append('export interface ColumnSegment {')
lines.append('  id: number; fromDepth: number; toDepth: number; thickness: number;')
lines.append('  rockName: string; rockCode: string; Au: number;')
lines.append('  from: number; to: number; code: string; desc: string;')
lines.append('}')
lines.append('')

# ZK301_COLUMN (use ZK8701 as flagship)
zk8701 = [s for s in sampling_rows if s['code'] == 'ZK8701']
col_json = []
for s in zk8701:
    thickness = round(s['toDepth'] - s['fromDepth'], 2)
    if thickness <= 0: thickness = round(s['sampleLength'], 2)
    code = litho_defs[litho_names.index(s['lithology'])]['code'] if s['lithology'] in litho_names else 'L000'
    col_json.append({
        'id': s['id'],
        'fromDepth': s['fromDepth'],
        'toDepth': s['toDepth'],
        'thickness': thickness,
        'rockName': s['lithology'],
        'rockCode': code,
        'Au': s['au'],
        'from': s['fromDepth'],
        'to': s['toDepth'],
        'code': code,
        'desc': s['lithology'],
    })
lines.append('export const ZK301_COLUMN: ColumnSegment[] = ' + json.dumps(col_json, ensure_ascii=False, indent=2) + ';')
lines.append('')

# lithologyAt function
lines.append('export function lithologyAt(holeCode: string, depth: number): LithologyDef | undefined {')
lines.append('  const row = samplingRows.find(')
lines.append('    (r) => r.钻孔编号 === holeCode && r.孔段起始 <= depth && r.孔段终止 >= depth')
lines.append('  );')
lines.append('  if (!row) return undefined;')
lines.append('  const def = LITHOLOGIES.find((l) => l.name === row.岩性);')
lines.append('  return def;')
lines.append('}')
lines.append('')

# GLOBAL_STATS
total_holes = len(holes)
total_depth = sum(h['depth'] for h in holes)
total_samples = len(sampling_rows)
total_survey = len(survey_rows)
lines.append('export const GLOBAL_STATS = {')
lines.append(f'  钻孔总数: {total_holes},')
lines.append(f'  孔段总数: {total_survey},')
lines.append(f'  样品总数: {total_samples},')
lines.append(f'  总进尺: {round(total_depth, 2)},')
lines.append('};')
lines.append('')

# fmt function
lines.append('export function fmt(v: number, digits = 3) {')
lines.append('  return Number(v.toFixed(digits));')
lines.append('}')

# Write file
with open(os.path.join(OUTPUT_DIR, 'drillData.ts'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))

print(f'Generated drillData.ts with full compatibility')
print(f'  - {len(holes)} holes')
print(f'  - {len(sampling_rows)} sampling rows')
print(f'  - {len(survey_rows)} survey rows')
print(f'  - {len(litho_names)} lithology types')
print(f'  - ZK301_COLUMN: {len(col_json)} segments (ZK8701)')