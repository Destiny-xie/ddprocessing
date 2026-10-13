import type { AgentMessageSegment } from "@/types/conversation";
import type { ToolPayload } from "@/types/tool";

type ExecutionSegment =
  | { kind: "thinking"; text: string; stepId: string; phase: "execution" }
  | { kind: "tool"; tool: ToolPayload; stepId: string; phase: "execution" };

type FinalThinkingSegment = {
  kind: "thinking";
  text: string;
  stepId: string;
  phase: "final";
};

export type AgentBubbleRenderGroup =
  | { type: "processing"; id: string; segments: ExecutionSegment[] }
  | { type: "finalThinking"; id: string; text: string }
  | { type: "text"; id: string; text: string };

function isExecutionSegment(segment: AgentMessageSegment): segment is ExecutionSegment {
  return (segment.kind === "thinking" || segment.kind === "tool") && segment.phase === "execution";
}

function isFinalThinkingSegment(segment: AgentMessageSegment): segment is FinalThinkingSegment {
  return segment.kind === "thinking" && segment.phase === "final";
}

/**
 * 将 segments 拆成：执行过程 → 最终思考 → 正文。
 * 分区由 phase / stepId 决定，不再依赖相邻事件顺序猜测。
 */
export function groupAgentMessageSegments(
  segments: AgentMessageSegment[]
): AgentBubbleRenderGroup[] {
  const groups: AgentBubbleRenderGroup[] = [];
  const executionSegments: ExecutionSegment[] = [];
  let finalThinking = "";
  const textParts: string[] = [];

  for (const segment of segments) {
    if (isExecutionSegment(segment)) {
      executionSegments.push(segment);
      continue;
    }

    if (isFinalThinkingSegment(segment)) {
      finalThinking += segment.text;
      continue;
    }

    if (segment.kind === "text" && segment.text.trim()) {
      textParts.push(segment.text);
    }
  }

  if (executionSegments.length) {
    groups.push({
      type: "processing",
      id: "processing-0",
      segments: executionSegments,
    });
  }

  if (finalThinking.trim()) {
    groups.push({
      type: "finalThinking",
      id: "final-thinking",
      text: finalThinking,
    });
  }

  textParts.forEach((text, index) => {
    groups.push({
      type: "text",
      id: `text-${index}`,
      text,
    });
  });

  return groups;
}

export function isProcessingGroupActive(
  group: AgentBubbleRenderGroup,
  streaming: boolean,
  isLastGroup: boolean
) {
  if (!streaming || !isLastGroup || group.type !== "processing") return false;
  const last = group.segments.at(-1);
  if (!last) return false;
  if (last.kind === "thinking") return true;
  return normalizeToolStatusForActive(last.tool.status);
}

export function isFinalThinkingGroupActive(
  group: AgentBubbleRenderGroup,
  streaming: boolean,
  isLastGroup: boolean
) {
  return streaming && isLastGroup && group.type === "finalThinking";
}

function normalizeToolStatusForActive(status: string) {
  const normalized = status.toLowerCase();
  return normalized === "running" || normalized === "pending";
}
