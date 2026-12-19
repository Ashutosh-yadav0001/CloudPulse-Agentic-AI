import {
  ChatResponse, SupportCase, CaseEvent, KnowledgeArticle,
  DashboardMetrics, CodexManagementSummary, AgentTraceStep
} from '../types';

const API_BASE = 'http://localhost:8000/api';

export interface StreamCallbacks {
  onCaseInit?: (caseId: string) => void;
  onTrace?: (trace: AgentTraceStep) => void;
  onToken?: (token: string) => void;
  onDone?: (metadata: any) => void;
  onError?: (err: any) => void;
}

export const api = {
  // Real-Time Server-Sent Events (SSE) Streaming
  streamMessage: async (
    message: string,
    caseId?: string,
    userId: string = "EMP-98214",
    userEmail: string = "dev.engineer@enterprise.com",
    hasChatgptSeat: boolean = false,
    callbacks: StreamCallbacks = {}
  ) => {
    try {
      const response = await fetch(`${API_BASE}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message,
          case_id: caseId,
          user_id: userId,
          user_email: userEmail,
          has_chatgpt_seat: hasChatgptSeat
        })
      });

      if (!response.ok || !response.body) {
        throw new Error(`Streaming failed with status ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const block of lines) {
          if (!block.trim()) continue;
          const blockLines = block.split('\n');
          let currentEvent = 'message';
          let dataStr = '';

          for (const line of blockLines) {
            if (line.startsWith('event: ')) {
              currentEvent = line.substring(7).trim();
            } else if (line.startsWith('data: ')) {
              dataStr = line.substring(6).trim();
            }
          }

          if (dataStr) {
            try {
              const parsed = JSON.parse(dataStr);
              if (currentEvent === 'case_init' && callbacks.onCaseInit) {
                callbacks.onCaseInit(parsed.case_id);
              } else if (currentEvent === 'trace' && callbacks.onTrace) {
                callbacks.onTrace(parsed);
              } else if (currentEvent === 'token' && callbacks.onToken) {
                callbacks.onToken(parsed.token);
              } else if (currentEvent === 'done' && callbacks.onDone) {
                callbacks.onDone(parsed);
              }
            } catch (e) {
              console.error('Error parsing SSE block:', e);
            }
          }
        }
      }
    } catch (err) {
      if (callbacks.onError) callbacks.onError(err);
      else console.error('Streaming error:', err);
    }
  },

  // Fallback Sync Send
  sendMessage: async (
    message: string,
    caseId?: string,
    userId: string = "EMP-98214",
    userEmail: string = "dev.engineer@enterprise.com",
    hasChatgptSeat: boolean = false
  ): Promise<ChatResponse> => {
    const res = await fetch(`${API_BASE}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        case_id: caseId,
        user_id: userId,
        user_email: userEmail,
        has_chatgpt_seat: hasChatgptSeat
      })
    });
    if (!res.ok) throw new Error(`Chat request failed: ${res.statusText}`);
    return res.json();
  },

  // Case Store
  getCases: async (
    productOrParams?: string | { product?: string; category?: string; status?: string; severity?: string },
    category?: string,
    status?: string
  ): Promise<SupportCase[]> => {
    const params = new URLSearchParams();
    if (typeof productOrParams === 'object' && productOrParams !== null) {
      if (productOrParams.product && productOrParams.product !== 'All') params.append('product', productOrParams.product);
      if (productOrParams.category && productOrParams.category !== 'All') params.append('category', productOrParams.category);
      if (productOrParams.status && productOrParams.status !== 'All') params.append('status', productOrParams.status);
    } else {
      if (productOrParams && productOrParams !== 'All') params.append('product', productOrParams);
      if (category && category !== 'All') params.append('category', category);
      if (status && status !== 'All') params.append('status', status);
    }
    if (!params.has('limit')) params.append('limit', '250');
    const res = await fetch(`${API_BASE}/cases?${params.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch cases');
    return res.json();
  },

  getCaseDetails: async (caseId: string): Promise<SupportCase> => {
    const res = await fetch(`${API_BASE}/cases/${caseId}`);
    if (!res.ok) throw new Error('Failed to fetch case details');
    return res.json();
  },

  getCaseEvents: async (caseId: string): Promise<CaseEvent[]> => {
    const res = await fetch(`${API_BASE}/cases/${caseId}/events`);
    if (!res.ok) throw new Error('Failed to fetch case events');
    return res.json();
  },

  triggerHandoff: async (caseId: string, resolverName: string, message?: string) => {
    const res = await fetch(`${API_BASE}/cases/${caseId}/handoff`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ resolver_name: resolverName, message })
    });
    if (!res.ok) throw new Error('Failed to trigger handoff');
    return res.json();
  },

  resolveCase: async (
    caseId: string,
    resolutionType: string,
    resolutionText: string,
    createKbDraft: boolean = false,
    rootCause?: string
  ) => {
    const res = await fetch(`${API_BASE}/cases/${caseId}/resolve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        resolution_type: resolutionType,
        resolution_text: resolutionText,
        create_kb_draft: createKbDraft,
        root_cause: rootCause
      })
    });
    if (!res.ok) throw new Error('Failed to resolve case');
    return res.json();
  },

  // Knowledge Articles
  getKnowledge: async (status: string = "All"): Promise<KnowledgeArticle[]> => {
    const res = await fetch(`${API_BASE}/knowledge?status=${status}`);
    if (!res.ok) throw new Error('Failed to fetch knowledge articles');
    return res.json();
  },

  approveKnowledge: async (articleId: string) => {
    const res = await fetch(`${API_BASE}/knowledge/${articleId}/approve`, {
      method: 'POST'
    });
    if (!res.ok) throw new Error('Failed to approve knowledge article');
    return res.json();
  },

  // Dashboard Analytics
  getDashboardMetrics: async (): Promise<DashboardMetrics> => {
    const res = await fetch(`${API_BASE}/dashboard/metrics`);
    if (!res.ok) throw new Error('Failed to fetch dashboard metrics');
    return res.json();
  },

  getCodexManagementSummary: async (): Promise<CodexManagementSummary> => {
    const res = await fetch(`${API_BASE}/dashboard/codex-query`);
    if (!res.ok) throw new Error('Failed to fetch codex summary');
    return res.json();
  },

  getSystemStatus: async () => {
    const res = await fetch(`${API_BASE}/system/status`);
    if (!res.ok) throw new Error('Failed to fetch system status');
    return res.json();
  },

  submitFeedback: async (caseId: string, rating: number, helpful: boolean, comments?: string) => {
    const res = await fetch(`${API_BASE}/cases/${caseId}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ case_id: caseId, rating, helpful, comments })
    });
    if (!res.ok) throw new Error('Failed to submit feedback');
    return res.json();
  },

  // Admin LLM Provider Settings
  getAdminSettings: async () => {
    const res = await fetch(`${API_BASE}/admin/settings`);
    if (!res.ok) throw new Error('Failed to fetch admin settings');
    return res.json();
  },

  updateAdminSettings: async (settings: {
    provider: string;
    model: string;
    api_key?: string;
    ollama_base_url?: string;
    escalation_webhook_url?: string;
  }) => {
    const res = await fetch(`${API_BASE}/admin/settings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settings)
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to update settings' }));
      throw new Error(err.detail || 'Failed to update settings');
    }
    return res.json();
  },

  getOllamaModels: async (baseUrl: string = 'http://127.0.0.1:11434') => {
    try {
      const res = await fetch(`${baseUrl.replace(/\/$/, '')}/api/tags`);
      if (!res.ok) return [];
      const data = await res.json();
      return (data.models || []).map((m: any) => ({
        name: m.name,
        size: m.size ? `${(m.size / (1024 * 1024 * 1024)).toFixed(1)} GB` : 'Unknown',
        modified: m.modified_at
      }));
    } catch {
      return [];
    }
  },

  // Performance Benchmarking Metrics
  getPerformance: async () => {
    const res = await fetch(`${API_BASE}/performance`);
    if (!res.ok) throw new Error('Failed to fetch performance data');
    return res.json();
  },

  // LangSmith Observability Configuration
  getLangSmithConfig: async () => {
    const res = await fetch(`${API_BASE}/admin/langsmith`);
    if (!res.ok) throw new Error('Failed to fetch LangSmith settings');
    return res.json();
  },

  updateLangSmithConfig: async (config: {
    enabled?: boolean;
    project?: string;
    api_key?: string;
  }) => {
    const res = await fetch(`${API_BASE}/admin/langsmith`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(config)
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to update LangSmith settings' }));
      throw new Error(err.detail || 'Failed to update LangSmith settings');
    }
    return res.json();
  },

  // Pydantic Logfire Observability Configuration
  getLogfireConfig: async () => {
    const res = await fetch(`${API_BASE}/admin/logfire`);
    if (!res.ok) throw new Error('Failed to fetch Logfire settings');
    return res.json();
  },

  updateLogfireConfig: async (config: {
    token?: string;
    service_name?: string;
  }) => {
    const res = await fetch(`${API_BASE}/admin/logfire`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(config)
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to update Logfire settings' }));
      throw new Error(err.detail || 'Failed to update Logfire settings');
    }
    return res.json();
  },

  // Incident & SLA Tracker APIs
  getIncidentsTracker: async () => {
    const res = await fetch(`${API_BASE}/incidents/tracker`);
    if (!res.ok) throw new Error('Failed to fetch incident tracker data');
    return res.json();
  },

  advanceIncidentLifecycle: async (caseId: string, stage: string, note?: string) => {
    const res = await fetch(`${API_BASE}/incidents/${caseId}/lifecycle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ stage, note })
    });
    if (!res.ok) throw new Error('Failed to advance incident lifecycle');
    return res.json();
  },

  generateIncidentRCA: async (caseId: string) => {
    const res = await fetch(`${API_BASE}/incidents/${caseId}/rca`, {
      method: 'POST'
    });
    if (!res.ok) throw new Error('Failed to generate incident RCA');
    return res.json();
  },

  createIncident: async (data: {
    summary: string;
    user_description: string;
    product: string;
    severity: string;
    category?: string;
    user_email?: string;
    human_owner?: string;
  }) => {
    const res = await fetch(`${API_BASE}/incidents/create`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to create incident' }));
      throw new Error(err.detail || 'Failed to create incident');
    }
    return res.json();
  }
};


