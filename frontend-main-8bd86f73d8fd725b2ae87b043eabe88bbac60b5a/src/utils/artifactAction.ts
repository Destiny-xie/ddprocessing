export function resolveArtifactPathFromAction(
  actionId: string
): { type: "preview" | "download"; path: string } | null {
  if (actionId.startsWith("artifact:preview:")) {
    return { type: "preview", path: actionId.slice("artifact:preview:".length) };
  }
  if (actionId.startsWith("artifact:download:")) {
    return { type: "download", path: actionId.slice("artifact:download:".length) };
  }
  if (actionId.startsWith("download:")) {
    return { type: "download", path: actionId.slice("download:".length) };
  }
  if (/\.(txt|csv|json|dat|log|md)$/i.test(actionId) && actionId.includes("/")) {
    return { type: "preview", path: actionId };
  }
  return null;
}
