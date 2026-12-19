export interface AgentTraceStep {
  agent: string;
  action: string;
  timestamp: string;
  details: Record<string, any>;
  confidence?: number;
}

export interface Citation {
  article_id: string;
  title: string;
  source: string;
  confidence: number;
}

export interface ChatResponse {
  case_id: string;
  reply: string;
  product: string;
  category: string;
  severity: string;
  status: string;
  resolution_type?: string | null;
  citations: Citation[];
  trace_steps: AgentTraceStep[];
  suggested_actions: string[];
  can_escalate: boolean;
}

export interface SupportCase {
  case_id: string;
  user_id: string;
  user_email: string;
  created_at: string;
  updated_at: string;
  closed_at?: string | null;
  product: string;
  category: string;
  subcategory?: string | null;
  severity: string;
  status: string;
  resolution_type?: string | null;
  summary: string;
  user_description: string;
  knowledge_ids: string[];
  diagnostics: Record<string, any>;
  target_queue: string;
  human_owner?: string | null;
  resolution_text?: string | null;
  feedback?: Record<string, any> | null;
  kb_gap_flag: boolean;
  repeat_issue_key?: string | null;
  trace_id?: string | null;
}

export interface CaseEvent {
  event_id?: string;
  case_id: string;
  timestamp: string;
  event_type: string;
  sender: string;
  content: string;
  metadata?: Record<string, any>;
}

export interface KnowledgeArticle {
  article_id: string;
  title: string;
  product: string;
  category: string;
  subcategory?: string | null;
  audience: string;
  version: string;
  effective_date: string;
  review_date: string;
  owner: string;
  source: string;
  symptoms: string[];
  procedure: string;
  escalation_criteria: string;
  security_notes: string;
  status: string;
  tags: string[];
  usage_count: number;
}

export interface DashboardMetrics {
  overview: {
    total_cases: number;
    ai_resolution_rate: number;
    human_escalation_rate: number;
    open_cases: number;
    closed_cases: number;
    avg_resolution_time_ai: string;
    avg_resolution_time_human: string;
  };
  pipeline_funnel: {
    total_received: number;
    ai_resolved: number;
    guidance_provided: number;
    human_escalated: number;
    closed: number;
    still_open: number;
  };
  product_breakdown: Array<{ product: string; count: number }>;
  category_breakdown: Array<{ category: string; count: number }>;
  matrix: Array<{ product: string; category: string; count: number }>;
}

export interface CodexManagementSummary {
  question: string;
  summary: {
    product: string;
    total_cases_this_month: number;
    categories_breakdown: Array<{ category: string; count: number }>;
    resolved_by_ai: number;
    escalated_to_human: number;
    closed: number;
    still_open: number;
    ai_resolution_percentage: number;
  };
}
