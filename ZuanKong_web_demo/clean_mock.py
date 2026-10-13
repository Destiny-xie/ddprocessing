import re

with open('src/mock/drillData.ts', 'r', encoding='utf-8') as f:
    content = f.read()

# Remove extra alias fields from data objects
content = re.sub(r',\s*"孔深": [\d.]+', '', content)
content = re.sub(r',\s*"勘探线号": "[^"]*"', '', content)
content = re.sub(r',\s*"孔段起始": [\d.]+', '', content)
content = re.sub(r',\s*"孔段终止": [\d.]+', '', content)
content = re.sub(r',\s*"X轴夹角": [\d.]+', '', content)
content = re.sub(r',\s*"Z轴夹角": [\d.]+', '', content)
content = re.sub(r',\s*"code": "[^"]*"', '', content)
content = re.sub(r',\s*"depth": [\d.]+', '', content)
content = re.sub(r',\s*"x": [\d.]+', '', content)
content = re.sub(r',\s*"y": [\d.]+', '', content)
content = re.sub(r',\s*"z": [\d.]+', '', content)
content = re.sub(r',\s*"line": "[^"]*"', '', content)
content = re.sub(r',\s*"from": [\d.]+', '', content)
content = re.sub(r',\s*"to": [\d.]+', '', content)
content = re.sub(r',\s*"desc": "[^"]*"', '', content)
content = re.sub(r',\s*"Cu": [\d.]+', '', content)
content = re.sub(r',\s*"Pb": [\d.]+', '', content)
content = re.sub(r',\s*"Zn": [\d.]+', '', content)
content = re.sub(r',\s*"CaF2": [\d.]+', '', content)
content = re.sub(r',\s*"id": [\d.]+', '', content)

# Remove the 岩性描述 field from data objects
content = re.sub(r',\s*"岩性描述": "[^"]*"', '', content)

# Remove legacy aliases from interfaces
content = content.replace(
    '  // Legacy aliases used by Borehole3DView/ColumnChart\n  孔深: number;\n  勘探线号: string;\n}',
    '}'
)

content = content.replace(
    '  // Legacy aliases\n  孔段起始: number; 孔段终止: number; X轴夹角: number; Z轴夹角: number;\n}',
    '}'
)

content = content.replace(
    '  // Legacy element fields (not in real data, set to 0)\n  Cu: number;\n  Pb: number;\n  Zn: number;\n  CaF2: number;\n  id: number;\n  岩性描述: string;\n}',
    '}'
)

# Restore lithoByCode from function to Record
if 'function lithoByCode' in content:
    content = content.replace('const LITHO_BY_CODE: Record<string, LithologyDef>', 'export const lithoByCode: Record<string, LithologyDef>')
    content = content.replace('\n\nexport function lithoByCode(code: string): LithologyDef | undefined {\n  return LITHO_BY_CODE[code];\n}', '')

# Remove the self-import of fmt if present
content = content.replace('import { fmt } from "./drillData";\n\n', '')

with open('src/mock/drillData.ts', 'w', encoding='utf-8') as f:
    f.write(content)

print('Cleaned up all alias fields from drillData.ts')