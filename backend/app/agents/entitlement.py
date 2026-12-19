"""
CloudPulse Enterprise Agentic SRE & Cloud Support Hub
EntitlementRoutingAgent — Read-only simulation of CloudPulse engineer access validation.
Checks: IAM role presence, GitHub Enterprise seat, cloud platform onboarding status.
"""
from typing import Dict, Any


class EntitlementRoutingAgent:
    """
    Simulates read-only CloudPulse engineer directory and access entitlement lookups.
    Checks AWS IAM role membership, GitHub Enterprise seat assignment, and
    cloud platform onboarding status — without requiring live API calls in demo mode.
    """

    # Authorized enterprise domains for CloudPulse
    AUTHORIZED_DOMAINS = [
        "enterprise.com",
        "cloudpulse.io",
        "techashu.tech",   # dev/demo domain
    ]

    # Role-to-access-tier mapping
    ROLE_ACCESS_MAP = {
        "senior devops engineer": "full",
        "platform sre": "full",
        "site reliability engineer": "full",
        "cloud infrastructure architect": "full",
        "kubernetes engineer": "full",
        "devops team lead": "full",
        "full-stack / devops engineer": "standard",
        "security & iam engineer": "full",
        "devops engineer": "standard",
        "developer": "standard",
        "intern": "read-only",
    }

    @staticmethod
    def check_user_entitlement(user_email: str, has_chatgpt_seat: bool = True) -> Dict[str, Any]:
        """
        Returns CloudPulse engineer identity and platform access entitlement status.
        Supports all authorised domain users and prospective engineers.
        """
        domain = user_email.split("@")[-1].lower() if "@" in user_email else ""
        is_authorized = (
            any(domain.endswith(d) for d in EntitlementRoutingAgent.AUTHORIZED_DOMAINS)
            or ("." in domain)  # Allow any corporate domain in demo mode
        )

        return {
            "authenticated": True,
            "domain_valid": is_authorized,
            "user_email": user_email,
            "sso_status": "Active — Entra ID / OIDC Session",
            "cloudpulse_access": "Active" if has_chatgpt_seat else "Pending Provisioning",
            "chatgpt_enterprise_seat": "Active" if has_chatgpt_seat else "Pending Provisioning",
            "github_enterprise_seat": "Assigned" if has_chatgpt_seat else "Not Assigned",
            "aws_iam_role": "cloudpulse-engineers-role" if has_chatgpt_seat else "No Role Assigned",
            "azure_ad_group": "CloudPulse-DevOps-Team" if has_chatgpt_seat else "Not in Group",
            "k8s_namespace_access": "Namespace-scoped (dev/staging)" if has_chatgpt_seat else "Read-only",
            "terraform_workspace": "cloudpulse-{env}" if has_chatgpt_seat else "None",
            "access_tier": "standard" if has_chatgpt_seat else "none",
            "user_state": "Active CloudPulse Engineer" if has_chatgpt_seat else "Access Pending — Contact IAM Security Team",
        }

    @staticmethod
    def check_github_seat(user_email: str) -> Dict[str, Any]:
        """Simulates a GitHub Enterprise license seat check."""
        domain = user_email.split("@")[-1].lower() if "@" in user_email else ""
        is_enterprise_domain = any(
            domain.endswith(d) for d in EntitlementRoutingAgent.AUTHORIZED_DOMAINS
        )
        return {
            "github_enterprise": "cloudpulse-org",
            "seat_assigned": is_enterprise_domain,
            "plan": "GitHub Enterprise Cloud",
            "actions_minutes": "50,000/month (org-level)",
            "advanced_security": True,
            "recommendation": (
                "GitHub Enterprise seat is active. OIDC role for AWS is configured."
                if is_enterprise_domain
                else "Contact DevOps Platform team to request a GitHub Enterprise seat: devops-platform@enterprise.com"
            ),
        }

    @staticmethod
    def check_aws_iam_role(user_email: str, role_name: str = "cloudpulse-engineers-role") -> Dict[str, Any]:
        """Simulates AWS IAM role membership check for the requesting engineer."""
        domain = user_email.split("@")[-1].lower() if "@" in user_email else ""
        is_known = any(domain.endswith(d) for d in EntitlementRoutingAgent.AUTHORIZED_DOMAINS)
        return {
            "aws_account": "cloudpulse-prod (123456789012)",
            "iam_role": role_name,
            "membership": "Active" if is_known else "Not Found",
            "permissions_boundary": "CloudPulseDeveloperBoundary",
            "mfa_required": True,
            "last_used": "< 24h ago" if is_known else "Never",
            "recommendation": (
                f"Role '{role_name}' is configured. Use OIDC from GitHub Actions or aws-vault for credential management."
                if is_known
                else f"No IAM role found for {user_email}. Contact IAM Security team: iam-security@enterprise.com"
            ),
        }
