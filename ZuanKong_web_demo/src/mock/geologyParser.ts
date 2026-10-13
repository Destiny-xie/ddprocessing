// ============================================================
// 地质描述解析器 · 从长文本提取结构化信息
//   用于：地质定名审查、建议定名生成
//   提取：母岩(lithology)、蚀变(alteration)、矿化(mineralization)
//         构造改造(structure)、脉体(vein)、接触关系(contact)
//         产状(orientation)、子区间事件(sub-interval events)
// ============================================================

/** 解析结果 */
export interface GeologyParsedResult {
  /** 原始定名 */
  originalName: string;
  /** 母岩/原岩 */
  lithology: string[];
  /** 蚀变 */
  alteration: string[];
  /** 矿化 */
  mineralization: string[];
  /** 构造改造 */
  structure: string[];
  /** 脉体 */
  vein: string[];
  /** 接触关系 */
  contact: string[];
  /** 产状（轴心夹角等） */
  orientation: string[];
  /** 子区间事件 */
  subEvents: { depth: string; description: string }[];
  /** 建议定名 */
  suggestedName: string;
}

// 关键词库（可扩展，与词典联动）
const LITHO_KEYS = [
  "细砂", "粘土", "砾石", "砂砾", "流纹岩", "粗砂岩", "安山岩", "泥岩",
  "钙质泥岩", "角砾岩", "霏细斑岩", "石英岩", "闪长岩", "花岗岩",
  "粉砂岩", "板岩", "白云岩", "灰岩", "碎裂岩", "硅质岩", "泥质硅质岩",
  "长石岩屑砂岩", "砂岩", "英安岩", "砂质泥岩",
];

const ALTER_KEYS = [
  "绿泥石化", "硅化", "高岭土化", "绢云母化", "叶腊石化", "碳酸盐化",
  "绿帘石化", "蛇纹石化", "泥化", "褪色化", "绢英岩化", "菱锰矿化",
];

const MINE_KEYS = [
  "黄铁矿化", "毒砂", "褐铁矿化", "磁铁矿化", "黄铜矿", "方铅矿",
  "闪锌矿", "金矿化", "矿化", "黄铁矿", "金矿体",
];

const STRUC_KEYS = [
  "碎裂", "破碎", "片理化", "糜棱岩化", "角砾状", "碎裂岩化",
  "断层", "裂隙", "节理", "挤压", "揉皱", "断裂",
];

const VEIN_KEYS = [
  "石英脉", "方解石脉", "细脉", "网脉", "石英团块", "碳酸盐团块",
  "石英细脉", "方解石细脉",
];

const CONTACT_KEYS = [
  "整合接触", "断层接触", "侵入接触", "不整合",
];

/** 提取关键词 */
function extractKeywords(text: string, keys: string[]): string[] {
  const found = new Set<string>();
  for (const k of keys) {
    if (text.includes(k)) found.add(k);
  }
  const order: string[] = [];
  keys.forEach((k) => { if (found.has(k)) order.push(k); });
  return order;
}

/** 提取子区间事件（如 "116.25m 见宽约0.25m安山岩脉"） */
function extractSubEvents(text: string): { depth: string; description: string }[] {
  const events: { depth: string; description: string }[] = [];
  // 匹配 "XX.XXm" 或 "XX.XX~XX.XXm" 后跟描述的模式
  const pattern = /(\d{2,3}\.\d{2}~?\d{0,2}\.?\d{0,2}m)[^，。]*[。，]/g;
  let match;
  while ((match = pattern.exec(text)) !== null) {
    const full = match[0].trim();
    if (full.length > 5 && full.length < 80) {
      events.push({ depth: match[1], description: full });
    }
  }
  return events.slice(0, 8);
}

/** 提取产状信息 */
function extractOrientation(text: string): string[] {
  const results: string[] = [];
  const pat = /轴心夹角\s*(\d+)°/g;
  let m;
  while ((m = pat.exec(text)) !== null) {
    results.push(`轴心夹角${m[1]}°`);
  }
  return [...new Set(results)].slice(0, 3);
}

/** 生成建议定名 */
function generateSuggestedName(
  rockName: string,
  litho: string[],
  alter: string[],
  mine: string[],
  struc: string[]
): string {
  // 如果原始定名已包含"金矿体"，保持
  if (rockName.includes("金矿体") && !rockName.includes("化")) return rockName;

  const parts: string[] = [];

  // 构造改造
  if (struc.length > 0) {
    const topStruc = struc[0];
    if (topStruc.includes("碎裂")) parts.push("碎裂");
    else if (topStruc.includes("破碎")) parts.push("破碎");
    else if (topStruc.includes("角砾")) parts.push("角砾状");
    else if (topStruc.includes("糜棱")) parts.push("糜棱岩化");
  }

  // 母岩
  if (litho.length > 0) {
    const top = litho[0];
    if (top.includes("粘土") || top.includes("细砂")) parts.push("粘土质");
    else if (top.includes("砂砾")) parts.push("砂砾");
    else if (top.includes("角砾")) parts.push("角砾岩");
    else if (top.includes("流纹")) parts.push("流纹岩");
    else if (top.includes("安山")) parts.push("安山岩");
    else if (top.includes("霏细")) parts.push("霏细斑岩");
    else if (top.includes("石英") && !top.includes("脉")) parts.push("石英岩");
    else if (top.includes("闪长")) parts.push("闪长岩");
    else if (top.includes("花岗")) parts.push("花岗岩");
    else if (top.includes("粉砂")) parts.push("粉砂岩");
    else if (top.includes("钙质泥") || top.includes("泥岩")) parts.push("钙质泥岩");
    else if (top.includes("板岩")) parts.push("板岩");
    else if (top.includes("灰岩")) parts.push("灰岩");
    else if (top.includes("硅质岩")) parts.push("硅质岩");
    else if (top.includes("长石") || top.includes("砂岩")) parts.push("砂岩");
    else if (top.includes("碳质")) parts.push("碳质岩");
    else parts.push(top);
  } else {
    // 从原始定名中取第一个词
    const first = rockName.split(/[（(]/)[0];
    if (first) parts.push(first);
  }

  // 蚀变
  if (alter.length > 0) {
    const a = alter[0].replace("化", "");
    if (!parts.some((p) => p.includes(a))) parts.push(alter[0]);
  }

  // 矿化
  if (mine.length > 0) {
    const m = mine[0].includes("金矿") ? "(金矿化)" : "(矿化)";
    parts.push(m);
  }

  return parts.join("");
}

/** 主解析函数 */
export function parseGeologyDescription(
  rockName: string,
  description: string
): GeologyParsedResult {
  const litho = extractKeywords(description, LITHO_KEYS);
  const alter = extractKeywords(description, ALTER_KEYS);
  const mine = extractKeywords(description, MINE_KEYS);
  const struc = extractKeywords(description, STRUC_KEYS);
  const vein = extractKeywords(description, VEIN_KEYS);
  const contact = extractKeywords(description, CONTACT_KEYS);
  const orientation = extractOrientation(description);
  const subEvents = extractSubEvents(description);

  const suggestedName = generateSuggestedName(rockName, litho, alter, mine, struc);

  return {
    originalName: rockName,
    lithology: litho,
    alteration: alter,
    mineralization: mine,
    structure: struc,
    vein,
    contact,
    orientation,
    subEvents,
    suggestedName,
  };
}