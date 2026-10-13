import dayjs from "dayjs";
import relativeTime from "dayjs/plugin/relativeTime";
import utc from "dayjs/plugin/utc";
import "dayjs/locale/zh-cn";

dayjs.extend(utc);
dayjs.extend(relativeTime);
dayjs.locale("zh-cn");

/** 是否带时区标记（Z / ±HH:mm / ±HHmm） */
function hasTimezone(iso: string): boolean {
  return /(?:[zZ]|[+-]\d{2}:?\d{2})$/.test(iso.trim());
}

/**
 * 解析接口时间：带时区按原文解析；无时区后缀视为 UTC（后端常见 naive UTC）。
 * 返回本地时区的 dayjs，便于展示。
 */
function parseApiTime(iso: string) {
  const trimmed = iso.trim();
  const d = hasTimezone(trimmed) ? dayjs(trimmed) : dayjs.utc(trimmed);
  return d.local();
}

export function formatRelativeTime(iso: string): string {
  return parseApiTime(iso).fromNow();
}

/** 消息气泡时间：当天仅时分，同年月日+时分，跨年完整日期 */
export function formatMessageTime(iso: string): string {
  const d = parseApiTime(iso);
  if (!d.isValid()) return "";
  const now = dayjs();
  if (d.isSame(now, "day")) return d.format("HH:mm");
  if (d.isSame(now, "year")) return d.format("MM-DD HH:mm");
  return d.format("YYYY-MM-DD HH:mm");
}
