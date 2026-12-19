from typing import Dict, Any, List
from app.models.case import SupportCase, TargetQueueEnum


class HumanHandoffAgent:
    """
    Synthesizes the comprehensive resolver handoff packet per Section 11 of the spec.
    Never forces the user to repeat their problem in a new ticket.
    """

    @staticmethod
    def generate_resolver_packet(
        case: SupportCase,
        conversation_history: List[str],
        reason_for_escalation: str
    ) -> Dict[str, Any]:
        
        # Route to appropriate queue based on product and category
        product_str = case.product.value if hasattr(case.product, "value") else str(case.product)
        category_str = case.category.value if hasattr(case.category, "value") else str(case.category)

        queue = TargetQueueEnum.DEVOPS_PLATFORM
        if "security" in category_str.lower() or "iam" in category_str.lower():
            queue = TargetQueueEnum.IAM_SECURITY_TEAM
        elif "kubernetes" in product_str.lower() or "container" in category_str.lower():
            queue = TargetQueueEnum.KUBERNETES_SRE
        elif "network" in category_str.lower() or "proxy" in category_str.lower():
            queue = TargetQueueEnum.NETWORK_PROXY
        elif "aws" in product_str.lower() or "azure" in product_str.lower():
            queue = TargetQueueEnum.CLOUD_INFRA_L2

        summary_card = {
            "case_id": case.case_id,
            "target_queue": queue.value,
            "user_id": case.user_id,
            "user_email": case.user_email,
            "product": product_str,
            "category": category_str,
            "severity": case.severity.value if hasattr(case.severity, "value") else str(case.severity),
            "escalation_reason": reason_for_escalation,
            "issue_summary": case.summary or case.user_description,
            "attempted_diagnostics": case.diagnostics,
            "knowledge_articles_consulted": case.knowledge_ids,
            "recommended_resolver_action": (
                "Review security/IAM parameters and verify role permissions" if queue == TargetQueueEnum.IAM_SECURITY_TEAM
                else "Inspect Kubernetes pod events, resource limits, and cluster telemetry" if queue == TargetQueueEnum.KUBERNETES_SRE
                else "Verify corporate proxy, TLS certificates, and network routing" if queue == TargetQueueEnum.NETWORK_PROXY
                else "Investigate cloud infrastructure, CI/CD runner, or workstation logs"
            ),
            "sla_clock_started": True
        }
        return summary_card
