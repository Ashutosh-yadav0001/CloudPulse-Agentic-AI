# CloudPulse — Autonomous Enterprise Technical Support & SRE Platform (v2.4)

An enterprise-grade, multi-agent conversational support ecosystem designed to diagnose and resolve the **full spectrum of enterprise technical support engineering incidents**—ranging from **Developer Workstations & IDE Proxy Locks** to **Cloud Infrastructure (AWS/Azure)**, **Kubernetes/Containers**, **Terraform/CI-CD**, and **Enterprise Developer APIs**.

Powered by **Emma**, our autonomous Technical Support supervisor agent, the platform delivers a modernized dark glassmorphism developer experience on a dedicated engineer portal (`:5173`), while equipping SRE leads and administrators with a dedicated operations console on a separated port (`:5174`) featuring real-time reasoning telemetry, latency benchmarking, and the **Live Incident & SLA Tracker with Manual Outage Provisioning and AI Blameless Postmortem Generation**.

---

## 📑 Table of Contents
1. [Key Highlights & New Capabilities](#-key-highlights--new-capabilities)
2. [NEW: Autonomous Incident Lifecycle & Live SLA Tracker](#-new-autonomous-incident-lifecycle--live-sla-tracker)
3. [End-to-End System Architecture](#-end-to-end-system-architecture)
4. [Enterprise Agentic RAG (LangGraph StateGraph & /query)](#-enterprise-agentic-rag-langgraph-stategraph---query)
5. [Phase 2 Evolution: Model Context Protocol (MCP)](#-phase-2-evolution-model-context-protocol-mcp)
6. [Multi-Agent Core & Role Prompts](#-multi-agent-core--role-prompts)
7. [Two Fully Separated Portals (Port 5173 & Port 5174)](#-two-fully-separated-portals-port-5173--port-5174)
8. [Enterprise Security, Guardrails & PII Redaction](#-enterprise-security-guardrails--pii-redaction)
9. [Neon PostgreSQL pgvector(768) Hybrid RAG](#-neon-postgresql-pgvector768-hybrid-rag)
10. [Native High-Performance In-Memory Session Cache](#-native-high-performance-in-memory-session-cache)
11. [Full-Stack Observability: Pydantic Logfire & LangSmith](#-full-stack-observability-pydantic-logfire--langsmith)
12. [Multi-Provider LLM Engine (Groq LPU, Google Gemini, OpenAI)](#-multi-provider-llm-engine-groq-lpu-google-gemini-openai)
13. [Quick Start & Installation Guide](#-quick-start--installation-guide)
14. [Running Automated Tests & Benchmarks](#-running-automated-tests--benchmarks)
15. [Approved Knowledge Base SOP Runbooks](#-approved-knowledge-base-sop-runbooks)

---

## ✨ Key Highlights & New Capabilities

* **Full-Spectrum Technical Support Engineering**:
  * Autonomously troubleshoots developer workstations, corporate proxy variables, Docker socket permission locks, Kubernetes CrashLoopBackOffs, SSL certificate verification, and IAM permissions.
* **NEW: Live Incident & SLA Tracker & Manual Outage Provisioning**:
  * Real-time SLA response and resolution countdown timers tailored by severity (`Sev 1` 60m resolve, `Sev 2` 4h resolve, `Sev 3` 24h resolve, `Sev 4` 72h resolve).
  * Automated SLA health indicators (`HEALTHY`, `AT_RISK`, `BREACHED`, `MET`).
  * **Manual Outage Provisioning (`Log Incident`)**: SRE commanders can provision high-severity production incidents directly with automatic SLA timers and deterministic ServiceNow correlation (`INC00...`).
  * Interactive incident lifecycle progression (`REPORTED` ➔ `INVESTIGATING` ➔ `MITIGATING` ➔ `RESOLVED` ➔ `POSTMORTEM_READY`).
  * Automated **AI Blameless Root Cause Analysis (RCA)** generation synthesizing event timelines, 5-Whys, and corrective action items in seconds.
* **Modernized Glassmorphism UI (v2.4)**:
  * Deep slate-black (`#030712`) glassmorphism interface with radial ambient glows, live status beacons, interactive `Terminal / Script` code blocks with 1-click Copy, and inline cyan code pills.
* **Enterprise Agentic RAG Pipeline (LangGraph StateGraph)**:
  * Stateful cyclic reasoning with 4 specialized nodes: `Planner` ➔ `Retriever` ➔ `Reranker` ➔ `Responder`.
  * **Intent Gating**: Automatically distinguishes technical SOP queries (triggering semantic retrieval and cross-encoder reranking) from conversational pleasantries (which route directly to the responder).
  * **Single-Clarification Gating**: When a query lacks diagnostic error codes or tool names, Emma asks **only one focused question** rather than hallucinating steps.
  * **LangGraph MemorySaver**: Checkpointed state across conversation turns using unique `thread_id`s.
  * **Synchronous `/query` Endpoint**: Enterprise REST API returning full structured responses with `answer`, `thought_process`, `sources`, and `status`.
* **Phase 2 Evolution: Model Context Protocol (MCP)**:
  * **ServiceNow MCP Server**: Autonomous ticket creation, bi-directional state sync, SLA tracking, and CMDB CI mapping.
  * **Microsoft Intune & Device Telemetry MCP Agent**: Executes consent-gated, read-only diagnostic queries directly on user laptops (proxy configurations, socket locks, cert bundles) for zero-screen-share troubleshooting.
* **Google Gemini 768-dim Embeddings (`gemini-embedding-001`)**:
  * Dense neural vectors computed via Matryoshka Representation Learning (`outputDimensionality: 768`).
  * Persisted in Neon Serverless PostgreSQL `pgvector(768)` with sub-5ms cosine similarity (`<=>`).
* **Groq Ultra-Fast LPU Cloud Inference**:
  * Powered by `openai/gpt-oss-20b` running on Groq LPUs, delivering complete structured guidance in **~1.2 seconds**.
* **Native In-Memory Session Cache (Zero Redis Required)**:
  * Pure Python RAM dictionary store with sub-millisecond access (`<0.01ms`), automatic TTL expiration purge for FAQ deduplication, user turn histories, and rate-limiting.
* **Dual-Port Portal Isolation**:
  * **Port 5173 (`npm run dev`)**: Clean, distraction-free End-User Support Chat interface with instant access categories and discrete admin portal redirect.
  * **Port 5174 (`npm run dev:admin`)**: Dedicated Admin Operations Console for incident triage, reasoning traces, KB curation, telemetry, and settings.
* **Pre-Persistence PII & Secret Redaction**: User messages containing email addresses (`[REDACTED_EMAIL]`), live API keys (`sk-...`), passwords, or access tokens are sanitized **before** being written to database events.
* **Sliding-Window Rate Limiting**: Built-in IP sliding-window middleware (`RateLimitMiddleware`) restricting client bursts to **60 requests/minute per IP** (HTTP 429).

---

## 🚨 NEW: Autonomous Incident Lifecycle & Live SLA Tracker

The platform now features a dedicated **Incident & SLA Tracker** console for SRE leads and resolvers:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   INCIDENT LIFECYCLE STATE MACHINE                     │
├─────────────┬─────────────────┬────────────────┬──────────────┬────────┤
│ 1. REPORTED │ 2.INVESTIGATING │ 3. MITIGATING  │ 4. RESOLVED  │ 5. RCA │
└─────────────┴─────────────────┴────────────────┴──────────────┴────────┘
```

### 1. Live Severity-Based SLA Timers
* **Sev 1:** 15m Response / 60m Resolution Target (`HEALTHY` ➔ `AT_RISK` ➔ `BREACHED`).
* **Sev 2:** 30m Response / 4h Resolution Target.
* **Sev 3:** 2h Response / 24h Resolution Target.
* **Sev 4:** 8h Response / 72h Resolution Target.
* Active visual countdown timer and percentage progress bar tracking SLA consumption in real-time.

### 2. Interactive Lifecycle Stepper
* Support engineers can advance incidents through discrete lifecycle milestones (`Reported` ➔ `Investigating` ➔ `Mitigating` ➔ `Resolved`).
* Every state transition logs an immutable milestone event into PostgreSQL audit history.

### 3. Automated AI Root Cause Analysis (RCA) Postmortem Generator
* With 1-click, the platform calls **Groq LPU** to synthesize a complete **Blameless Postmortem Document**:
  1. **Executive Incident Summary** (Impact, duration, affected systems).
  2. **Timeline of Key Milestones** (Detection, triage, mitigation).
  3. **Root Cause Analysis (5-Whys Methodology)**.
  4. **Immediate Resolution & Workaround Applied**.
  5. **Preventative Action Items** (Monitoring alerts, runbook updates, CI/CD health checks).
* Integrated 1-click copy for sharing directly in Slack, Microsoft Teams, or ServiceNow ticket work notes.

### 4. Live REST Endpoints:
```bash
# Get all tracked incidents enriched with SLA metrics
curl "http://127.0.0.1:8000/api/incidents/tracker"

# Provision a manual production outage / incident with auto SLA & ServiceNow INC ID
curl -X POST "http://127.0.0.1:8000/api/incidents/create" \
  -H "Content-Type: application/json" \
  -d '{"summary": "Production Redis OOMKilled", "user_description": "Primary cache pod restarting", "product": "Kubernetes", "severity": "Sev 1"}'

# Advance an incident's lifecycle stage
curl -X POST "http://127.0.0.1:8000/api/incidents/CASE-BA776E20/lifecycle" \
  -H "Content-Type: application/json" \
  -d '{"stage": "MITIGATING", "note": "Restarted affected worker pod"}'

# Generate AI RCA Postmortem
curl -X POST "http://127.0.0.1:8000/api/incidents/CASE-BA776E20/rca"
```

---

## 🏗️ End-to-End System Architecture

```
                                 ┌─────────────────────────┐
                                 │ Enterprise Engineers    │
                                 │ Software, DevOps, IT    │
                                 └────────────┬────────────┘
                                              │
                                              ▼
                             ┌─────────────────────────────────┐
                             │    Microsoft Entra ID (SSO)     │
                             │   OAuth 2.0 PKCE Authorization  │
                             └────────────────┬────────────────┘
                                              │
                     ┌────────────────────────┴────────────────────────┐
                     │                                                 │
                     ▼ (Port 5173)                                     ▼ (Port 5174)
       ┌───────────────────────────┐                     ┌───────────────────────────┐
       │   End-User Chat (Emma)    │                     │    Admin Console Portal   │
       │   ashutosh@techashu.tech  │                     │    admin@techashu.tech    │
       │  - Zero Technical Clutter │                     │  - Operations Dashboard   │
       │  - Real-Time SSE Stream   │                     │  - Incident SLA Tracker   │
       │  - Step-by-Step SOP Cards │                     │  - Resolver Workbench     │
       │  - 1-Click Human Handoff  │                     │  - Knowledge SOP Hub      │
       │  - Link to Admin Portal   │                     │  - Performance Telemetry  │
       └─────────────┬─────────────┘                     └─────────────┬─────────────┘
                     │                                                 │
                     └────────────────────────┬────────────────────────┘
                                              │
                                              ▼
                               ┌─────────────────────────────┐
                               │   FastAPI Backend Server    │
                               │  - Rate Limiter (60 req/m)  │
                               │  - PII & Secret Sanitizer   │
                               │  - Pydantic Logfire OTel    │
                               │  - Real-Time SSE Streaming  │
                               │  - Synchronous /query API   │
                               │  - Incident Tracking API    │
                               └──────────────┬──────────────┘
                                              │
                     ┌────────────────────────┴────────────────────────┐
                     ▼                                                 ▼
       ┌───────────────────────────┐                     ┌───────────────────────────┐
       │   Neon Cloud PostgreSQL   │                     │  Native In-Memory Cache   │
       │  - Redacted Case Events   │                     │  - Sub-millisecond RAM    │
       │  - pgvector(768) HNSW     │                     │  - Zero Redis Daemon      │
       │  - 10 Approved SOP Runs   │                     │  - TTL FAQ Deduplication  │
       └───────────────────────────┘                     └───────────────────────────┘
                                              │
                                              ▼
                      ┌───────────────────────────────────────────────┐
                      │      LangGraph Enterprise Agentic RAG         │
                      │                                               │
                      │  1. Planner Node                              │
                      │     Intent Gating & Single Clarification      │
                      │                                               │
                      │  2. Retriever Node (Hybrid Search)            │
                      │     Neon pgvector(768) + Lexical BM25         │
                      │                                               │
                      │  3. Reranker Node (Neural Cross-Encoder)      │
                      │     Jina AI API with Safe Hybrid Fallback     │
                      │                                               │
                      │  4. Responder Node (Emma Persona)             │
                      │     Structured Markdown & SOP Article Citations│
                      │                                               │
                      │  5. LangGraph MemorySaver                     │
                      │     Thread-Checkpointed Conversation Memory   │
                      └───────────────────────┬───────────────────────┘
                                              │
                      ┌───────────────────────┴───────────────────────┐
                      ▼                                               ▼
       ┌───────────────────────────────┐             ┌───────────────────────────────┐
       │  Runtime LLM Hot-Swap Engine  │             │   Phase 2 MCP Tool Layer      │
       │  • Groq LPU (gpt-oss-20b)     │             │  • ServiceNow MCP Server      │
       │  • Google Gemini 1.5 Flash    │             │    - Auto Ticket Lifecycle    │
       │  • OpenAI gpt-4o-mini         │             │  • Microsoft Intune MCP Agent │
       │  • Logfire & LangSmith Trace  │             │    - Local Device Diagnostics │
       └───────────────────────────────┘             └───────────────────────────────┘
```

---

## ⚡ Enterprise Agentic RAG (LangGraph StateGraph & /query)

The system implements a state-of-the-art cyclic agentic architecture using **LangGraph**:

```
User Query ──► [Planner Node] ──┬─► (Conversational) ──► [Responder Node] ─────────► Final Output
                                │
                                └─► (Technical) ──────► [Retriever Node] (Neon pgvector 768)
                                                             │
                                                             ▼
                                                        [Reranker Node] (Jina AI Cross-Encoder)
                                                             │
                                                             ▼
                                                        [Responder Node] (Emma Persona)
                                                             │
                                                             ▼
                                                        [MemorySaver] (Checkpointed Thread State)
```

---

## 🔌 Phase 2 Evolution: Model Context Protocol (MCP)

To expand Emma from an informational advisor into an autonomous resolver, the platform integrates Anthropic's open standard **Model Context Protocol (MCP)**:

### 1. ServiceNow MCP Server
* **Autonomous Ticket Creation**: When an issue is unresolvable or classified as Sev-1/Sev-2, Emma calls the ServiceNow MCP tool.
* **Bi-Directional State Sync**: Reads incident updates, records resolution notes, and synchronizes SLA clocks automatically.
* **CMDB Configuration Item (CI) Mapping**: Automatically associates incidents with affected enterprise services.

### 2. Microsoft Intune & Device Telemetry MCP Agent
* **Zero-Screen-Share Troubleshooting**: Allows Emma to safely diagnose client-side workstation issues on managed employee laptops without requiring slow remote desktop takeovers.
* **Read-Only Whitelisted Diagnostics**:
  * Inspects system environment variables (e.g., `HTTP_PROXY`, `NO_PROXY`).
  * Verifies local developer daemon sockets (Docker pipe, Zed editor CLI).
  * Validates corporate SSL root CA certificates and port bindings.
* **Consent-Gated Execution**: Every endpoint probe requires explicit user confirmation in the chat interface before firing.

---

## 👥 Two Fully Separated Portals (Port 5173 & Port 5174)

### 1. End-User Support Portal (`http://localhost:5173`)
* **Launch Command**: `npm run dev`
* **Audience**: All employees needing support across workstations, developer tools, cloud infrastructure, and APIs.
* **Experience**:
  * Clean, distraction-free conversational UI.
  * Real-Time SSE Stream with token-by-token output.
  * 1-Click answer copying & human specialist handoff.

### 2. Admin Operations Console (`http://localhost:5174`)
* **Launch Command**: `npm run dev:admin`
* **Audience**: SRE leads, resolvers, knowledge base curators, and platform administrators.
* **Capabilities**:
  * **Operations Dashboard**: Real-time KPI counters (active cases, containment rate, CSAT, Sev 1 incidents).
  * **NEW: Incident & SLA Tracker**: Real-time SLA countdowns, health badges, lifecycle stepper, and AI Postmortem (RCA) generation.
  * **Resolver Workbench**: Live incident queue, queue filtering, and manual assignment.
  * **Knowledge SOP Hub**: View, edit, and approve knowledge articles with automated vector re-indexing.
  * **Runtime Provider Switching**: Hot-swap between Groq, Gemini, and OpenAI without restarting the server.

---

## 🚀 Quick Start & Installation Guide

### Prerequisites
* **Python**: 3.10+ (64-bit)
* **Node.js**: 18+ & npm
* **PostgreSQL**: Neon Serverless Cloud account or local PostgreSQL

### 1. Clone & Configure Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # On Windows

pip install -r requirements.txt
cp .env.example .env
```

### 2. Configure Environment Variables (`backend/.env`)
```ini
LLM_PROVIDER=groq

# Groq LPU Inference (Recommended)
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b

# Google Gemini (768-dim Embeddings)
GEMINI_API_KEY=your_gemini_api_key

# Neon PostgreSQL Serverless
DATABASE_URL=postgresql://user:password@ep-...neon.tech/neondb?sslmode=require

# Observability
LOGFIRE_TOKEN=your_logfire_token
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
LANGCHAIN_PROJECT=CloudPulse-DevOps-Hub

# Caching (Pure In-Memory)
FAQ_CACHE_TTL=3600
```

### 3. Launch Backend Server
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 4. Launch Frontend Portals
```bash
cd frontend
npm install

# Terminal 1: Launch End-User Portal (Port 5173)
npm run dev:user

# Terminal 2: Launch Admin Console (Port 5174)
npm run dev:admin
```

---

## 🧪 Running Automated Tests & Benchmarks

Run the backend test suite verifying LangGraph StateGraph, MemorySaver persistence, Jina reranker fallback, and the `/query` endpoint, plus frontend lint & production build checks:

```bash
# Backend
cd backend
.\venv\Scripts\python.exe -m unittest tests/test_rag_graph.py -v

# Frontend
cd frontend
npm run lint
npm run build
```

---

## 📚 Approved Knowledge Base SOP Runbooks

The system is seeded with 8 authoritative CloudPulse SRE runbooks (`SOP-*`) embedded in Neon PostgreSQL (`pgvector(768)`), alongside legacy enterprise AI onboarding SOPs (`KB-*`):

| Article ID | Title | Product | Category |
|:---|:---|:---|:---|
| `SOP-K8S-CRASHLOOP-001` | Kubernetes Pod CrashLoopBackOff & OOMKilled (Exit Code 137) — Diagnosis & Resolution | Kubernetes | Container / SRE |
| `SOP-DOCKER-SOCK-002` | Docker Socket Permission Denied (`/var/run/docker.sock`) — Resolution Runbook | Docker | Container / SRE |
| `SOP-AWS-IAM-STS-003` | AWS STS AssumeRole Token Expiration & Cross-Account IAM Policy Errors | AWS Cloud | Access / IAM |
| `SOP-TF-STATE-LOCK-004` | Terraform DynamoDB State Lock — Diagnosis & Safe Resolution | Terraform | Infrastructure / Deployment |
| `SOP-GHA-RUNNER-005` | GitHub Actions Self-Hosted Runner Offline & Docker-in-Docker Failures | GitHub Actions | CI/CD Pipeline |
| `SOP-PROXY-CERT-006` | Corporate Proxy SSL Handshake Failure & Zscaler CA Bundle Injection | Developer Tools | Network / Proxy |
| `SOP-K8S-INGRESS-007` | Kubernetes Ingress 502/504 Gateway Errors & Readiness Probe Failures | Kubernetes | Container / SRE |
| `SOP-AZURE-SP-008` | Azure Service Principal Secret Expiration & Key Vault Access Issues | Azure DevOps | Access / IAM |

---

## 📄 License & Governance

Internal Enterprise Proprietary Software. All rights reserved.  
Compliant with Corporate Information Security, IAM Data Governance, and Model Context Protocol (MCP) Standards.