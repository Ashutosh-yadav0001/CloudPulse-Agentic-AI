# CloudPulse Agentic SRE & Support Hub — Live Demo Walkthrough (v2.4)

## Architecture Stack (Modern Glassmorphism UI, LangGraph RAG, Live SLA & AI RCA)

```
+----------------------------------------------------------------------------------------------------+
|                             CLOUDPULSE AGENTIC SRE & SUPPORT HUB (v2.4)                            |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  +----------------------------------------------------+    +-------------------------------------+ |
|  |   End-User Chat Portal (:5173, React 19 + Glass)   |    |   SRE & Admin Console (:5174)       | |
|  |   • Token-by-token SSE streaming                   |    |   • Operations Dashboard & Sec 13     | |
|  |   • Starter Cards (K8s, Docker, IAM, CI/CD)        |    |   • Incident & Live SLA Tracker     | |
|  |   • Interactive Terminal / Script Code Blocks      |    |   • Manual Outage Provisioning      | |
|  |   • CSAT Feedback & 1-Click Human Escalation       |    |   • 1-Click AI Blameless RCA Modal  | |
|  +--------------------------+-------------------------+    +------------------+------------------+ |
|                             |                                                 |                    |
|  +--------------------------v-------------------------------------------------v------------------+ |
|  |                       Unified FastAPI Gateway + Rate Limiter + Logfire OTel                   | |
|  |  POST /api/chat/stream • POST /api/query • GET/POST /api/incidents/* • GET /api/dashboard/*   | |
|  +--------------------------------------------+--------------------------------------------------+ |
|                                               |                                                    |
|  +--------------------------------------------v--------------------------------------------------+ |
|  |                        LangGraph StateGraph + Multi-Agent Orchestrator                        | |
|  |  Planner ➔ Retriever (Neon pgvector 768 + BM25) ➔ Jina Reranker ➔ Responder (Groq LPU ~1.2s)  | |
|  +--------------------------------------------+--------------------------------------------------+ |
|                                               |                                                    |
|  +--------------------------------------------v-------+    +-------------------------------------+ |
|  |  In-Memory RAM Cache (<0.01ms) & MemorySaver       |    |  Neon PostgreSQL pgvector(768)      | |
|  |  • Sub-ms FAQ deduplication & TTL expiry           |    |  • 8 CloudPulse SRE SOP Runbooks    | |
|  |  • Thread checkpointing via thread_id              |    |  • Cases, Audit Events & Feedback   | |
|  +----------------------------------------------------+    +-------------------------------------+ |
+----------------------------------------------------------------------------------------------------+
```

---

## 10-Minute Live Demo Script

### Act 1: End-User Support Chat (`http://localhost:5173`)
1. Click **"Start Chatting with Emma"** to enter the modernized dark glassmorphism engineer workspace.
2. Click **"Pod / K8s Issue"** starter card:
   - Watch real-time SSE token streaming (`POST /api/chat/stream`) retrieve `SOP-K8S-CRASHLOOP-001`.
   - Point out the formatted **Terminal / Script** `kubectl` code blocks with 1-click **Copy** buttons and inline cyan code pills.
   - Click **"Yes"** under *Was this helpful?* (`POST /api/cases/{case_id}/feedback` ➔ `200 OK`).
3. Test **Pre-Persistence Security Guardrail**:
   - Send a message containing an `sk-proj-...` key or corporate email; demonstrate how `SecurityGuardrailAgent` masks it before saving to Neon PostgreSQL.

### Act 2: SRE / Admin Operations Console (`http://localhost:5174`)
1. Open `http://localhost:5174` and click **"Access Admin Console"**.
2. **Operations Dashboard**: Review live KPIs, pipeline funnel, and click **"Run Section 13 Codex Management Query"** to view executive metrics.
3. **Incident & SLA Tracker**:
   - Show real-time Sev 1–4 SLA countdown bars, ServiceNow `INC00...` correlation badges, and `HEALTHY` / `AT_RISK` / `BREACHED` filters.
   - Click **"Log Incident"**, create a Sev 1/Sev 3 outage (`POST /api/incidents/create`), and watch it enter the live SLA tracker.
   - Open **"Advance Incident Lifecycle"** (`REPORTED` ➔ `INVESTIGATING` ➔ `MITIGATING` ➔ `RESOLVED`) and click **"AI Postmortem"** (`POST /api/incidents/{case_id}/rca`) to generate a structured 5-Whys RCA document via Groq LPU.
4. **Knowledge SOP Hub & LLM Settings**: Show rendered Markdown SRE runbooks and runtime hot-swapping across Groq LPU, OpenAI, Gemini, and Ollama.
