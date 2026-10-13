// ============================================================
// 术语词典 · 地质定名审查用
//   分类：母岩/lithology / 蚀变/alteration / 矿化/mineralization
//         构造/structure / 脉体/vein / 接触/contact / 其他
// ============================================================

export interface DictEntry {
  id: string;
  raw: string;
  standard: string;
  category: string;
  hit: number;
  source: "人工预置" | "自动演进";
}

export const DICTIONARY: DictEntry[] = [
  // ---- 母岩 / 原岩 ----
  { id: "d1", raw: "残坡积", standard: "残坡积层", category: "母岩", hit: 42, source: "人工预置" },
  { id: "d2", raw: "砂砾", standard: "砂砾岩", category: "母岩", hit: 87, source: "人工预置" },
  { id: "d3", raw: "流纹岩", standard: "斑状流纹岩", category: "母岩", hit: 35, source: "人工预置" },
  { id: "d4", raw: "霏细斑岩", standard: "霏细斑岩", category: "母岩", hit: 28, source: "人工预置" },
  { id: "d5", raw: "钙质泥岩", standard: "钙质泥岩", category: "母岩", hit: 54, source: "人工预置" },
  { id: "d6", raw: "长石岩屑砂岩", standard: "长石岩屑砂岩", category: "母岩", hit: 19, source: "人工预置" },
  { id: "d7", raw: "角砾岩", standard: "构造角砾岩", category: "母岩", hit: 31, source: "人工预置" },
  { id: "d8", raw: "闪长岩", standard: "闪长岩", category: "母岩", hit: 12, source: "人工预置" },
  { id: "d9", raw: "花岗岩", standard: "花岗岩", category: "母岩", hit: 26, source: "人工预置" },
  { id: "d10", raw: "粉砂岩", standard: "粉砂岩", category: "母岩", hit: 18, source: "自动演进" },
  { id: "d11", raw: "板岩", standard: "板岩", category: "母岩", hit: 14, source: "自动演进" },
  { id: "d12", raw: "硅质岩", standard: "硅质岩", category: "母岩", hit: 9, source: "自动演进" },
  { id: "d13", raw: "石英岩", standard: "石英岩", category: "母岩", hit: 7, source: "自动演进" },
  { id: "d14", raw: "泥岩", standard: "泥岩", category: "母岩", hit: 22, source: "人工预置" },
  { id: "d15", raw: "灰岩", standard: "灰岩", category: "母岩", hit: 16, source: "人工预置" },

  // ---- 蚀变 ----
  { id: "d20", raw: "绿泥石化", standard: "绿泥石化", category: "蚀变", hit: 63, source: "人工预置" },
  { id: "d21", raw: "硅化", standard: "硅化", category: "蚀变", hit: 71, source: "人工预置" },
  { id: "d22", raw: "高岭土化", standard: "高岭土化", category: "蚀变", hit: 34, source: "人工预置" },
  { id: "d23", raw: "绢云母化", standard: "绢云母化", category: "蚀变", hit: 45, source: "人工预置" },
  { id: "d24", raw: "碳酸盐化", standard: "碳酸盐化", category: "蚀变", hit: 29, source: "人工预置" },
  { id: "d25", raw: "叶腊石化", standard: "叶腊石化", category: "蚀变", hit: 11, source: "自动演进" },
  { id: "d26", raw: "绿帘石化", standard: "绿帘石化", category: "蚀变", hit: 8, source: "自动演进" },
  { id: "d27", raw: "矽卡岩化", standard: "矽卡岩化", category: "蚀变", hit: 12, source: "自动演进" },
  { id: "d28", raw: "褐铁矿化", standard: "褐铁矿化", category: "蚀变", hit: 27, source: "人工预置" },
  { id: "d29", raw: "绢英岩化", standard: "绢英岩化", category: "蚀变", hit: 6, source: "自动演进" },
  { id: "d30", raw: "菱锰矿化", standard: "菱锰矿化", category: "蚀变", hit: 4, source: "自动演进" },

  // ---- 矿化 ----
  { id: "d31", raw: "黄铁矿化", standard: "黄铁矿化", category: "矿化", hit: 92, source: "人工预置" },
  { id: "d32", raw: "毒砂", standard: "毒砂", category: "矿化", hit: 38, source: "人工预置" },
  { id: "d33", raw: "磁铁矿化", standard: "磁铁矿化", category: "矿化", hit: 19, source: "自动演进" },
  { id: "d34", raw: "黄铜矿", standard: "黄铜矿化", category: "矿化", hit: 7, source: "自动演进" },
  { id: "d35", raw: "方铅矿", standard: "方铅矿化", category: "矿化", hit: 5, source: "自动演进" },
  { id: "d36", raw: "闪锌矿", standard: "闪锌矿化", category: "矿化", hit: 4, source: "自动演进" },
  { id: "d37", raw: "含金黄铁矿", standard: "含金黄铁矿化", category: "矿化", hit: 23, source: "自动演进" },
  { id: "d38", raw: "金矿化", standard: "金矿化", category: "矿化", hit: 31, source: "人工预置" },

  // ---- 构造改造 ----
  { id: "d40", raw: "碎裂", standard: "碎裂", category: "构造", hit: 56, source: "人工预置" },
  { id: "d41", raw: "破碎", standard: "破碎", category: "构造", hit: 48, source: "人工预置" },
  { id: "d42", raw: "片理化", standard: "片理化", category: "构造", hit: 33, source: "人工预置" },
  { id: "d43", raw: "糜棱岩化", standard: "糜棱岩化", category: "构造", hit: 21, source: "人工预置" },
  { id: "d44", raw: "角砾状", standard: "角砾状", category: "构造", hit: 27, source: "人工预置" },
  { id: "d45", raw: "碎裂岩化", standard: "碎裂岩化", category: "构造", hit: 18, source: "自动演进" },
  { id: "d46", raw: "断层", standard: "断层接触", category: "构造", hit: 15, source: "人工预置" },
  { id: "d47", raw: "裂隙发育", standard: "裂隙发育", category: "构造", hit: 42, source: "自动演进" },

  // ---- 脉体 ----
  { id: "d50", raw: "石英脉", standard: "石英脉", category: "脉体", hit: 54, source: "人工预置" },
  { id: "d51", raw: "方解石脉", standard: "方解石脉", category: "脉体", hit: 37, source: "人工预置" },
  { id: "d52", raw: "石英细脉", standard: "石英细脉", category: "脉体", hit: 29, source: "自动演进" },
  { id: "d53", raw: "方解石细脉", standard: "方解石细脉", category: "脉体", hit: 23, source: "自动演进" },
  { id: "d54", raw: "网脉", standard: "网脉状", category: "脉体", hit: 11, source: "自动演进" },
  { id: "d55", raw: "石英团块", standard: "石英团块", category: "脉体", hit: 8, source: "自动演进" },

  // ---- 接触关系 ----
  { id: "d60", raw: "整合接触", standard: "整合接触", category: "接触", hit: 41, source: "人工预置" },
  { id: "d61", raw: "断层接触", standard: "断层接触", category: "接触", hit: 26, source: "人工预置" },
  { id: "d62", raw: "侵入接触", standard: "侵入接触", category: "接触", hit: 13, source: "自动演进" },
  { id: "d63", raw: "不整合", standard: "不整合接触", category: "接触", hit: 7, source: "自动演进" },
];

export const DICTIONARY_STATS = {
  词条总数: DICTIONARY.length,
  自动演进: DICTIONARY.filter((d) => d.source === "自动演进").length,
  总命中: DICTIONARY.reduce((s, d) => s + d.hit, 0),
};

/** 按分类分组统计 */
export const DICTIONARY_BY_CATEGORY = (() => {
  const map = new Map<string, number>();
  DICTIONARY.forEach((d) => {
    map.set(d.category, (map.get(d.category) ?? 0) + 1);
  });
  return Object.fromEntries(map);
})();