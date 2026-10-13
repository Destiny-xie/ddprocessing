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

# 1. Extract hole location data
holes = []
for row in ws_location.iter_rows(min_row=2, values_only=True):
    if row[0] is None:
        continue
    hole_code = str(row[1]).strip() if row[1] else ''
    if not hole_code:
        continue
    holes.append({
        'id': int(row[0]),
        'holeCode': hole_code,
        'x': float(row[2]) if row[2] else 0,
        'y': float(row[3]) if row[3] else 0,
        'z': float(row[4]) if row[4] else 0,
        'totalDepth': float(row[5]) if row[5] else 0,
        'explorationLine': str(row[6]).strip() if row[6] else '',
    })
print(f'Location data: {len(holes)} holes')

# 2. Extract survey data
survey_rows = []
for row in ws_survey.iter_rows(min_row=2, values_only=True):
    if row[0] is None:
        continue
    hole_code = str(row[1]).strip() if row[1] else ''
    if not hole_code:
        continue
    survey_rows.append({
        'id': int(row[0]),
        'holeCode': hole_code,
        'range': float(row[2]) if row[2] else 0,
        'xAngle': int(row[3]) if row[3] else 0,
        'zAngle': int(row[4]) if row[4] else 0,
    })
print(f'Survey data: {len(survey_rows)} rows')

# 3. Extract sampling data
sampling_rows = []
for row in ws_sampling.iter_rows(min_row=2, values_only=True):
    if row[0] is None:
        continue
    hole_code = str(row[2]).strip() if row[2] else ''
    if not hole_code:
        continue
    au_raw = str(row[7]).strip() if row[7] is not None else ''
    if au_raw == '<0.10' or au_raw == '':
        au_val = 0.0
    else:
        try:
            au_val = float(au_raw)
        except:
            au_val = 0.0
    sampling_rows.append({
        'id': int(row[0]),
        'lithology': str(row[1]).strip() if row[1] else '',
        'holeCode': hole_code,
        'fromDepth': float(row[3]) if row[3] else 0,
        'toDepth': float(row[4]) if row[4] else 0,
        'sampleLength': float(row[5]) if row[5] else 0,
        'coreLength': float(row[6]) if row[6] else 0,
        'au': au_val,
    })
print(f'Sampling data: {len(sampling_rows)} rows')

# ============================================================
# 4. Generate drillData.ts
# ============================================================
hole_codes = [h['holeCode'] for h in holes]

# Build sampling data for JSON
sampling_json = []
for r in sampling_rows:
    sampling_json.append({
        '钻孔编号': r['holeCode'],
        '岩性': r['lithology'],
        '孔段起始': r['fromDepth'],
        '孔段终止': r['toDepth'],
        '样长': r['sampleLength'],
        '岩矿心长': r['coreLength'],
        'Au': r['au'],
    })

# Build survey data for JSON
survey_json = []
for r in survey_rows:
    survey_json.append({
        '钻孔编号': r['holeCode'],
        '孔段范围': r['range'],
        'X夹角': r['xAngle'],
        'Z夹角': r['zAngle'],
    })

# Build location data for JSON
loc_json = []
for h in holes:
    loc_json.append({
        '钻孔编号': h['holeCode'],
        'X坐标': h['x'],
        'Y坐标': h['y'],
        'Z坐标': h['z'],
        '总深度': h['totalDepth'],
        '勘探线': h['explorationLine'],
    })

with open(os.path.join(OUTPUT_DIR, 'drillData.ts'), 'w', encoding='utf-8') as f:
    f.write('// ============================================================\n')
    f.write('// 钻孔数据处理 · Mock 数据工厂\n')
    f.write('//   基于总表.xlsx 真实数据\n')
    f.write('// ============================================================\n\n')
    f.write('export const ELEMENTS = [\n')
    f.write('  { key: "Au", unit: "g/t", label: "金 Au", color: "#d97706" },\n')
    f.write('] as const;\n\n')
    f.write('export type ElementKey = (typeof ELEMENTS)[number]["key"];\n\n')
    f.write('export const HOLE_CODES: string[] = ' + json.dumps(hole_codes, ensure_ascii=False) + ';\n\n')
    f.write('export interface HoleLocation {\n')
    f.write('  钻孔编号: string;\n')
    f.write('  X坐标: number;\n')
    f.write('  Y坐标: number;\n')
    f.write('  Z坐标: number;\n')
    f.write('  总深度: number;\n')
    f.write('  勘探线: string;\n')
    f.write('}\n\n')
    f.write('export const holeLocations: HoleLocation[] = ' + json.dumps(loc_json, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export interface SamplingRow {\n')
    f.write('  钻孔编号: string;\n')
    f.write('  岩性: string;\n')
    f.write('  孔段起始: number;\n')
    f.write('  孔段终止: number;\n')
    f.write('  样长: number;\n')
    f.write('  岩矿心长: number;\n')
    f.write('  Au: number;\n')
    f.write('}\n\n')
    f.write('export const samplingRows: SamplingRow[] = ' + json.dumps(sampling_json, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export interface SurveyRow {\n')
    f.write('  钻孔编号: string;\n')
    f.write('  孔段范围: number;\n')
    f.write('  X夹角: number;\n')
    f.write('  Z夹角: number;\n')
    f.write('}\n\n')
    f.write('export const surveyRows: SurveyRow[] = ' + json.dumps(survey_json, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export function fmt(v: number, digits = 3) {\n')
    f.write('  return Number(v.toFixed(digits));\n')
    f.write('}\n')

print('Generated drillData.ts')

# ============================================================
# 5. Generate structuredData.ts
# ============================================================
hole_records = []
for i, h in enumerate(holes):
    hole_records.append({
        'id': h['id'],
        'holeCode': h['holeCode'],
        'x': round(h['x'], 3),
        'y': round(h['y'], 3),
        'z': round(h['z'], 3),
        'totalDepth': round(h['totalDepth'], 2),
        'explorationLine': f"L{h['explorationLine']}" if h['explorationLine'] else '',
        'openDate': '',
        'closeDate': '',
        'dip': 0,
        'azimuth': 0,
    })

survey_records = []
for i, r in enumerate(survey_rows):
    if i > 0:
        prev_range = survey_rows[i-1]['range']
    else:
        prev_range = 0
    from_depth = round(prev_range, 2)
    to_depth = round(r['range'], 2)
    if from_depth >= to_depth:
        from_depth = max(0, to_depth - 50)
    survey_records.append({
        'id': r['id'],
        'holeCode': r['holeCode'],
        'fromDepth': from_depth,
        'toDepth': to_depth,
        'inclination': r['zAngle'],
        'azimuth': r['xAngle'],
    })

geology_intervals = []
geo_id = 0
seen_intervals = set()
for r in sampling_rows:
    key = (r['holeCode'], r['fromDepth'], r['toDepth'])
    if key in seen_intervals:
        continue
    seen_intervals.add(key)
    geo_id += 1
    thickness = round(r['toDepth'] - r['fromDepth'], 2)
    if thickness <= 0:
        thickness = round(r['sampleLength'], 2)
    recovery = round(r['sampleLength'] / max(r['coreLength'], 0.01) * 100, 1) if r['coreLength'] > 0 else 0
    geology_intervals.append({
        'id': geo_id,
        'holeCode': r['holeCode'],
        'layerNo': geo_id,
        'fromDepth': r['fromDepth'],
        'toDepth': r['toDepth'],
        'thickness': thickness,
        'recovery': min(recovery, 100),
        'rockName': r['lithology'] if r['lithology'] else '未知',
        'description': '',
    })

sample_assays = []
for i, r in enumerate(sampling_rows):
    recovery = round(r['sampleLength'] / max(r['coreLength'], 0.01) * 100, 1) if r['coreLength'] > 0 else 0
    sample_assays.append({
        'id': r['id'],
        'holeCode': r['holeCode'],
        'sampleNo': f"S{r['id']:04d}",
        'fromDepth': r['fromDepth'],
        'toDepth': r['toDepth'],
        'sampleLength': r['sampleLength'],
        'coreLength': r['coreLength'],
        'recovery': min(recovery, 100),
        'rockName': r['lithology'] if r['lithology'] else '未知',
        'Au': r['au'],
    })

hole_structure_records = []
for i, h in enumerate(holes):
    hole_structure_records.append({
        'id': h['id'],
        'holeCode': h['holeCode'],
        'fromDepth': 0,
        'toDepth': round(h['totalDepth'], 2),
        'diameter': 75,
        'type': '单一直径',
        'remark': '',
    })

geological_events = []

total_depth = round(sum(h['totalDepth'] for h in holes), 2)

with open(os.path.join(OUTPUT_DIR, 'structuredData.ts'), 'w', encoding='utf-8') as f:
    f.write('// ============================================================\n')
    f.write('// 钻孔数据处理 · 逻辑对象数据模型\n')
    f.write('//   基于总表.xlsx 真实数据\n')
    f.write('// ============================================================\n\n')

    f.write('export interface HoleRecord {\n')
    f.write('  id: number; holeCode: string; x: number; y: number; z: number;\n')
    f.write('  totalDepth: number; explorationLine: string; openDate: string;\n')
    f.write('  closeDate: string; dip: number; azimuth: number;\n')
    f.write('}\n\n')

    f.write('export interface SurveyRecord {\n')
    f.write('  id: number; holeCode: string; fromDepth: number; toDepth: number;\n')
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
    f.write('  id: number; holeCode: string; fromDepth: number; toDepth: number;\n')
    f.write('  diameter: number; type: string; remark: string;\n')
    f.write('}\n\n')

    f.write('export interface GeologicalEvent {\n')
    f.write('  id: number; holeCode: string; depth: number;\n')
    f.write('  eventType: string; name: string; description: string;\n')
    f.write('}\n\n')

    f.write('export const ELEMENTS = [\n')
    f.write('  { key: "Au", unit: "g/t", label: "金 Au", color: "#d97706" },\n')
    f.write('] as const;\n\n')
    f.write('export type ElementKey = (typeof ELEMENTS)[number]["key"];\n\n')

    f.write('export const GLOBAL_STRUCTURED_STATS = {\n')
    f.write(f'  钻孔总数: {len(hole_records)},\n')
    f.write(f'  总进尺: {total_depth},\n')
    f.write(f'  地质分层数: {len(geology_intervals)},\n')
    f.write(f'  测斜记录数: {len(survey_records)},\n')
    f.write(f'  地质事件数: 0,\n')
    f.write('};\n\n')

    f.write('export const holeRecords: HoleRecord[] = ' + json.dumps(hole_records, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const surveyRecords: SurveyRecord[] = ' + json.dumps(survey_records, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const geologyIntervals: GeologyInterval[] = ' + json.dumps(geology_intervals, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const sampleAssays: SampleAssay[] = ' + json.dumps(sample_assays, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const holeStructureRecords: HoleStructure[] = ' + json.dumps(hole_structure_records, ensure_ascii=False, indent=2) + ';\n\n')
    f.write('export const geologicalEvents: GeologicalEvent[] = ' + json.dumps(geological_events, ensure_ascii=False, indent=2) + ';\n')

print('Generated structuredData.ts')

# ============================================================
# 6. Update qualityData.ts - keep the dynamic scanning logic
# ============================================================
# The existing qualityData.ts uses dynamic imports from structuredData.ts
# and runs QC checks at runtime. Since we replaced the data, it will auto-scan
# the new data. No changes needed.

# ============================================================
# 7. Update mineralData.ts - uses samplingRows
# ============================================================
# The existing mineralData.ts uses samplingRows from drillData.ts.
# With the new data, it will calculate based on real Au values.
# We need to update the reference to ZK8701 which is a real hole now.

# ============================================================
# 8. Update legacyStats.ts - uses samplingRows
# ============================================================
# Same as above.

print('\nDone! All mock files generated from real data.')
print(f'  - {len(holes)} holes')
print(f'  - {len(sampling_rows)} sampling rows')
print(f'  - {len(survey_rows)} survey rows')