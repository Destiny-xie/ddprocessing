export interface SseEvent {
  event: string;
  data: string;
}

/** 后端 SSE 流结束标记：收到 `data: [DONE]` 后不再读取后续 chunk */
export const SSE_DONE_MARKER = "[DONE]";

export function isSseDoneMarker(data: string): boolean {
  return data.trim() === SSE_DONE_MARKER;
}

function parseSseChunk(chunk: string): SseEvent | null {
  let event = "message";
  const dataLines: string[] = [];

  for (const line of chunk.split("\n")) {
    if (line.startsWith("event:")) {
      event = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trimStart());
    }
  }

  if (!dataLines.length) return null;
  return { event, data: dataLines.join("\n") };
}

function findSseEventBoundary(buffer: string): number {
  const unix = buffer.indexOf("\n\n");
  const windows = buffer.indexOf("\r\n\r\n");
  if (unix === -1) return windows;
  if (windows === -1) return unix;
  return Math.min(unix, windows);
}

function consumeSseEventBoundary(buffer: string, boundary: number): string {
  if (buffer.startsWith("\r\n\r\n", boundary)) {
    return buffer.slice(boundary + 4);
  }
  return buffer.slice(boundary + 2);
}

function shouldStopSseStream(parsed: SseEvent): boolean {
  return isSseDoneMarker(parsed.data);
}

/** 解析 fetch SSE 响应体；遇到 `data: [DONE]` 时提前结束 */
export async function* readSseEvents(
  body: ReadableStream<Uint8Array> | null
): AsyncGenerator<SseEvent> {
  if (!body) return;

  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      let boundary = findSseEventBoundary(buffer);
      while (boundary !== -1) {
        const chunk = buffer.slice(0, boundary);
        buffer = consumeSseEventBoundary(buffer, boundary);
        const parsed = parseSseChunk(chunk);
        if (parsed) {
          if (shouldStopSseStream(parsed)) return;
          yield parsed;
        }
        boundary = findSseEventBoundary(buffer);
      }
    }

    if (buffer.trim()) {
      const parsed = parseSseChunk(buffer);
      if (parsed) {
        if (shouldStopSseStream(parsed)) return;
        yield parsed;
      }
    }
  } finally {
    reader.releaseLock();
  }
}

export function parseSseJson<T>(data: string): T | null {
  try {
    return JSON.parse(data) as T;
  } catch {
    return null;
  }
}

function extractContentFromMessageObj(obj: unknown): string {
  if (typeof obj === "string") return obj;
  if (!obj || typeof obj !== "object") return "";

  const record = obj as Record<string, unknown>;
  if (typeof record.content === "string") return record.content;

  if (Array.isArray(record.content)) {
    return record.content
      .map((part) => {
        if (typeof part === "string") return part;
        if (part && typeof part === "object" && "text" in part) {
          return String((part as { text?: string }).text ?? "");
        }
        return "";
      })
      .join("");
  }

  return "";
}

function extractMessageContent(item: unknown): string {
  if (typeof item === "string") return item;
  if (!item || typeof item !== "object") return "";

  if (Array.isArray(item) && item.length >= 2) {
    const role = String(item[0]);
    if (role === "user" || role === "human") return "";
    return extractContentFromMessageObj(item[1]);
  }

  const msg = item as Record<string, unknown>;
  const role = String(msg.role ?? msg.type ?? "");
  if (role === "user" || role === "human") return "";
  return extractContentFromMessageObj(msg);
}

/** 从 text 事件提取增量文本（支持纯字符串或 JSON） */
export function extractTextDelta(payload: unknown): string {
  if (typeof payload === "string") return payload;
  if (!payload || typeof payload !== "object") return "";

  const record = payload as Record<string, unknown>;
  const delta = record.text ?? record.delta ?? record.content;
  return typeof delta === "string" ? delta : "";
}

/** 从 DeerFlow messages-tuple 事件提取最新 assistant 文本 */
export function extractAssistantTextFromMessagesTuple(payload: unknown): string {
  const candidates = Array.isArray(payload)
    ? payload
    : payload && typeof payload === "object" && "messages" in payload
      ? (payload as { messages: unknown }).messages
      : null;

  if (!Array.isArray(candidates)) {
    return typeof payload === "string" ? payload : "";
  }

  for (let i = candidates.length - 1; i >= 0; i -= 1) {
    const text = extractMessageContent(candidates[i]);
    if (text) return text;
  }

  return "";
}
