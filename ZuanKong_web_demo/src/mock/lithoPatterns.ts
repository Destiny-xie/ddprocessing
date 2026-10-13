// ============================================================
// 岩性图例映射表：岩性 code → 国标 SVG 花纹文件
//   源：Drilling_bar_Chart/（GB 地质图例库）
//   说明：纯矢量、单位坐标（viewBox="0 -1 1 1"）可平铺任意尺寸
//   ?raw 导入 → pattern 内联，无网络请求，构建时打包
// ============================================================

const GOQF_冲积相 = "GOQF010001_冲积相.svg";
const RPSE_粉砂岩 = "RPSE021042_粉砂岩.svg";
const RPSE_泥岩 = "RPSE021064_泥岩.svg";
const RPSE_灰岩 = "RPSE021072_灰岩(石灰岩).svg";
const RPSE_白云岩 = "RPSE021111_白云岩.svg";
const RPMM_黑云母花岗岩 = "RPMM014007_黑云母花岗岩.svg";
const RPMM_花斑岩 = "RPMM014004_花斑岩.svg";
const RPMR_石英岩 = "RPMR011536_石英岩.svg";
const RPMM_闪长岩 = "RPMM013002_闪长岩.svg";
const RPMR_板岩 = "RPMR011001_板岩.svg";
const RPMM_流纹岩 = "RPMM024003_流纹岩.svg";
const RPTC_碎裂岩化花岗岩 = "RPTC011004_碎裂岩化花岗岩.svg";
const RPTC_碎裂岩 = "RPTC011003_碎裂岩.svg";
const RPMR_绢云母角岩 = "RPMR011253_绢云母角岩.svg";
const RPMR_钙质矽卡岩 = "RPMR011528_钙质矽卡岩(csk).svg";
const RPBP_安山质 = "RPBP000028_安山质.svg";

export interface LithoPatternDef {
  /** 岩性 code */
  code: string;
  /** 国标文件名（assets/legends 下） */
  file: string;
  /** 花纹平铺单元大小（px） */
  size: number;
  /** 图例中文名 */
  name: string;
}

/** 岩性 code → 国标花纹 映射 */
export const LITHO_PATTERNS: Record<string, LithoPatternDef> = {
  Q: { code: "Q", file: GOQF_冲积相, size: 12, name: "第四系松散层" },
  SST: { code: "SST", file: RPSE_粉砂岩, size: 12, name: "粉砂岩" },
  MUD: { code: "MUD", file: RPSE_泥岩, size: 12, name: "泥岩" },
  LS: { code: "LS", file: RPSE_灰岩, size: 14, name: "灰岩" },
  DOL: { code: "DOL", file: RPSE_白云岩, size: 12, name: "白云岩" },
  GR: { code: "GR", file: RPMM_黑云母花岗岩, size: 14, name: "花岗岩" },
  GD: { code: "GD", file: RPMM_花斑岩, size: 14, name: "花岗斑岩" },
  QZ: { code: "QZ", file: RPMR_石英岩, size: 12, name: "石英脉" },
  DIOR: { code: "DIOR", file: RPMM_闪长岩, size: 12, name: "闪长岩" },
  SLT: { code: "SLT", file: RPMR_板岩, size: 12, name: "板岩" },
  RHY: { code: "RHY", file: RPMM_流纹岩, size: 12, name: "流纹岩" },
  ALT: { code: "ALT", file: RPTC_碎裂岩化花岗岩, size: 12, name: "硅化蚀变带" },
  MAG: { code: "MAG", file: RPTC_碎裂岩, size: 12, name: "磁铁矿化带" },
  SER: { code: "SER", file: RPMR_绢云母角岩, size: 12, name: "绢云母化带" },
  OX: { code: "OX", file: RPBP_安山质, size: 12, name: "褐铁矿化带" },
  SKARN: { code: "SKARN", file: RPMR_钙质矽卡岩, size: 14, name: "矽卡岩" },
};

export function lithoPatternByCode(code: string): LithoPatternDef | undefined {
  return LITHO_PATTERNS[code];
}
