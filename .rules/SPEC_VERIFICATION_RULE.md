# Specification Verification Rule & Compliance Mandate

## Mandatory Rule
Before designing, coding, or modifying any component in this repository, the developer and AI assistant MUST verify that the change strictly complies with the **CloudPulse Agentic Support Hub** architecture and specification guidelines below.

---

## Non-Negotiable Architectural Principles (From Spec)

1. **Decoupled Architecture (Section 2 & 19)**:
   - The Support Hub is an independent, SSO-authenticated hosted service with an application-owned case store (SQLite/PostgreSQL).
   - NEVER create a hard runtime dependency on external ITSM/ServiceNow APIs for MVP. External ITSM connectors are optional downstream integrations only.
   - The Support Hub must remain 100% operational if external ITSM connectors are disabled or unreachable.

2. **Access Model Grounding (Section 2.1 & 17)**:
   - A ChatGPT Enterprise seat is **NOT** required merely to access support.
   - The application must support both:
     - *Existing OpenAI product users* (troubleshooting, diagnostics, credits).
     - *Prospective or unprovisioned users* (access requests, onboarding).
   - Identity boundary: Enterprise Entra ID corporate identity (simulated via Persona Switcher for the demo).

3. **Resolution & Closure Boundary (Section 2.1 & 10)**:
   - Every interaction is a case, but not every case is a human ticket.
   - The AI resolves the **support obligation**, not downstream business execution.
   - If an employee asks how to request access or a higher credit tier, the case MUST close as **`Guidance Provided / External Action Required`** once the approved procedure and links are supplied. Do not keep cases open waiting for manager or leadership approvals.

4. **Multi-Agent Separation of Concerns (Section 6 & 7)**:
   - Single conversation owner: **Supervisor Agent**.
   - Specialist agents invoked via explicit handoffs/tools:
     - `Knowledge Retrieval Agent`: Reads approved CloudPulse runbooks only.
     - `Diagnostic Agent`: Safe, read-only runbook checks (no passwords, no destructive commands).
     - `Entitlement / Routing Agent`: Read-only licensing & identity checks.
     - `Human Handoff Agent`: Assembles full context packet without losing thread state.
     - `Knowledge Creation Agent`: Drafts articles from resolutions; human review is mandatory before publication.
     - `Security / Safety Agent`: Masks API keys (`sk-...`), tokens, passwords, and flags incidents.

5. **Privileged Action Rule (Section 7)**:
   - Recommendation-first.
   - The support agent MUST NOT have autonomous permission to alter user seats, modify credit pools, or adjust billing controls.

6. **Closed-Loop Knowledge Flywheel (Section 12)**:
   - When a human resolves a ticket or marks a knowledge gap, the `Knowledge Creation Agent` generates a draft article.
   - Articles default to `Draft` status. Only authorized knowledge owners can approve and publish them to the active vector index.

7. **Strict Taxonomies (Section 8 & Appendix A)**:
   - **Products**: `ChatGPT Enterprise`, `Codex`, `Work`, `OpenAI API Developer Platform`, `Cross-product`, `Other/Unknown`.
   - **Categories**: `Access`, `Entitlement/Credits`, `Authentication`, `Feature/How-to`, `Error/Performance`, `Codex`, `Work`, `API`, `Security/Privacy`, `Billing/Chargeback`, `Vendor/Outage`, `Other`.
   - **Severities**: `Sev 1`, `Sev 2`, `Sev 3`, `Sev 4`.
   - **Statuses**: `New`, `AI Handling`, `Awaiting User`, `Human Handling`, `Resolved`, `Closed`, `Escalated`.
   - **Resolution Types**: `AI Resolved`, `Guidance Provided`, `Resolved by Human`, `Escalated`, `Product Issue`, `Knowledge Gap`, `Duplicate`, `Unable to Resolve`.

8. **Executive Management Question Compliance (Section 13)**:
   - The analytics dashboard must directly and immediately answer:
     *"How many support requests came into the pipeline this month for Codex, what categories were they related to, how many were resolved by AI, how many were escalated, how many were closed, and how many remain open?"*

---

## Pre-Commit Verification Checklist
- [ ] Does this feature respect the "Guidance Provided" closure rule?
- [ ] Are secrets (`sk-` keys, passwords) sanitized before processing?
- [ ] Is context preserved during human escalation without restarting the conversation?
- [ ] Does the knowledge draft require human approval before going live?
- [ ] Does the analytics dashboard reconcile with the relational case store?
