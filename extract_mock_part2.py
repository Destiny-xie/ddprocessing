import openpyxl
import json
import os
import re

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
    hole_code = str(row[1]).strip() if row[1] else ''
    if not hole_code: continue
    holes.append({
        'code': hole_code,
        'x': float(row[2]) if row[2] else 0,
        'y': float(row[3]) if row[3] else 0,
        'z': float(row[4]) if row[4] else 0,
        'depth': float(row[5]) if row[5] else 0,
        'line': str(row[6]).strip() if row[6] else '',
    })

survey_rows = []
for row in ws_survey.iter_rows(min_row=2, values_only=True):
    if row[0] is None: continue
    hole_code = str(row[1]).strip() if row[1] else ''
    if not hole_code: continue
    survey_rows.append({
        'code': hole_code,
        'range': float(row[2]) if row[2] else 0,
        'xAngle': int(row[3]) if row[3] else 0,
        'zAngle': int(row[4]) if row[4] else 0,
    })

sampling_rows = []
for row in ws_sampling.iter_rows(min_row=2, values_only=True):
    if row[0] is None: continue
    hole_code = str(row[2]).strip() if row[2] else ''
    if not hole_code: continue
    au_raw = str(row[7]).strip() if row[7] is not None else ''
    if au_raw == '<0.10' or au_raw == '':
        au_val = 0.0
    else:
        try: au_val = float(au_raw)
        except: au_val = 0.0
    sampling_rows.append({
        'id': int(row[0]),
        'lithology': str(row[1]).strip() if row[1] else '',
        'code': hole_code,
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

# Build unique lithology names from sampling data
litho_names = sorted(set(r['lithology'] for r in sampling_rows if r['lithology']))

# Generate colors for lithology
colors = [
    "#d9c8a9", "#b9c0b2", "#a5a79c", "#8f9bb3", "#cdd3dd",
    "#d8a08a", "#c98f6f", "#e8e3d5", "#9aa88f", "#7f8b93",
    "#c7b8a5", "#e5b76a", "#9aa0a8", "#c9d3a6", "#d4a76a",
    "#b8c5d6", "#a8c0a8", "#d0b8a8", "#90a8b8", "#c0a898",
    "#b8b8c8", "#a8d0d0", "#d0c8a0", "#88a0b0", "#c0b0a0",
    "#a0b0a0", "#d0a0a0", "#a0a0c0", "#b0a0c0", "#c0a0b0",
]

# Generate LITHOLOGIES array
litho_defs = []
for i, name in enumerate(litho_names):
    litho_defs.append({
        'code': f'L{i:03d}',
        'name': name,
        'short': name[:6] if len(name) > 6 else name,
        'desc': f'{name}（钻孔编录数据）',
        'color': colors[i % len(colors)],
        'pattern': ['dots', 'diag', 'mud', 'brick', 'dol', 'granite', 'gd', 'qz', 'dior', 'slate', 'rhy', 'alt', 'mag', 'ser'][i % 14],
        'ore': False,
        'alteration': '',
    })

# Generate lithoByCode lookup
litho_by_code = {}
for d in litho_defs:
    litho_by_code[d['code']] = d

# Generate locationRows (same format as old)
location_rows = []
for h in holes:
    location_rows.append({
        '钻孔编号': h['code'],
        'X坐标': h['x'],
        'Y坐标': h['y'],
        'Z坐标': h['z'],
        '总深度': h['depth'],
        '勘探线': h['line'],
    })

# Generate morphologyRows from survey data
morphology_rows = []
for r in survey_rows:
    morphology_rows.append({
        '钻孔编号': r['code'],
        '孔段': r['range'],
        '方位角': r['xAngle'],
        '倾角': r['zAngle'],
    })

# Generate borehole summaries
borehole_summaries = []
for h in holes:
    hole_samples = [s for s in sampling_rows if s['code'] == h['code']]
    total_samples = len(hole_samples)
    max_au = max(s['au'] for s in hole_samples) if hole_samples else 0
    avg_au = sum(s['au'] for s in hole_samples) / max(total_samples, 1)
    borehole_summaries.append({
        'holeCode': h['code'],
        'totalDepth': h['depth'],
        'sampleCount': total_samples,
        'avgAu': round(avg_au, 3),
        'maxAu': round(max_au, 3),
    })

# Generate GLOBAL_STATS
total_holes = len(holes)
total_depth = sum(h['depth'] for h in holes)
total_samples = len(sampling_rows)
total_survey = len(survey_rows)

# Generate ZK301_COLUMN (use ZK8701 as the flagship borehole)
# Create column segments from sampling data
zk8701_samples = [s for s in sampling_rows if s['code'] == 'ZK8701']
column_segments = []
for i, s in enumerate(zk8701_samples):
    column_segments.append({
        'id': s['id'],
        'fromDepth': s['fromDepth'],
        'toDepth': s['toDepth'],
        'thickness': round(s['toDepth'] - s['fromDepth'], 2),
        'rockName': s['lithology'],
        'rockCode': litho_defs[litho_names.index(s['lithology'])]['code'] if s['lithology'] in litho_names else 'L000',
        'Au': s['au'],
    })

# ============================================================
# Now append missing exports to drillData.ts
# ============================================================
drill_data_path = os.path.join(OUTPUT_DIR, 'drillData.ts')

with open(drill_data_path, 'a', encoding='utf-8') as f:
    f.write('\n\n// ============================================================\n')
    f.write('// Compatibility exports for existing components\n')
    f.write('// ============================================================\n\n')

    # LITHOLOGIES
    f.write('export interface LithologyDef {\n')
    f.write('  code: string; name: string; short: string; desc: string;\n')
    f.write('  color: string; pattern: string; ore?: boolean; alteration?: string;\n')
    f.write('}\n\n')
    f.write('export const LITHOLOGIES: LithologyDef[] = ' + json.dumps(litho_defs, ensure_ascii=False, indent=2) + ';\n\n')

    # lithoByCode
    f.write('export const lithoByCode: Record<string, LithologyDef> = ' + json.dumps(litho_by_code, ensure_ascii=False, indent=2) + ';\n\n')

    # locationRows
    f.write('export const locationRows: HoleLocation[] = ' + json.dumps(location_rows, ensure_ascii=False, indent=2) + ';\n\n')

    # morphologyRows
    f.write('export interface MorphologyRow {\n')
    f.write('  钻孔编号: string; 孔段: number; 方位角: number; 倾角: number;\n')
    f.write('}\n\n')
    f.write('export const morphologyRows: MorphologyRow[] = ' + json.dumps(morphology_rows, ensure_ascii=False, indent=2) + ';\n\n')

    # boreholeSummaries
    f.write('export interface BoreholeSummary {\n')
    f.write('  holeCode: string; totalDepth: number; sampleCount: number;\n')
    f.write('  avgAu: number; maxAu: number;\n')
    f.write('}\n\n')
    f.write('export const boreholeSummaries: BoreholeSummary[] = ' + json.dumps(borehole_summaries, ensure_ascii=False, indent=2) + ';\n\n')

    # ColumnSegment
    f.write('export interface ColumnSegment {\n')
    f.write('  id: number; fromDepth: number; toDepth: number; thickness: number;\n')
    f.write('  rockName: string; rockCode: string; Au: number;\n')
    f.write('}\n\n')

    # ZK301_COLUMN
    f.write('export const ZK301_COLUMN: ColumnSegment[] = ' + json.dumps(column_segments, ensure_ascii=False, indent=2) + ';\n\n')

    # lithologyAt function
    f.write('export function lithologyAt(holeCode: string, depth: number): LithologyDef | undefined {\n')
    f.write('  const row = samplingRows.find(\n')
    f.write('    (r) => r.钻孔编号 === holeCode && r.孔段起始 <= depth && r.孔段终止 >= depth\n')
    f.write('  );\n')
    f.write('  if (!row) return undefined;\n')
    f.write('  const def = LITHOLOGIES.find((l) => l.name === row.岩性);\n')
    f.write('  return def;\n')
    f.write('}\n\n')

    # GLOBAL_STATS
    f.write('export const GLOBAL_STATS = {\n')
    f.write(f'  钻孔总数: {total_holes},\n')
    f.write(f'  孔段总数: {total_survey},\n')
    f.write(f'  样品总数: {total_samples},\n')
    f.write(f'  总进尺: {round(total_depth, 2)},\n')
    f.write('};\n')

print('Added compatibility exports to drillData.ts')
print(f'  - LITHOLOGIES: {len(litho_defs)} definitions')
print(f'  - locationRows: {len(location_rows)} rows')
print(f'  - morphologyRows: {len(morphology_rows)} rows')
print(f'  - boreholeSummaries: {len(borehole_summaries)} summaries')
print(f'  - ZK301_COLUMN: {len(column_segments)} segments (ZK8701)')
print(f'  - GLOBAL_STATS: {total_holes} holes, {total_samples} samples')