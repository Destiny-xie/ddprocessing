"""Fix drillData.ts compatibility: add old field name aliases for all components"""
import re

DATA_PATH = r'D:\Pycharm\PythonProjects\DDProcessing\ZuanKong_web_demo\src\mock\drillData.ts'

with open(DATA_PATH, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Fix self-import: remove 'import { fmt } from "./drillData";'
content = content.replace('import { fmt } from "./drillData";\n\n', '')

# 2. Find the locationRows array and wrap each object with old field aliases
# Find the locationRows array start
loc_start = content.find('export const locationRows: HoleLocation[] = [')
loc_end = content.find(';\n\nexport interface MorphologyRow')
loc_array = content[loc_start:loc_end]

# We need to add old field aliases to each location row object
# Old: 孔深, 勘探线号  →  New: 总深度, 勘探线
# Add computed properties

# 3. Find morphologyRows array and add old field aliases
morph_start = content.find('export const morphologyRows: MorphologyRow[] = [')
morph_end = content.find(';\n\nexport interface BoreholeSummary')
morph_array = content[morph_start:morph_end]

# 4. Add old aliases to BoreholeSummary interface
# Replace BoreholeSummary interface to add old fields
old_borehole_summary = '''export interface BoreholeSummary {
  holeCode: string; totalDepth: number; sampleCount: number;
  avgAu: number; maxAu: number;
}'''

new_borehole_summary = '''export interface BoreholeSummary {
  holeCode: string; totalDepth: number; sampleCount: number;
  avgAu: number; maxAu: number;
  // Legacy aliases
  code: string; depth: number; x: number; y: number; z: number; line: string;
}'''

content = content.replace(old_borehole_summary, new_borehole_summary)

# 5. Replace the boreholeSummaries array to add old alias fields
# First find the array
bs_start = content.find('export const boreholeSummaries: BoreholeSummary[] = [')
bs_end = content.find(';\n\nexport interface ColumnSegment')
bs_array = content[bs_start:bs_end]

# Parse each object and add code=depth/x/y/z/line
def add_bs_aliases(match):
    obj = match.group(0)
    # Extract values
    holeCode = re.search(r'"holeCode": "([^"]+)"', obj).group(1)
    totalDepth = re.search(r'"totalDepth": ([\d.]+)', obj).group(1)
    avgAu = re.search(r'"avgAu": ([\d.]+)', obj).group(1)
    maxAu = re.search(r'"maxAu": ([\d.]+)', obj).group(1)
    sampleCount = re.search(r'"sampleCount": (\d+)', obj).group(1)

    # Find the corresponding hole location
    loc_match = re.search(r'"钻孔编号": "' + holeCode + r'"[^}]+"X坐标": ([\d.]+)[^}]+"Y坐标": ([\d.]+)[^}]+"Z坐标": ([\d.]+)[^}]+"勘探线": "([^"]*)"', content)
    x = loc_match.group(1) if loc_match else '0'
    y = loc_match.group(2) if loc_match else '0'
    z = loc_match.group(3) if loc_match else '0'
    line = loc_match.group(4) if loc_match else '0'

    # Add old fields before closing brace
    obj = obj.rstrip('}')
    obj += f',\n    "code": "{holeCode}", "depth": {totalDepth}, "x": {x}, "y": {y}, "z": {z}, "line": "{line}"\n  }}'
    return obj

bs_array_fixed = re.sub(r'\{[^}]+"maxAu": [\d.]+[^}]+?\}', add_bs_aliases, bs_array)
content = content.replace(bs_array, bs_array_fixed)

# 6. Fix ColumnSegment and ZK301_COLUMN
# Replace ColumnSegment interface to add old fields
old_column_seg = '''export interface ColumnSegment {
  id: number; fromDepth: number; toDepth: number; thickness: number;
  rockName: string; rockCode: string; Au: number;
}'''

new_column_seg = '''export interface ColumnSegment {
  id: number; fromDepth: number; toDepth: number; thickness: number;
  rockName: string; rockCode: string; Au: number;
  // Legacy aliases
  from: number; to: number; code: string; desc: string;
}'''

content = content.replace(old_column_seg, new_column_seg)

# Fix ZK301_COLUMN array - add old field aliases
zk_start = content.find('export const ZK301_COLUMN: ColumnSegment[] = [')
zk_end = content.find(';\n\nexport function lithologyAt')
zk_array = content[zk_start:zk_end]

def add_zk_aliases(match):
    obj = match.group(0)
    from_depth = re.search(r'"fromDepth": ([\d.]+)', obj).group(1)
    to_depth = re.search(r'"toDepth": ([\d.]+)', obj).group(1)
    rock_code = re.search(r'"rockCode": "([^"]+)"', obj).group(1)
    rock_name = re.search(r'"rockName": "([^"]+)"', obj).group(1)

    obj = obj.rstrip('}')
    obj += f',\n    "from": {from_depth}, "to": {to_depth}, "code": "{rock_code}", "desc": "{rock_name}"\n  }}'
    return obj

zk_array_fixed = re.sub(r'\{[^}]+\}', add_zk_aliases, zk_array)
content = content.replace(zk_array, zk_array_fixed)

# 7. Since we can't easily parse locationRows/morphologyRows arrays with regex
# (they're too large), let's instead modify the SamplingRow interface to add Cu/Pb/Zn/CaF2
# And modify the locationRows/morphologyRows data processing at the component level

# For SamplingRow, add missing fields
old_sampling = '''export interface SamplingRow {
  钻孔编号: string;
  岩性: string;
  孔段起始: number;
  孔段终止: number;
  样长: number;
  岩矿心长: number;
  Au: number;
}'''

new_sampling = '''export interface SamplingRow {
  钻孔编号: string;
  岩性: string;
  孔段起始: number;
  孔段终止: number;
  样长: number;
  岩矿心长: number;
  Au: number;
  // Legacy element fields (not in real data, set to 0)
  Cu: number;
  Pb: number;
  Zn: number;
  CaF2: number;
  id: number;
  岩性描述: string;
}'''

content = content.replace(old_sampling, new_sampling)

# Add the missing fields to each sampling row
sr_start = content.find('export const samplingRows: SamplingRow[] = [')
sr_end = content.find(';\n\nexport interface SurveyRow')
sr_array = content[sr_start:sr_end]

def add_sr_fields(match):
    obj = match.group(0)
    # Extract id
    au_val = re.search(r'"Au": ([\d.]+)', obj)
    au = au_val.group(1) if au_val else '0'
    litho = re.search(r'"岩性": "([^"]*)"', obj)
    litho_name = litho.group(1) if litho else ''

    obj = obj.rstrip('}')
    obj += f',\n    "Cu": 0, "Pb": 0, "Zn": 0, "CaF2": 0, "id": 0, "岩性描述": "{litho_name}"\n  }}'
    return obj

sr_array_fixed = re.sub(r'\{[^}]+"Au": [\d.]+[^}]+?\}', add_sr_fields, sr_array)
content = content.replace(sr_array, sr_array_fixed)

# 8. Fix the samplingRows export to also include the extra fields
# Also fix the locationRows to add old alias fields (孔深, 勘探线号)
loc_start = content.find('export const locationRows: HoleLocation[] = [')
loc_end = content.find(';\n\nexport interface MorphologyRow')
loc_array = content[loc_start:loc_end]

def add_loc_aliases(match):
    obj = match.group(0)
    depth = re.search(r'"总深度": ([\d.]+)', obj).group(1)
    line = re.search(r'"勘探线": "([^"]*)"', obj).group(1)

    obj = obj.rstrip('}')
    obj += f',\n    "孔深": {depth}, "勘探线号": "{line}"\n  }}'
    return obj

loc_array_fixed = re.sub(r'\{[^}]+"勘探线": "[^"]*"[^}]+?\}', add_loc_aliases, loc_array)
content = content.replace(loc_array, loc_array_fixed)

# 9. Fix morphologyRows to add old alias fields
morph_start = content.find('export const morphologyRows: MorphologyRow[] = [')
morph_end = content.find(';\n\nexport interface BoreholeSummary')
morph_array = content[morph_start:morph_end]

def add_morph_aliases(match):
    obj = match.group(0)
    hole_code = re.search(r'"钻孔编号": "([^"]+)"', obj).group(1)
    seg = re.search(r'"孔段": ([\d.]+)', obj).group(1)
    az = re.search(r'"方位角": ([\d.]+)', obj).group(1)
    incl = re.search(r'"倾角": ([\d.]+)', obj).group(1)

    prev_seg = 0
    if hasattr(add_morph_aliases, 'last_hole') and add_morph_aliases.last_hole == hole_code:
        prev_seg = add_morph_aliases.last_seg
    else:
        prev_seg = 0

    add_morph_aliases.last_hole = hole_code
    add_morph_aliases.last_seg = float(seg)

    obj = obj.rstrip('}')
    obj += f',\n    "孔段起始": {prev_seg}, "孔段终止": {seg}, "X轴夹角": {az}, "Z轴夹角": {incl}\n  }}'
    return obj

morph_array_fixed = re.sub(r'\{[^}]+"倾角": [\d.]+[^}]+?\}', add_morph_aliases, morph_array)
content = content.replace(morph_array, morph_array_fixed)

# 10. Change lithoByCode from Record to a function
# Find: export const lithoByCode: Record<string, LithologyDef> = {...}
# Replace with: export function lithoByCode(code: string): LithologyDef | undefined { return LITHO_BY_CODE[code]; }
# Keep the original record as LITHO_BY_CODE

lbc_start = content.find('export const lithoByCode: Record<string, LithologyDef> = ')
lbc_end = content.find(';\n\nexport const locationRows')
lbc_record = content[lbc_start:lbc_end]

# Replace with LITHO_BY_CODE constant + lithoByCode function
new_lbc = lbc_record.replace('export const lithoByCode: Record<string, LithologyDef>', 'const LITHO_BY_CODE: Record<string, LithologyDef>')
content = content.replace(lbc_record, new_lbc)

# Add function after the record
func_def = '''\n\nexport function lithoByCode(code: string): LithologyDef | undefined {
  return LITHO_BY_CODE[code];
}\n'''
content = content.replace('\n\nexport const locationRows', func_def + '\nexport const locationRows')

with open(DATA_PATH, 'w', encoding='utf-8') as f:
    f.write(content)

print('drillData.ts compatibility fixes applied!')
print('  - Removed self-import of fmt')
print('  - Added old field aliases to locationRows (孔深, 勘探线号)')
print('  - Added old field aliases to morphologyRows (孔段起始, 孔段终止, X轴夹角, Z轴夹角)')
print('  - Added Cu/Pb/Zn/CaF2/id/岩性描述 to SamplingRow')
print('  - Added old field aliases to BoreholeSummary')
print('  - Added old field aliases to ColumnSegment/ZK301_COLUMN')
print('  - Changed lithoByCode from Record to callable function')