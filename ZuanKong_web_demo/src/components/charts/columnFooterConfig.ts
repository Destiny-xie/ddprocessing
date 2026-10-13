// ============================================================
// 钻孔柱状图 · 底部工程图版式配置
//   三个模块：弯曲度表 / 孔深表 / 工程图签
//   全部使用页面绘图坐标（page coordinate），不随孔深缩放
//   集中定义所有尺寸 / 字号 / 线宽，避免散落 magic numbers
// ============================================================

/** 工程图线宽（粗细层级） */
export const LINE_WIDTH = {
  mainBorder: 1.4, // 主图外框
  titleBlockOuter: 1.1, // 图签外框
  tableOuter: 0.9, // 数据表外框
  tableInner: 0.4, // 数据表内网格
  cellDivider: 0.5, // 图签内分隔
} as const;

/** 工程图文字（字号层级，紧凑偏小） */
export const FOOTER_TYPOGRAPHY = {
  tableTitle: 11, // 数据表标题
  tableHeader: 8.5, // 表头
  tableBody: 8.5, // 数据值
  titleBlockOrg: 15, // 图签单位名称（最大）
  titleBlockName: 11, // 图签图名
  titleBlockLabel: 8, // 图签字段名
  titleBlockValue: 8.5, // 图签字段值
} as const;

/** 数据表行高 */
export const ROW_HEIGHT = {
  header: 16,
  data: 14,
} as const;

/**
 * 文本适配单元格：过长时缩小字号，保证不换行
 * 返回 { 字号, 是否缩放 }
 */
export function fitTextToCell(
  text: string,
  maxWidth: number,
  maxFontSize: number,
  minFontSize = 6
): number {
  // 中文按 1 字符 ≈ fontSize px 估算宽度，数字/字母较窄
  const approxWidth = (s: string, fs: number) => {
    let w = 0;
    for (const ch of s) {
      w += /[一-鿿]/.test(ch) ? fs : fs * 0.58;
    }
    return w;
  };
  let fs = maxFontSize;
  while (fs > minFontSize && approxWidth(text, fs) > maxWidth) {
    fs -= 0.5;
  }
  return fs;
}
