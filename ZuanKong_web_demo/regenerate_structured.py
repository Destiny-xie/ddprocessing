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

# Read all sampling data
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

# Read holes data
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

# Read survey data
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

# Build lithology description lookup
# Cols: ID, 岩性, 岩性描述, 细岩, 细岩&色岩, 地层号, 地层名称
litho_desc_map = {}
litho_stratum_map = {}  # name -> stratum_code
litho_stratum_name_map = {}  # name -> stratum_name
for row in ws_lithology.iter_rows(min_row=2, values_only=True):
    name = str(row[1]).strip() if row[1] else ''
    desc = str(row[2]).strip() if row[2] else ''
    fine_color = str(row[4]).strip() if row[4] else ''
    stratum = str(row[5]).strip() if row[5] else ''
    stratum_name = str(row[6]).strip() if row[6] else ''

    if name:
        full_desc = desc or fine_color or ''
        litho_desc_map[name] = full_desc
        litho_stratum_map[name] = stratum
        litho_stratum_name_map[name] = stratum_name

print(f'Lithology desc map: {len(litho_desc_map)} entries')

# ============================================================
# Build hole records
# ============================================================
hole_records = []
for i, h in enumerate(holes):
    hole_records.append({
        'id': h['code'],
        'holeCode': h['code'],
        'x': round(h['x'], 3),
        'y': round(h['y'], 3),
        'z': round(h['z'], 3),
        'totalDepth': round(h['depth'], 2),
        'explorationLine': f"L{h['line']}" if h['line'] else '',
        'openDate': '',
        'closeDate': '',
        'dip': 0,
        'azimuth': 0,
    })

# ============================================================
# Build survey records
# ============================================================
survey_records = []
for i, r in enumerate(survey_rows):
    prev_range = survey_rows[i-1]['range'] if i > 0 else 0
    from_depth = round(prev_range, 2)
    to_depth = round(r['range'], 2)
    if from_depth >= to_depth:
        from_depth = max(0, to_depth - 50)
    survey_records.append({
        'id': r['code'],
        'holeCode': r['code'],
        'fromDepth': from_depth,
        'toDepth': to_depth,
        'inclination': r['zAngle'],
        'azimuth': r['xAngle'],
    })

# ============================================================
# Build geology intervals with descriptions from lithology sheet
# ============================================================
geology_intervals = []
geo_id = 0
seen_intervals = set()

# Group sampling rows by hole, then iterate to build intervals
# For each hole, group consecutive samples with same lithology
hole_samples = {}
for r in sampling_rows:
    code = r['code']
    if code not in hole_samples:
        hole_samples[code] = []
    hole_samples[code].append(r)

# Sort each hole's samples by depth
for code in hole_samples:
    hole_samples[code].sort(key=lambda x: x['fromDepth'])

for code, samples in hole_samples.items():
    i = 0
    while i < len(samples):
        r = samples[i]
        # Find the end of this lithology group
        j = i
        while j < len(samples) and samples[j]['lithology'] == r['lithology']:
            j += 1

        geo_id += 1
        from_d = r['fromDepth']
        to_d = samples[j-1]['toDepth']
        thickness = round(to_d - from_d, 2)
        if thickness <= 0:
            thickness = round(sum(s['sampleLength'] for s in samples[i:j]), 2)

        # Get description from lithology lookup
        rock_name = r['lithology']
        description = litho_desc_map.get(rock_name, '')

        # Calculate recovery
        total_core = sum(s['coreLength'] for s in samples[i:j])
        total_sample = sum(s['sampleLength'] for s in samples[i:j])
        recovery = round(total_sample / max(total_core, 0.01) * 100, 1) if total_core > 0 else 0

        geology_intervals.append({
            'id': geo_id,
            'holeCode': code,
            'layerNo': geo_id,
            'fromDepth': from_d,
            'toDepth': to_d,
            'thickness': thickness,
            'recovery': min(recovery, 100),
            'rockName': rock_name,
            'description': description,
        })
        i = j

print(f'Geology intervals: {len(geology_intervals)}')

# ============================================================
# Build sample assays
# ============================================================
sample_assays = []
for i, r in enumerate(sampling_rows):
    recovery = round(r['sampleLength'] / max(r['coreLength'], 0.01) * 100, 1) if r['coreLength'] > 0 else 0
    sample_assays.append({
        'id': r['id'],
        'holeCode': r['code'],
        'sampleNo': f"S{r['id']:04d}",
        'fromDepth': r['fromDepth'],
        'toDepth': r['toDepth'],
        'sampleLength': r['sampleLength'],
        'coreLength': r['coreLength'],
        'recovery': min(recovery, 100),
        'rockName': r['lithology'],
        'Au': r['au'],
    })

# ============================================================
# Build hole structure (simple, one per hole)
# ============================================================
hole_structure_records = []
for i, h in enumerate(holes):
    hole_structure_records.append({
        'id': h['code'],
        'holeCode': h['code'],
        'fromDepth': 0,
        'toDepth': round(h['depth'], 2),
        'diameter': 75,
        'type': '单一直径',
        'remark': '',
    })

# ============================================================
# Build geological events from stratum boundaries
# ============================================================
# For each hole, when the stratum code changes between consecutive intervals,
# that's a geological event (stratum boundary)
geological_events = []
event_id = 0

# Build a stratum lookup from the geology intervals
# Since we have lithology -> stratum mapping, we can use that
for gi in geology_intervals:
    rock_name = gi['rockName']
    if rock_name in litho_stratum_map:
        gi['_stratum'] = litho_stratum_map[rock_name]
        gi['_stratum_name'] = litho_stratum_name_map.get(rock_name, '')
    else:
        gi['_stratum'] = ''
        gi['_stratum_name'] = ''

# Now group by hole and find stratum transitions
hole_intervals = {}
for gi in geology_intervals:
    code = gi['holeCode']
    if code not in hole_intervals:
        hole_intervals[code] = []
    hole_intervals[code].append(gi)

for code, intervals in hole_intervals.items():
    intervals.sort(key=lambda x: x['fromDepth'])
    prev_stratum = ''
    for gi in intervals:
        if gi['_stratum'] and gi['_stratum'] != prev_stratum:
            if prev_stratum:  # Skip the first one (no transition)
                event_id += 1
                geological_events.append({
                    'id': event_id,
                    'holeCode': code,
                    'depth': gi['fromDepth'],
                    'eventType': '地层界线',
                    'name': f"{gi['_stratum_name']}（{gi['_stratum']}）",
                    'description': f"在 {gi['fromDepth']}m 处进入地层 {gi['_stratum_name']}（{gi['_stratum']}），岩性为 {gi['rockName']}",
                })
        prev_stratum = gi['_stratum']

print(f'Geological events: {len(geological_events)}')

# ============================================================
# Write structuredData.ts
# ============================================================
total_depth = round(sum(h['depth'] for h in holes), 2)

with open(os.path.join(OUTPUT_DIR, 'structuredData.ts'), 'w', encoding='utf-8') as f:
    f.write('// ============================================================\n')
    f.write('// 钻孔数据处理 · 逻辑对象数据模型\n')
    f.write('//   基于总表.xlsx 真实数据\n')
    f.write('// ============================================================\n\n')

    f.write('export interface HoleRecord {\n')
    f.write('  id: number | string; holeCode: string; x: number; y: number; z: number;\n')
    f.write('  totalDepth: number; explorationLine: string; openDate: string;\n')
    f.write('  closeDate: string; dip: number; azimuth: number;\n')
    f.write('}\n\n')

    f.write('export interface SurveyRecord {\n')
    f.write('  id: number | string; holeCode: string; fromDepth: number; toDepth: number;\n')
    f.write('  inclination: number; azimuth: number;\n')
    f.write('}\n\n')

    f.write('export interface GeologyInterval {\n')
    f.write('  id: number; holeCode: string; layerNo: number;\n')
    f.write('  fromDepth: number; toDepth: number; thickness: number;\n')
    f.write('  recovery: number; rockName: string; description: string;\n')
    f.write('}\n\n')

    f.write('export interface SampleAssay {\n')
    f.write('  id: number; holeCode: string; sampleNo: string;\n')
    f.write('  fromDepth: number; toDepth: number; sampleLength: number;\n')
    f.write('  coreLength: number; recovery: number; rockName: string; Au: number;\n')
    f.write('}\n\n')

    f.write('export interface HoleStructure {\n')
    f.write('  id: number | string; holeCode: string; fromDepth: number; toDepth: number;\n')
    f.write('  diameter: number; type: string; remark: string;\n')
    f.write('}\n\n')

    f.write('export interface GeologicalEvent {\n')
    f.write('  id: number; holeCode: string; depth: number;\n')
    f.write('  eventType: string; name: string; description: string;\n')
    f.write('}\n\n')

    f.write('export const ELEMENTS = [\n')
    f.write('  { key: "Au", unit: "g/t", label: "金 Au", color: "#d97706" },\n')
    f.write('  { key: "Cu", unit: "%", label: "铜 Cu", color: "#b45309" },\n')
    f.write('  { key: "Pb", unit: "%", label: "铅 Pb", color: "#64748b" },\n')
    f.write('  { key: "Zn", unit: "%", label: "锌 Zn", color: "#2563eb" },\n')
    f.write('  { key: "CaF2", unit: "%", label: "萤石 CaF₂", color: "#7c3aed" },\n')
    f.write('] as const;\n\n')
    f.write('export type ElementKey = (typeof ELEMENTS)[number]["key"];\n\n')

    f.write('export const GLOBAL_STRUCTURED_STATS = {\n')
    f.write(f'  钻孔总数: {len(hole_records)},\n')
    f.write(f'  总进尺: {total_depth},\n')
    f.write(f'  地质分层数: {len(geology_intervals)},\n')
    f.write(f'  测斜记录数: {len(survey_records)},\n')
    f.write(f'  地质事件数: {len(geological_events)},\n')
    f.write('};\n\n')

    f.write('export const holeRecords: HoleRecord[] = ' + json.dumps(hole_records, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const surveyRecords: SurveyRecord[] = ' + json.dumps(survey_records, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const geologyIntervals: GeologyInterval[] = ' + json.dumps(geology_intervals, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const sampleAssays: SampleAssay[] = ' + json.dumps(sample_assays, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const holeStructureRecords: HoleStructure[] = ' + json.dumps(hole_structure_records, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const geologicalEvents: GeologicalEvent[] = ' + json.dumps(geological_events, ensure_ascii=False, indent=2) + ';\n')

print('\nDone!')
print(f'  - Hole records: {len(hole_records)}')
print(f'  - Survey records: {len(survey_records)}')
print(f'  - Geology intervals: {len(geology_intervals)} (with descriptions)')
print(f'  - Sample assays: {len(sample_assays)}')
print(f'  - Hole structures: {len(hole_structure_records)}')
print(f'  - Geological events: {len(geological_events)}')