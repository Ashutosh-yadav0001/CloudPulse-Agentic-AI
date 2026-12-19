import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from app.models.case import SupportCase
from app.database import save_knowledge_article


class KnowledgeCreationAgent:
    """
    Implements Section 12 Knowledge Flywheel.
    Auto-synthesizes draft KB articles from resolved cases and flagged knowledge gaps.
    Status defaults to 'Draft' so a human knowledge owner must explicitly approve it.
    """

    @staticmethod
    def draft_article_from_resolution(
        case: SupportCase,
        resolver_notes: str,
        detected_root_cause: Optional[str] = None
    ) -> Dict[str, Any]:
        
        art_num = uuid.uuid4().hex[:4].upper()
        prod_code = (
            "CHATGPT" if "chatgpt" in str(case.product).lower()
            else "CODEX" if "codex" in str(case.product).lower()
            else "API" if "api" in str(case.product).lower()
            else "WORK"
        )
        article_id = f"KB-{prod_code}-AUTO-{art_num}"

        draft = {
            "article_id": article_id,
            "title": f"Resolving {case.category}: {case.summary[:60]}",
            "product": case.product.value if hasattr(case.product, "value") else str(case.product),
            "category": case.category.value if hasattr(case.category, "value") else str(case.category),
            "subcategory": case.subcategory or "General Troubleshooting",
            "audience": "All CloudPulse Engineers",
            "version": "1.0-draft",
            "effective_date": datetime.utcnow().strftime("%Y-%m-%d"),
            "review_date": datetime.utcnow().strftime("%Y-%m-%d"),
            "owner": "CloudPulse SRE / Platform Team",
            "source": f"Case Resolution Flywheel (Source Case: {case.case_id})",
            "symptoms": [case.user_description[:120], case.summary],
            "procedure": f"""Issue Context:
{case.summary}

Root Cause Identified:
{detected_root_cause or 'Configuration or procedural gap identified during resolver intervention.'}

Resolution Steps:
{resolver_notes}

Verification:
Verify user functionality and close ticket.""",
            "escalation_criteria": f"If symptoms persist after executing steps, escalate to {case.target_queue or 'DevOps Platform'}.",
            "security_notes": "Ensure no corporate tokens or client private data are documented.",
            "status": "Draft",
            "tags": [str(case.product).lower(), str(case.category).lower(), "auto-draft", "flywheel"],
            "usage_count": 0
        }

        # Save to database as Draft
        save_knowledge_article(draft)
        return draft
