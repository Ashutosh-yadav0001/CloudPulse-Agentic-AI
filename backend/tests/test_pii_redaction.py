import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.agents.guardrails import SecurityGuardrailAgent

def test_email_pii_redaction():
    text = "Hello, please contact me at john.doe@enterprise.com or support@example.org for access."
    sanitized, detected, warnings, is_incident = SecurityGuardrailAgent.inspect_and_sanitize(text)
    
    assert "[REDACTED_EMAIL]" in sanitized
    assert "john.doe@enterprise.com" not in sanitized
    assert "support@example.org" not in sanitized
    assert any("PII Alert" in w for w in warnings)

def test_api_key_and_pii_combination():
    text = "User alice@techashu.tech provided key sk-proj-123456789012345678901234567890."
    sanitized, detected, warnings, is_incident = SecurityGuardrailAgent.inspect_and_sanitize(text)
    
    assert "[REDACTED_EMAIL]" in sanitized
    assert "[REDACTED_API_KEY]" in sanitized
    assert detected is True

if __name__ == "__main__":
    test_email_pii_redaction()
    test_api_key_and_pii_combination()
    print("All PII Redaction tests passed successfully!")
