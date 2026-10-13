/** 统一 queryKey，便于跨页面共享缓存与精准 invalidate */
export const knowledgeKeys = {
  all: ["knowledge"] as const,
  bases: () => [...knowledgeKeys.all, "bases"] as const,
  folders: (knowledgeBaseId: string) => [...knowledgeKeys.all, "folders", knowledgeBaseId] as const,
  documents: (knowledgeBaseId: string, folderKey: string) =>
    [...knowledgeKeys.all, "documents", knowledgeBaseId, folderKey] as const,
  documentsPrefix: (knowledgeBaseId: string) =>
    [...knowledgeKeys.all, "documents", knowledgeBaseId] as const,
  documentDetail: (documentId: string) => [...knowledgeKeys.all, "document", documentId] as const,
  documentStatus: (documentId: string) =>
    [...knowledgeKeys.all, "document-status", documentId] as const,
  documentTree: (documentId: string) =>
    [...knowledgeKeys.all, "document-tree", documentId] as const,
};

export const memoryKeys = {
  all: ["memory"] as const,
  global: () => [...memoryKeys.all, "global"] as const,
  globalRevisions: () => [...memoryKeys.all, "global", "revisions"] as const,
  projects: (keyword: string) => [...memoryKeys.all, "projects", keyword] as const,
  project: (projectId: string) => [...memoryKeys.all, "project", projectId] as const,
  projectRevisions: (projectId: string) =>
    [...memoryKeys.all, "project", projectId, "revisions"] as const,
};

export const adminKeys = {
  all: ["admin"] as const,
  users: () => [...adminKeys.all, "users"] as const,
  roles: () => [...adminKeys.all, "roles"] as const,
  agents: () => [...adminKeys.all, "agents"] as const,
  auditLogs: () => [...adminKeys.all, "audit-logs"] as const,
  projectAgents: (projectId: string) => [...adminKeys.all, "project-agents", projectId] as const,
  projects: () => [...adminKeys.all, "projects"] as const,
};
