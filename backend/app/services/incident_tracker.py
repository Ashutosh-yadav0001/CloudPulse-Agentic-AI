import os
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

from app.models.case import SupportCase, CaseEvent, SeverityEnum, CaseStatusEnum, ProductEnum, CategoryEnum
from app.database import get_case, save_case, get_case_events, add_case_event
from app.agents.provider_manager import ProviderManager

logger = logging.getLogger(__name__)

# SLA Matrix (in seconds)
# Sev 1: 15m response, 60m resolve
# Sev 2: 30m response, 4h resolve
# Sev 3: 2h response, 24h resolve
# Sev 4: 8h response, 72h resolve
SLA_TARGETS = {
    SeverityEnum.SEV1: {"response_sec": 900, "resolve_sec": 3600, "label": "60m Resolve SLA"},
    SeverityEnum.SEV2: {"response_sec": 1800, "resolve_sec": 14400, "label": "4h Resolve SLA"},
    SeverityEnum.SEV3: {"response_sec": 7200, "resolve_sec": 86400, "label": "24h Resolve SLA"},
    SeverityEnum.SEV4: {"response_sec": 28800, "resolve_sec": 259200, "label": "72h Resolve SLA"},
}

LIFECYCLE_STAGES = [
    {"key": "REPORTED", "label": "Reported", "desc": "Incident logged by user or monitoring alert"},
    {"key": "INVESTIGATING", "label": "Investigating", "desc": "Active triage & diagnostic probing"},
    {"key": "MITIGATING", "label": "Mitigating", "desc": "Applying runbook fixes & workarounds"},
    {"key": "RESOLVED", "label": "Resolved", "desc": "Service restored & verified healthy"},
    {"key": "POSTMORTEM_READY", "label": "Postmortem", "desc": "Root cause analysis published"},
]


class IncidentTrackerService:
    """
    Enterprise Incident & SLA Tracking Engine.
    Provides live SLA countdowns, breach detection, lifecycle state progression,
    and automated AI Root Cause Analysis (RCA) postmortems.
    """

    @staticmethod
    def calculate_sla(case: SupportCase) -> Dict[str, Any]:
        """Calculates live SLA countdown, percentage consumed, and breach status."""
        sev = case.severity
        targets = SLA_TARGETS.get(sev, SLA_TARGETS[SeverityEnum.SEV3])

        try:
            created_dt = datetime.fromisoformat(case.created_at.replace("Z", "+00:00").split("+")[0])
        except Exception:
            created_dt = datetime.utcnow()

        if case.closed_at:
            try:
                closed_dt = datetime.fromisoformat(case.closed_at.replace("Z", "+00:00").split("+")[0])
            except Exception:
                closed_dt = datetime.utcnow()
            elapsed_sec = max(0, int((closed_dt - created_dt).total_seconds()))
            is_closed = True
        else:
            now_dt = datetime.utcnow()
            elapsed_sec = max(0, int((now_dt - created_dt).total_seconds()))
            is_closed = False

        target_resolve_sec = targets["resolve_sec"]
        remaining_sec = target_resolve_sec - elapsed_sec
        percentage_consumed = min(100.0, round((elapsed_sec / target_resolve_sec) * 100, 1))

        if is_closed:
            if elapsed_sec <= target_resolve_sec:
                sla_health = "MET"
            else:
                sla_health = "BREACHED"
        else:
            if remaining_sec <= 0:
                sla_health = "BREACHED"
            elif remaining_sec <= (target_resolve_sec * 0.25):
                sla_health = "AT_RISK"
            else:
                sla_health = "HEALTHY"

        # Generate a deterministic ServiceNow INC ticket ID
        hash_suffix = abs(hash(case.case_id)) % 90000 + 10000
        snow_id = f"INC00{hash_suffix}"

        # Current lifecycle stage
        stage = case.diagnostics.get("lifecycle_stage") if case.diagnostics else None
        if not stage:
            if case.status in [CaseStatusEnum.RESOLVED, CaseStatusEnum.CLOSED]:
                stage = "RESOLVED"
            elif case.status == CaseStatusEnum.HUMAN_HANDLING:
                stage = "MITIGATING"
            elif case.status == CaseStatusEnum.AI_HANDLING:
                stage = "INVESTIGATING"
            else:
                stage = "REPORTED"

        return {
            "case_id": case.case_id,
            "servicenow_id": snow_id,
            "severity": sev.value if hasattr(sev, "value") else str(sev),
            "status": case.status.value if hasattr(case.status, "value") else str(case.status),
            "lifecycle_stage": stage,
            "target_label": targets["label"],
            "target_resolve_sec": target_resolve_sec,
            "elapsed_sec": elapsed_sec,
            "remaining_sec": max(0, remaining_sec),
            "percentage_consumed": percentage_consumed,
            "sla_health": sla_health,  # HEALTHY, AT_RISK, BREACHED, MET
            "is_closed": is_closed,
            "product": case.product.value if hasattr(case.product, "value") else str(case.product),
            "summary": case.summary or case.user_description[:80],
            "human_owner": case.human_owner or "Unassigned",
            "created_at": case.created_at,
            "closed_at": case.closed_at
        }

    @classmethod
    def get_all_tracked_incidents(cls, cases: List[SupportCase]) -> List[Dict[str, Any]]:
        """Returns all cases enriched with SLA metadata, sorted by severity and SLA urgency."""
        tracked = [cls.calculate_sla(c) for c in cases]
        # Sort: Open Breached first, then At Risk, then Sev 1, etc.
        def sort_key(item):
            status_weight = 0 if not item["is_closed"] else 1
            health_weight = 0 if item["sla_health"] == "BREACHED" else (1 if item["sla_health"] == "AT_RISK" else 2)
            sev_weight = {"Sev 1": 0, "Sev 2": 1, "Sev 3": 2, "Sev 4": 3}.get(item["severity"], 4)
            return (status_weight, health_weight, sev_weight, item["remaining_sec"])

        tracked.sort(key=sort_key)
        return tracked

    @classmethod
    def advance_lifecycle(cls, case_id: str, new_stage: str, note: Optional[str] = None) -> SupportCase:
        """Transitions the incident lifecycle stage and logs an audit milestone event."""
        case = get_case(case_id)
        if not case:
            raise ValueError(f"Incident {case_id} not found")

        valid_keys = [s["key"] for s in LIFECYCLE_STAGES]
        if new_stage not in valid_keys:
            raise ValueError(f"Invalid lifecycle stage: {new_stage}. Valid stages: {valid_keys}")

        now_str = datetime.utcnow().isoformat()
        if not case.diagnostics:
            case.diagnostics = {}
        old_stage = case.diagnostics.get("lifecycle_stage", "REPORTED")
        case.diagnostics["lifecycle_stage"] = new_stage
        case.updated_at = now_str

        if new_stage == "RESOLVED":
            case.status = CaseStatusEnum.RESOLVED
            case.closed_at = now_str

        save_case(case)

        # Log milestone event
        add_case_event(CaseEvent(
            case_id=case_id,
            timestamp=now_str,
            event_type="incident_lifecycle",
            sender="resolver",
            content=f"Incident lifecycle transitioned: {old_stage} ➔ {new_stage}. {note or ''}".strip(),
            metadata={"old_stage": old_stage, "new_stage": new_stage, "note": note}
        ))

        return case

    @classmethod
    async def generate_postmortem_rca(cls, case_id: str) -> Dict[str, Any]:
        """
        Synthesizes an AI Root Cause Analysis (RCA) & Blameless Postmortem
        from incident events and resolution notes using active LLM provider.
        """
        case = get_case(case_id)
        if not case:
            raise ValueError(f"Incident {case_id} not found")

        events = get_case_events(case_id)
        events_text = "\n".join([f"- [{e.timestamp}] ({e.sender}): {e.content}" for e in events[-15:]])

        prompt = f"""You are a Lead Site Reliability Engineer. Generate a comprehensive Blameless Post-Incident Root Cause Analysis (RCA) for the following resolved technical incident.

Incident Metadata:
- Incident / Case ID: {case.case_id}
- Affected System: {case.product.value if hasattr(case.product, 'value') else case.product}
- Category: {case.category.value if hasattr(case.category, 'value') else case.category}
- Severity: {case.severity.value if hasattr(case.severity, 'value') else case.severity}
- Incident Summary: {case.summary}
- Resolution Notes: {case.resolution_text or 'Resolved via standard runbook mitigation.'}

Incident Event Timeline:
{events_text}

Format the RCA in clean Markdown with the following structured sections:
1. **Executive Incident Summary**: (What happened, duration, impact)
2. **Timeline of Key Milestones**: (Bullet points of detection to mitigation)
3. **Root Cause Analysis (5-Whys)**: (Direct root cause and underlying factors)
4. **Resolution & Workaround Applied**: (What technical steps fixed it)
5. **Preventative Action Items**: (3-4 concrete preventative measures and monitoring runbooks)
"""

        provider = ProviderManager.get_provider()
        try:
            res = await provider.generate_response(
                system_prompt="You are an expert Enterprise SRE Lead creating an official blameless RCA postmortem document.",
                user_prompt=prompt,
                temperature=0.2,
                max_tokens=1200
            )
            rca_markdown = res.get("content", "").strip()
        except Exception as e:
            logger.warning(f"LLM RCA generation failed ({e}). Using deterministic template.")
            rca_markdown = f"""# Post-Incident Root Cause Analysis (RCA) — {case.case_id}

### 1. Executive Incident Summary
- **Impacted System:** {case.product}
- **Severity Level:** {case.severity}
- **Summary:** {case.summary}

### 2. Timeline of Events
{events_text}

### 3. Root Cause Analysis
The incident was triggered by configuration drift or threshold exhaustion in the underlying {case.product} service.

### 4. Resolution & Workaround
{case.resolution_text or 'Standard operational recovery SOP executed.'}

### 5. Preventative Action Items
1. Update monitoring alerting thresholds in Prometheus/Datadog.
2. Review and update official SOP runbook in Knowledge Hub.
3. Add automated health-check probe in CI/CD pipeline.
"""

        # Save to case diagnostics
        if not case.diagnostics:
            case.diagnostics = {}
        case.diagnostics["rca_postmortem"] = rca_markdown
        case.diagnostics["rca_generated_at"] = datetime.utcnow().isoformat()
        save_case(case)

        return {
            "case_id": case_id,
            "rca_markdown": rca_markdown,
            "generated_at": case.diagnostics["rca_generated_at"]
        }

    @classmethod
    def create_incident(
        cls,
        summary: str,
        user_description: str,
        product: str = "Kubernetes",
        severity: str = "Sev 2",
        category: str = "Container / SRE",
        user_email: str = "sre.oncall@enterprise.com",
        human_owner: str = "On-Call SRE Lead"
    ) -> SupportCase:
        """Creates a manual enterprise incident and initializes its SLA and ServiceNow correlation."""
        import random
        case_id = f"CASE-{random.randint(100000, 999999)}"
        now_str = datetime.utcnow().isoformat()

        # Parse enums safely
        try:
            prod_enum = ProductEnum(product)
        except Exception:
            prod_enum = ProductEnum.KUBERNETES

        try:
            sev_enum = SeverityEnum(severity)
        except Exception:
            sev_enum = SeverityEnum.SEV2

        try:
            cat_enum = CategoryEnum(category)
        except Exception:
            cat_enum = CategoryEnum.CONTAINER_SRE

        new_case = SupportCase(
            case_id=case_id,
            user_id="EMP-SRE-ONCALL",
            user_email=user_email,
            created_at=now_str,
            updated_at=now_str,
            product=prod_enum,
            category=cat_enum,
            severity=sev_enum,
            status=CaseStatusEnum.HUMAN_HANDLING,
            summary=summary,
            user_description=user_description,
            human_owner=human_owner,
            diagnostics={
                "lifecycle_stage": "REPORTED",
                "manual_incident": True,
                "servicenow_incident_id": f"INC{abs(hash(case_id)) % 900000 + 100000}"
            }
        )

        save_case(new_case)

        # Log initial lifecycle event
        add_case_event(CaseEvent(
            case_id=case_id,
            timestamp=now_str,
            event_type="incident_created",
            sender="resolver",
            content=f"Manual incident logged: [{severity}] {summary} (Product: {product})",
            metadata={"severity": severity, "product": product, "owner": human_owner}
        ))

        return new_case
