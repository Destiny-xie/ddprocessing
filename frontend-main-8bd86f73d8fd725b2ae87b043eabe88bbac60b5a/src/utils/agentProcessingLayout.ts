import type { AgentMessageSegment } from "@/types/conversation";

export type ProcessingSegment = Extract<AgentMessageSegment, { kind: "thinking" | "tool" }>;

export interface ProcessingSegmentItem {
  segment: ProcessingSegment;
  index: number;
}

export interface ProcessingLayout {
  aboveLastTool: ProcessingSegmentItem[];
  lastTool: ProcessingSegmentItem | null;
  afterLastTool: ProcessingSegmentItem[];
  plainSteps: ProcessingSegmentItem[] | null;
}

export function layoutProcessingSegments(segments: ProcessingSegment[]): ProcessingLayout {
  const lastToolIndex = segments.findLastIndex((segment) => segment.kind === "tool");
  if (lastToolIndex === -1) {
    return {
      aboveLastTool: [],
      lastTool: null,
      afterLastTool: [],
      plainSteps: segments.map((segment, index) => ({ segment, index })),
    };
  }

  return {
    aboveLastTool: segments.slice(0, lastToolIndex).map((segment, index) => ({ segment, index })),
    lastTool: { segment: segments[lastToolIndex], index: lastToolIndex },
    afterLastTool: segments
      .slice(lastToolIndex + 1)
      .map((segment, index) => ({ segment, index: lastToolIndex + 1 + index })),
    plainSteps: null,
  };
}
