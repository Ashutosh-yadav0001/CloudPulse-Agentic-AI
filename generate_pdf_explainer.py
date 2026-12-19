import os
import subprocess

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>CloudPulse — Autonomous Enterprise Technical Support Engineering Platform</title>
<style>
  @page {
    size: A4;
    margin: 11mm 13mm 11mm 13mm;
  }
  * {
    box-sizing: border-box;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #1e293b;
    background: #ffffff;
    line-height: 1.42;
    font-size: 10.8px;
    margin: 0;
    padding: 0;
  }
  .page-break {
    page-break-after: always;
    break-after: page;
  }

  /* Header Bar */
  .header-card {
    background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 55%, #312e81 100%);
    color: #ffffff;
    padding: 18px 22px;
    border-radius: 9px;
    margin-bottom: 14px;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15);
  }
  .header-title {
    font-size: 21px;
    font-weight: 800;
    letter-spacing: -0.5px;
    margin: 0 0 5px 0;
    color: #38bdf8;
  }
  .header-subtitle {
    font-size: 11.5px;
    color: #cbd5e1;
    margin: 0 0 10px 0;
    max-width: 820px;
    line-height: 1.4;
  }
  .badge-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .badge {
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.2);
    color: #e0e7ff;
    padding: 2.5px 8px;
    border-radius: 9999px;
    font-size: 9px;
    font-weight: 600;
  }
  .badge-highlight {
    background: #0284c7;
    border-color: #38bdf8;
    color: #ffffff;
  }
  .badge-roadmap {
    background: #7c3aed;
    border-color: #a78bfa;
    color: #ffffff;
  }

  /* Section Styling */
  .section-title {
    font-size: 13.5px;
    font-weight: 700;
    color: #0f172a;
    border-bottom: 2px solid #e2e8f0;
    padding-bottom: 4px;
    margin: 14px 0 9px 0;
    display: flex;
    align-items: center;
    gap: 7px;
  }
  .section-title .icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 19px;
    height: 19px;
    background: #e0e7ff;
    color: #4338ca;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 800;
  }

  /* Two Column Grid */
  .grid-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 11px;
    margin-bottom: 10px;
  }
  .grid-3 {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 9px;
    margin-bottom: 10px;
  }

  /* Cards */
  .card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 7px;
    padding: 9px 11px;
  }
  .card-header {
    font-weight: 700;
    color: #1e293b;
    font-size: 10.5px;
    margin-bottom: 4px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .card-body {
    font-size: 9.8px;
    color: #334155;
  }

  /* Highlights Box */
  .callout-box {
    background: #f0fdf4;
    border-left: 4px solid #16a34a;
    padding: 7px 11px;
    border-radius: 0 6px 6px 0;
    margin-bottom: 10px;
    font-size: 10px;
    color: #166534;
    line-height: 1.4;
  }
  .callout-box-blue {
    background: #f0f9ff;
    border-left: 4px solid #0284c7;
    color: #075985;
  }
  .callout-box-purple {
    background: #faf5ff;
    border-left: 4px solid #9333ea;
    color: #581c87;
  }

  /* Tables */
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0;
    font-size: 9.6px;
  }
  th {
    background: #f1f5f9;
    color: #334155;
    text-align: left;
    padding: 5px 7px;
    font-weight: 700;
    border: 1px solid #cbd5e1;
  }
  td {
    padding: 4.5px 7px;
    border: 1px solid #e2e8f0;
    color: #334155;
  }
  tr:nth-child(even) td {
    background: #f8fafc;
  }

  /* Code tags */
  code {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    background: #f1f5f9;
    color: #b91c1c;
    padding: 1px 3.5px;
    border-radius: 3px;
    font-size: 9px;
    border: 1px solid #e2e8f0;
  }

  /* Vector SVG Diagrams Styling */
  .diagram-container {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 10px;
    margin: 8px 0 12px 0;
    text-align: center;
  }
  svg {
    max-width: 100%;
    height: auto;
  }

  /* Metric KPI Block */
  .kpi-container {
    display: flex;
    gap: 7px;
    margin-bottom: 11px;
  }
  .kpi-card {
    flex: 1;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-top: 3px solid #3b82f6;
    border-radius: 6px;
    padding: 7px 8px;
    text-align: center;
  }
  .kpi-val {
    font-size: 16px;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 1px;
  }
  .kpi-label {
    font-size: 8.5px;
    color: #64748b;
    text-transform: uppercase;
    font-weight: 600;
  }

  ul, ol {
    margin: 3px 0 5px 16px;
    padding: 0;
  }
  li {
    margin-bottom: 2.5px;
  }
</style>
</head>
<body>

<!-- PAGE 1: TITLE, SCOPE & HIGH-LEVEL ARCHITECTURE -->
<div class="header-card">
  <div class="header-title">CloudPulse — Autonomous Enterprise Technical Support Platform</div>
  <div class="header-subtitle">
    Comprehensive, end-to-end Technical Support Engineering ecosystem designed to automate and resolve the full spectrum of enterprise technical incidents—ranging from Developer Tooling & Workstation Environments to Cloud Infrastructure, Kubernetes, and Enterprise APIs.
  </div>
  <div class="badge-row">
    <span class="badge badge-highlight">Full-Spectrum Technical Support</span>
    <span class="badge badge-highlight">Live SLA &amp; Incident Tracker</span>
    <span class="badge">LangGraph StateGraph</span>
    <span class="badge">FastAPI Asynchronous Gateway</span>
    <span class="badge">Neon PostgreSQL pgvector(768)</span>
    <span class="badge">Groq LPU (~1.2s TTFT)</span>
    <span class="badge">Jina AI Cross-Encoder</span>
    <span class="badge badge-roadmap">Phase 2: ServiceNow (MCP)</span>
    <span class="badge badge-roadmap">Phase 2: Intune Device Agent (MCP)</span>
  </div>
</div>

<div class="callout-box callout-box-purple">
  <strong>Broad Platform Scope:</strong> CloudPulse is <em>not</em> restricted to routine Tier-1 tickets. It is engineered as a universal <strong>Technical Support Engineering Platform</strong> that autonomously resolves workstation network issues, container runtime locks, developer authentication, and cloud infrastructure failures—escalating only truly novel edge cases to senior staff engineers.
</div>

<div class="kpi-container">
  <div class="kpi-card" style="border-top-color: #10b981;">
    <div class="kpi-val">~1.2s</div>
    <div class="kpi-label">End-to-End Latency (Groq LPU)</div>
  </div>
  <div class="kpi-card" style="border-top-color: #6366f1;">
    <div class="kpi-val">Multi-Agent</div>
    <div class="kpi-label">Supervisor & Agentic Pipeline</div>
  </div>
  <div class="kpi-card" style="border-top-color: #0ea5e9;">
    <div class="kpi-val">768 Dims</div>
    <div class="kpi-label">pgvector Cosine Search (&lt;=&gt;)</div>
  </div>
  <div class="kpi-card" style="border-top-color: #8b5cf6;">
    <div class="kpi-val">MCP Ready</div>
    <div class="kpi-label">ServiceNow & Intune Roadmap</div>
  </div>
  <div class="kpi-card" style="border-top-color: #ec4899;">
    <div class="kpi-val">Zero Leaks</div>
    <div class="kpi-label">Pre-Persistence PII Scrubbing</div>
  </div>
</div>

<div class="section-title"><span class="icon">1</span> End-to-End System Architecture (Current + MCP Phase)</div>

<div class="diagram-container">
  <svg viewBox="0 0 880 325" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="gradHeader" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#1e293b"/>
        <stop offset="100%" stop-color="#334155"/>
      </linearGradient>
      <linearGradient id="gradGateway" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#0284c7"/>
        <stop offset="100%" stop-color="#0369a1"/>
      </linearGradient>
      <linearGradient id="gradMCP" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#7c3aed"/>
        <stop offset="100%" stop-color="#5b21b6"/>
      </linearGradient>
      <filter id="shadow" x="-5%" y="-5%" width="110%" height="115%">
        <feDropShadow dx="0" dy="2" stdDeviation="3" flood-opacity="0.1"/>
      </filter>
    </defs>

    <!-- Users Layer -->
    <rect x="270" y="6" width="340" height="36" rx="6" fill="url(#gradHeader)" filter="url(#shadow)"/>
    <text x="440" y="29" fill="#ffffff" font-size="11" font-weight="700" text-anchor="middle">Software & Systems Engineers across Enterprise</text>

    <!-- Arrow down to Portals -->
    <path d="M 440 42 L 440 64" stroke="#64748b" stroke-width="2"/>
    
    <!-- Portal 5173 -->
    <rect x="50" y="66" width="350" height="50" rx="6" fill="#f0f9ff" stroke="#0284c7" stroke-width="1.5"/>
    <text x="225" y="86" fill="#0369a1" font-size="10.5" font-weight="700" text-anchor="middle">End-User Support Portal (Port 5173)</text>
    <text x="225" y="103" fill="#475569" font-size="8.5" text-anchor="middle">Conversational Emma • Real-Time SSE Stream • 1-Click Human Handoff</text>

    <!-- Portal 5174 -->
    <rect x="480" y="66" width="350" height="50" rx="6" fill="#fdf4ff" stroke="#a855f7" stroke-width="1.5"/>
    <text x="655" y="86" fill="#7e22ce" font-size="10.5" font-weight="700" text-anchor="middle">Admin & SRE Operations Console (Port 5174)</text>
    <text x="655" y="103" fill="#475569" font-size="8.5" text-anchor="middle">Resolver Workbench • KB Curation • Telemetry • Runtime Provider Hot-Swap</text>

    <!-- Down to Gateway -->
    <path d="M 225 116 L 225 138 L 440 138" stroke="#0284c7" stroke-width="1.5" fill="none"/>
    <path d="M 655 116 L 655 138 L 440 138" stroke="#a855f7" stroke-width="1.5" fill="none"/>
    <path d="M 440 138 L 440 148" stroke="#0f172a" stroke-width="2"/>

    <!-- API Gateway Box -->
    <rect x="50" y="150" width="780" height="40" rx="6" fill="url(#gradGateway)" filter="url(#shadow)"/>
    <text x="440" y="167" fill="#ffffff" font-size="11" font-weight="700" text-anchor="middle">FastAPI Application Gateway & Enterprise Security Ingress</text>
    <text x="440" y="181" fill="#e0f2fe" font-size="9" text-anchor="middle">Sliding-Window Rate Limiter (60 req/m) • Pre-Persistence PII & Secret Redaction • In-Memory Cache (&lt;0.01ms)</text>

    <!-- Down to Core & MCP -->
    <path d="M 240 190 L 240 214" stroke="#64748b" stroke-width="2"/>
    <path d="M 640 190 L 640 214" stroke="#64748b" stroke-width="2"/>

    <!-- LangGraph Agentic Box -->
    <rect x="50" y="216" width="380" height="96" rx="6" fill="#f8fafc" stroke="#4f46e5" stroke-width="1.5"/>
    <text x="240" y="235" fill="#312e81" font-size="10.5" font-weight="700" text-anchor="middle">Current Core: LangGraph StateGraph Engine</text>
    <text x="240" y="250" fill="#4338ca" font-size="9" text-anchor="middle">1. Planner ➔ 2. Retriever ➔ 3. Reranker ➔ 4. Responder</text>
    <text x="240" y="266" fill="#64748b" font-size="8.5" text-anchor="middle">Neon PostgreSQL pgvector(768) + Jina AI Cross-Encoder</text>
    <text x="240" y="280" fill="#047857" font-size="8.5" font-weight="600" text-anchor="middle">Groq LPU (~1.2s Turn) • MemorySaver Checkpointing</text>
    <text x="240" y="296" fill="#2563eb" font-size="8" text-anchor="middle">Pydantic Logfire US Cloud & LangSmith Tracing</text>

    <!-- Model Context Protocol (MCP) Roadmap Box -->
    <rect x="450" y="216" width="380" height="96" rx="6" fill="#faf5ff" stroke="#7c3aed" stroke-width="1.5"/>
    <text x="640" y="235" fill="#581c87" font-size="10.5" font-weight="700" text-anchor="middle">Phase 2 Evolution: Model Context Protocol (MCP)</text>
    <text x="640" y="252" fill="#7c3aed" font-size="9" font-weight="600" text-anchor="middle">1. ServiceNow MCP Server</text>
    <text x="640" y="266" fill="#4b5563" font-size="8" text-anchor="middle">Autonomous Ticket Creation, Real-Time Tracing & SLA Sync</text>
    <text x="640" y="282" fill="#7c3aed" font-size="9" font-weight="600" text-anchor="middle">2. Microsoft Intune & Device Telemetry MCP Agent</text>
    <text x="640" y="296" fill="#4b5563" font-size="8" text-anchor="middle">Live Endpoint Queries on User Laptops (Proxies, Ports, Certs, Daemons)</text>
  </svg>
</div>

<div class="grid-2">
  <div class="card">
    <div class="card-header"><span>🏢 Dual-Port Separation (5173 vs 5174)</span></div>
    <div class="card-body">
      <ul>
        <li><strong>Port 5173 (End-User Portal):</strong> Pristine, employee-friendly conversational UI. Completely hides backend token costs, trace spans, and internal server topologies.</li>
        <li><strong>Port 5174 (Admin Operations Console):</strong> Full SRE workbench with live case reassignment, knowledge SOP editing, Pydantic Logfire spans, and runtime LLM provider switching.</li>
      </ul>
    </div>
  </div>

  <div class="card">
    <div class="card-header"><span>🔒 Pre-Persistence Guardrails & Privacy</span></div>
    <div class="card-body">
      <ul>
        <li><strong>Secret Sanitization:</strong> Ingress regex masks <code>sk-...</code> API keys, Bearer tokens, and corporate emails before serializing to Neon PostgreSQL.</li>
        <li><strong>Jailbreak Defense:</strong> Blocks adversarial prompt injection attempts (<em>"ignore previous instructions"</em>) and flags them as Sev-1 security events.</li>
      </ul>
    </div>
  </div>
</div>

<div class="page-break"></div>

<!-- PAGE 2: AGENTIC RAG & PHASE 2 MCP ROADMAP -->
<div class="section-title"><span class="icon">2</span> The 4-Node LangGraph Agentic RAG Pipeline</div>

<div class="callout-box callout-box-blue">
  <strong>Why Agentic RAG Beats Naive RAG:</strong> Naive RAG always executes vector searches even on casual greetings. CloudPulse uses a cyclic <strong>LangGraph StateGraph</strong> with dynamic <strong>Intent Gating</strong>: casual turns bypass the database completely, ambiguous queries trigger a single focused clarification question, and technical queries run hybrid vector retrieval and neural re-ranking.
</div>

<div class="diagram-container">
  <svg viewBox="0 0 880 190" xmlns="http://www.w3.org/2000/svg">
    <!-- User Input -->
    <rect x="20" y="75" width="130" height="40" rx="6" fill="#1e293b"/>
    <text x="85" y="94" fill="#ffffff" font-size="9.5" font-weight="700" text-anchor="middle">User Question</text>
    <text x="85" y="107" fill="#94a3b8" font-size="8" text-anchor="middle">via REST / SSE Stream</text>

    <!-- Arrow to Planner -->
    <line x1="150" y1="95" x2="190" y2="95" stroke="#0f172a" stroke-width="2"/>
    <polygon points="190,92 196,95 190,98" fill="#0f172a"/>

    <!-- Planner Node -->
    <rect x="196" y="60" width="140" height="70" rx="6" fill="#e0e7ff" stroke="#4338ca" stroke-width="1.5"/>
    <text x="266" y="79" fill="#312e81" font-size="10.5" font-weight="700" text-anchor="middle">1. Planner Node</text>
    <text x="266" y="93" fill="#4338ca" font-size="8" text-anchor="middle">Intent Classification</text>
    <text x="266" y="106" fill="#64748b" font-size="7.5" text-anchor="middle">Conversational vs Technical</text>
    <text x="266" y="118" fill="#64748b" font-size="7.5" text-anchor="middle">Single Clarification Gating</text>

    <!-- Conversational Bypass -->
    <path d="M 266 60 L 266 22 L 700 22 L 700 60" stroke="#10b981" stroke-width="2" stroke-dasharray="4,4" fill="none"/>
    <text x="480" y="17" fill="#047857" font-size="8" font-weight="600" text-anchor="middle">Conversational Bypass (Zero Database Retrieval)</text>

    <!-- Arrow to Retriever -->
    <line x1="336" y1="95" x2="368" y2="95" stroke="#4338ca" stroke-width="2"/>
    <polygon points="368,92 374,95 368,98" fill="#4338ca"/>

    <!-- Retriever Node -->
    <rect x="374" y="60" width="130" height="70" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
    <text x="439" y="79" fill="#065f46" font-size="10.5" font-weight="700" text-anchor="middle">2. Retriever Node</text>
    <text x="439" y="93" fill="#047857" font-size="8" text-anchor="middle">Hybrid Search</text>
    <text x="439" y="106" fill="#64748b" font-size="7.5" text-anchor="middle">Neon pgvector 768-dim</text>
    <text x="439" y="118" fill="#64748b" font-size="7.5" text-anchor="middle">BM25 Keyword Matching</text>

    <!-- Arrow to Reranker -->
    <line x1="504" y1="95" x2="528" y2="95" stroke="#059669" stroke-width="2"/>
    <polygon points="528,92 534,95 528,98" fill="#059669"/>

    <!-- Reranker Node -->
    <rect x="534" y="60" width="130" height="70" rx="6" fill="#fff7ed" stroke="#ea580c" stroke-width="1.5"/>
    <text x="599" y="79" fill="#9a3412" font-size="10.5" font-weight="700" text-anchor="middle">3. Reranker Node</text>
    <text x="599" y="93" fill="#c2410c" font-size="8" text-anchor="middle">Jina AI Cross-Encoder</text>
    <text x="599" y="106" fill="#64748b" font-size="7.5" text-anchor="middle">Joint Relevance Scoring</text>
    <text x="599" y="118" fill="#64748b" font-size="7.5" text-anchor="middle">Filters False Positives</text>

    <!-- Arrow to Responder -->
    <line x1="664" y1="95" x2="688" y2="95" stroke="#ea580c" stroke-width="2"/>
    <polygon points="688,92 694,95 688,98" fill="#ea580c"/>

    <!-- Responder Node -->
    <rect x="694" y="60" width="165" height="70" rx="6" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.5"/>
    <text x="776" y="79" fill="#14532d" font-size="10.5" font-weight="700" text-anchor="middle">4. Responder Node</text>
    <text x="776" y="93" fill="#166534" font-size="8" text-anchor="middle">Emma Persona Synthesis</text>
    <text x="776" y="106" fill="#64748b" font-size="7.5" text-anchor="middle">Groq LPU (~1.2s Turn)</text>
    <text x="776" y="118" fill="#15803d" font-size="7.5" font-weight="600" text-anchor="middle">Cites Verified SOP IDs</text>

    <!-- Checkpointer Bottom Box -->
    <rect x="374" y="144" width="290" height="32" rx="5" fill="#f8fafc" stroke="#64748b" stroke-dasharray="3,3"/>
    <text x="519" y="164" fill="#334155" font-size="8.5" font-weight="600" text-anchor="middle">LangGraph MemorySaver (Checkpointed thread_id State)</text>
  </svg>
</div>

<div class="section-title"><span class="icon">3</span> Technical Architecture Matrix: Current Core & Phase 2 MCP</div>

<table>
  <thead>
    <tr>
      <th style="width: 20%;">Component / Agent</th>
      <th style="width: 18%;">Status & Protocol</th>
      <th style="width: 42%;">Technical Responsibilities & Capabilities</th>
      <th style="width: 20%;">Implementation Scope</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>1. Supervisor Agent (Emma)</strong></td>
      <td><span style="color:#059669; font-weight:700;">Live (Current)</span></td>
      <td>Conversation lifecycle owner, intent triage, single clarifying question gating, step-by-step guidance.</td>
      <td>Universal Technical Support across all engineering domains.</td>
    </tr>
    <tr>
      <td><strong>2. LangGraph StateGraph Engine</strong></td>
      <td><span style="color:#059669; font-weight:700;">Live (Current)</span></td>
      <td>Stateful cyclic reasoning machine (Planner ➔ Retriever ➔ Reranker ➔ Responder) with thread checkpointing.</td>
      <td>Grounded runbook synthesis with zero hallucinations.</td>
    </tr>
    <tr>
      <td><strong>3. Knowledge Retrieval Engine</strong></td>
      <td><span style="color:#059669; font-weight:700;">Live (Current)</span></td>
      <td>Hybrid vector retrieval over Neon PostgreSQL <code>pgvector(768)</code> using cosine distance (<code>&lt;=&gt;</code>) and BM25 keywords.</td>
      <td>Authoritative enterprise SOP and runbook database.</td>
    </tr>
    <tr>
      <td><strong>4. Security Guardrail Agent</strong></td>
      <td><span style="color:#059669; font-weight:700;">Live (Current)</span></td>
      <td>Pre-persistence credential inspection; masks API keys (<code>sk-...</code>), bearer tokens, and corporate emails.</td>
      <td>Enterprise data loss prevention & prompt injection defense.</td>
    </tr>
    <tr>
      <td><strong>5. Incident &amp; SLA Tracker + AI RCA</strong></td>
      <td><span style="color:#059669; font-weight:700;">Live (Current)</span></td>
      <td>Live SLA countdown timers (Sev 1–4), manual outage provisioning (<code>/api/incidents/create</code>), lifecycle state stepper, ServiceNow <code>INC00...</code> correlation, and 1-click Groq LPU AI Blameless Postmortem RCA generation.</td>
      <td>End-to-end SRE incident management &amp; automated postmortems.</td>
    </tr>
    <tr style="background: #faf5ff;">
      <td><strong>6. ServiceNow Integration Agent</strong></td>
      <td><span style="color:#7c3aed; font-weight:700;">Phase 2 (MCP)</span></td>
      <td><strong>Model Context Protocol (MCP) Server:</strong> Autonomous ticket creation, bi-directional state sync, SLA clock tracking, and CMDB CI mapping.</td>
      <td>Standardized, protocol-level ITSM lifecycle management.</td>
    </tr>
    <tr style="background: #faf5ff;">
      <td><strong>7. Endpoint Device Agent (Intune)</strong></td>
      <td><span style="color:#7c3aed; font-weight:700;">Phase 2 (MCP)</span></td>
      <td><strong>Model Context Protocol (MCP) Client:</strong> Executes live diagnostic queries on user laptops (proxy variables, corporate certs, socket locks, daemons).</td>
      <td>Zero-friction client-side debugging without remote desktop takeovers.</td>
    </tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- PAGE 3: TECHNICAL INNOVATIONS & REVISED INTERVIEW STORY -->
<div class="section-title"><span class="icon">4</span> Key Technical Decisions & Innovations</div>

<div class="grid-2">
  <div class="card">
    <div class="card-header"><span>⚡ Groq LPU vs Standard Cloud LLMs</span></div>
    <div class="card-body">
      <table>
        <tr>
          <th>Metric</th>
          <th>Groq LPU (Ours)</th>
          <th>Standard OpenAI</th>
        </tr>
        <tr>
          <td>Time-to-First-Token</td>
          <td><strong>&lt; 400ms</strong></td>
          <td>1,200ms - 2,500ms</td>
        </tr>
        <tr>
          <td>Total Turn Duration</td>
          <td><strong>~1.2 seconds</strong></td>
          <td>4.5s - 7.0 seconds</td>
        </tr>
        <tr>
          <td>Throughput</td>
          <td><strong>250+ tokens/sec</strong></td>
          <td>40-70 tokens/sec</td>
        </tr>
      </table>
      <div style="font-size: 8.8px; color: #64748b; margin-top: 3px;">
        *Eliminates chat lag, providing instantaneous developer feedback during active outages.
      </div>
    </div>
  </div>

  <div class="card">
    <div class="card-header"><span>💾 In-Memory Cache vs Redis Infrastructure</span></div>
    <div class="card-body">
      <table>
        <tr>
          <th>Feature</th>
          <th>Pure RAM Store (Ours)</th>
          <th>External Redis</th>
        </tr>
        <tr>
          <td>Lookup Latency</td>
          <td><strong>&lt; 0.01ms (RAM)</strong></td>
          <td>1.5ms - 5ms (Network)</td>
        </tr>
        <tr>
          <td>Dependencies</td>
          <td><strong>Zero Daemons</strong></td>
          <td>Requires external service</td>
        </tr>
        <tr>
          <td>Memory Safety</td>
          <td><strong>Auto-TTL Purge</strong></td>
          <td>Eviction policies needed</td>
        </tr>
      </table>
      <div style="font-size: 8.8px; color: #64748b; margin-top: 3px;">
        *Zero infrastructure overhead, eliminating Windows localhost connection delays.
      </div>
    </div>
  </div>
</div>

<div class="section-title"><span class="icon">5</span> The Updated Interview Narrative: How to Explain This Project</div>

<div class="card" style="margin-bottom: 9px; background: #ffffff;">
  <div class="card-header" style="color: #4338ca; font-size: 11px;">
    🎯 The Master Interview Hook: Full-Spectrum Technical Support Engineering
  </div>
  <div class="card-body" style="font-size: 9.8px; line-height: 1.48;">
    <em>"I designed and built <strong>CloudPulse</strong>, an autonomous enterprise technical support platform that handles the full spectrum of engineering support—not just simple Tier-1 tickets, but complex workstation proxy locks, developer authentication, Kubernetes crashes, and cloud infrastructure issues.<br><br>
    <strong>Current Architecture:</strong> I built an <strong>Agentic RAG pipeline using LangGraph</strong> with intent gating, hybrid search over <strong>Neon Serverless PostgreSQL `pgvector(768)`</strong>, a <strong>Jina AI Cross-Encoder</strong> to eliminate false positives, and <strong>Groq LPUs</strong> delivering answers in ~1.2s with zero secret leaks.<br><br>
    <strong>The Phase 2 MCP Roadmap:</strong> In our next phase, we are implementing the <strong>Model Context Protocol (MCP)</strong> to connect Emma directly to <strong>ServiceNow</strong> for automated ticket lifecycle tracing, and to <strong>Microsoft Intune</strong> so the agent can safely query diagnostic state directly on the user's laptop (like proxy variables or local daemon health) without requiring manual screen shares."</em>
  </div>
</div>

<div class="grid-2">
  <div class="card">
    <div class="card-header"><span>❓ "Why Model Context Protocol (MCP) for Phase 2?"</span></div>
    <div class="card-body">
      <strong>Your Answer:</strong> <em>"Traditional tool integration creates fragile, hardcoded REST spaghetti. By adopting Anthropic's open standard <strong>Model Context Protocol (MCP)</strong>, our agents can connect to <strong>ServiceNow</strong> for ticket tracking and <strong>Microsoft Intune</strong> for device telemetry through standardized client-server protocol boundaries with built-in RBAC and auditability."</em>
    </div>
  </div>

  <div class="card">
    <div class="card-header"><span>❓ "Why pgvector inside PostgreSQL over Pinecone?"</span></div>
    <div class="card-body">
      <strong>Your Answer:</strong> <em>"Using Neon PostgreSQL with <code>pgvector</code> keeps our relational transactional data (cases, users, event audit logs) and 768-dim neural vectors in a single ACID database. This eliminates dual billing, network serialization latency, and synchronization lag between a separate vector DB and SQL."</em>
    </div>
  </div>
</div>

<div class="card" style="margin-top: 9px; background: #f8fafc; border-top: 3px solid #0f172a;">
  <div class="card-header"><span>📊 Production Readiness Checklist</span></div>
  <div class="card-body">
    <div class="grid-3" style="margin-bottom: 0;">
      <div>✅ <strong>Universal Support Scope</strong><br><span style="font-size: 8.2px; color: #64748b;">Cloud, Workstations, Kubernetes, APIs</span></div>
      <div>✅ <strong>Live SLA &amp; AI RCA Engine</strong><br><span style="font-size: 8.2px; color: #64748b;">Sev 1-4 Timers, Outage Logging &amp; 5-Whys</span></div>
      <div>✅ <strong>MCP Extensibility</strong><br><span style="font-size: 8.2px; color: #64748b;">ServiceNow &amp; Intune Device Execution</span></div>
    </div>
  </div>
</div>

</body>
</html>
"""

html_path = r"c:\2026\OpenAI Support Hub\CloudPulse_Architecture_and_Technical_Explainer.html"
pdf_path = r"c:\2026\OpenAI Support Hub\CloudPulse_Architecture_and_Technical_Explainer.pdf"

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"Wrote updated HTML to {html_path}")

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not os.path.exists(edge_path):
    edge_path = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

cmd = [
    edge_path,
    "--headless",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={pdf_path}",
    html_path
]

print(f"Executing: {' '.join(cmd)}")
res = subprocess.run(cmd, capture_output=True, text=True)
print(f"Return code: {res.returncode}")
if os.path.exists(pdf_path):
    size_kb = os.path.getsize(pdf_path) / 1024
    print(f"SUCCESS: Generated updated PDF at {pdf_path} ({size_kb:.1f} KB)")
else:
    print(f"FAILED to generate PDF. Stderr: {res.stderr}")
