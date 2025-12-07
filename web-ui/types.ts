export type Language = 'en' | 'zh';

export interface Author {
  authorId: string;
  name: string;
}

export interface Paper {
  paperId: string;
  title: string;
  abstract: string | null;
  venue: string | null;
  year: number | null;
  authors: Author[];
  citationCount: number;
  url: string;
  externalUrl?: string | null;
  isOpenAccess: boolean;
  openAccessPdf?: string | null;
}

export enum AgentStatus {
  PENDING = 'PENDING',
  RUNNING = 'RUNNING',
  COMPLETED = 'COMPLETED',
  FAILED = 'FAILED',
}

export interface AgentLog {
  id: string;
  timestamp: number;
  agentName: string; // e.g., "SearchAgent", "AnalysisAgent"
  message: string;
  status: AgentStatus;
  details?: string[]; // Sub-steps or found items
}

export interface ResearchState {
  isActive: boolean;
  logs: AgentLog[];
  report: string | null;
  currentPhase: string;
}