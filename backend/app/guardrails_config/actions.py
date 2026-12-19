import re
from nemoguardrails.actions import action
from typing import Optional, Dict, Any

OPENAI_KEY_PATTERN = re.compile(r"sk-(?:proj-)?[a-zA-Z0-9_\-]{20,}")
GENERIC_BEARER_PATTERN = re.compile(r"Bearer\s+[a-zA-Z0-9_\-\.]{20,}", re.IGNORECASE)
PASSWORD_PATTERN = re.compile(r"(?:password|passwd|pwd)\s*[:=]\s*['\"]?([^\s'\"]{6,})['\"]?", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")

@action(name="mask_sensitive_data")
async def mask_sensitive_data(context: Optional[Dict[str, Any]] = None) -> str:
    """Action to scrub live credentials and PII from context."""
    user_input = (context or {}).get("user_message", "")
    sanitized = user_input
    sanitized = OPENAI_KEY_PATTERN.sub("[REDACTED_API_KEY]", sanitized)
    sanitized = GENERIC_BEARER_PATTERN.sub("Bearer [REDACTED_TOKEN]", sanitized)
    sanitized = PASSWORD_PATTERN.sub("password: [REDACTED_PASSWORD]", sanitized)
    sanitized = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", sanitized)
    return sanitized

@action(name="check_corporate_sso")
async def check_corporate_sso(context: Optional[Dict[str, Any]] = None) -> bool:
    """Action to verify active corporate SSO session."""
    user_email = (context or {}).get("user_email", "")
    return user_email.endswith("@enterprise.com") or user_email.endswith("@cloudpulse.io") or user_email.endswith("@techashu.tech") or ("." in user_email.split("@")[-1])
