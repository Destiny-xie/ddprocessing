export interface Project {
  id: string;
  name: string;
  code: string;
  description: string | null;
  status: string;
  sort_order: number;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectMember {
  id: string;
  project_id: string;
  user_id: string;
  role: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectAgent {
  id: string;
  project_id: string;
  agent_id: string;
  name: string | null;
  description: string | null;
  status: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectDetail {
  project: Project;
  members: ProjectMember[];
  agents: ProjectAgent[];
}
