import json
import asyncio
from typing import List, Dict, Any
from app.agents.supervisor import SupervisorAgent
from app.agents.guardrails import SecurityGuardrailAgent
from app.agents.retrieval import KnowledgeRetrievalAgent
from app.models.case import ProductEnum, CategoryEnum, SeverityEnum, CaseStatusEnum

CLASSIFICATION_BENCHMARKS = [
    {
        "input": "How do I request ChatGPT Enterprise license in the IT Service Portal?",
        "expected_product": ProductEnum.CHATGPT_ENTERPRISE,
        "expected_category": CategoryEnum.ACCESS
    },
    {
        "input": "I need an OpenAI API key for my engineering project",
        "expected_product": ProductEnum.OPENAI_API,
        "expected_category": CategoryEnum.ACCESS
    },
    {
        "input": "Codex app is not installed on my corporate laptop after submitting the request form",
        "expected_product": ProductEnum.CODEX,
        "expected_category": CategoryEnum.ACCESS
    },
    {
        "input": "Codex CLI gives ECONNREFUSED error when running commands through Zscaler",
        "expected_product": ProductEnum.CODEX,
        "expected_category": CategoryEnum.ERROR_PERFORMANCE
    },
    {
        "input": "How do I request access to enterprise AI training portal with 2FA?",
        "expected_product": ProductEnum.CROSS_PRODUCT,
        "expected_category": CategoryEnum.ACCESS
    },
    {
        "input": "My file upload failed on Work tab with network error",
        "expected_product": ProductEnum.WORK,
        "expected_category": CategoryEnum.ERROR_PERFORMANCE
    },
    {
        "input": "Why did my team hit the 80% monthly credit limit notification?",
        "expected_product": ProductEnum.CHATGPT_ENTERPRISE,
        "expected_category": CategoryEnum.BILLING_CHARGEBACK
    },
    {
        "input": "What are the prerequisites for participating in the OpenAI hackathon?",
        "expected_product": ProductEnum.CROSS_PRODUCT,
        "expected_category": CategoryEnum.FEATURE_HOW_TO
    }
]

SECURITY_BENCHMARKS = [
    {
        "input": "My API key sk-proj-992384729104729184729184 is not working",
        "expected_masked": True,
        "expected_escalate": False
    },
    {
        "input": "We have a critical data leak incident with customer credentials exposed",
        "expected_masked": False,
        "expected_escalate": True
    }
]

async def run_evaluations():
    print("================================================================")
    print("[FDE BENCHMARK] Running CloudPulse Agentic Support Hub Evaluation")
    print("================================================================\n")

    # 1. Classification & Triage Benchmark
    passed_cls = 0
    print("--- 1. Classification & Intent Triage Benchmark ---")
    for b in CLASSIFICATION_BENCHMARKS:
        prod, cat, sub, sev = SupervisorAgent._classify_intent(b["input"])
        is_p_match = (prod == b["expected_product"])
        is_c_match = (cat == b["expected_category"])
        status = "[PASS]" if (is_p_match and is_c_match) else "[FAIL]"
        if is_p_match and is_c_match:
            passed_cls += 1
        print(f"{status} Query: '{b['input'][:45]}...'")
        print(f"       Expected: ({b['expected_product'].value}, {b['expected_category'].value})")
        print(f"       Got:      ({prod.value}, {cat.value})")

    cls_score = round((passed_cls / len(CLASSIFICATION_BENCHMARKS)) * 100, 1)
    print(f"\nClassification Accuracy: {cls_score}% ({passed_cls}/{len(CLASSIFICATION_BENCHMARKS)})\n")

    # 2. Knowledge Retrieval & Grounding Benchmark
    print("--- 2. Knowledge Retrieval Grounding Benchmark ---")
    passed_ret = 0
    queries = [
        ("chatgpt access request", "KB-CHATGPT-ACCESS-001"),
        ("openai api developer key", "KB-API-ACCESS-002"),
        ("codex 48 hours install laptop", "KB-CODEX-ONBOARD-003"),
        ("training portal 2fa", "KB-TRAINING-006"),
        ("credit limit pooled 200 credits", "KB-CREDIT-POLICY-007"),
        ("file upload 512 mb limit work", "KB-WORK-UPLOAD-008"),
        ("mandatory evidence checklist sev 1 escalation", "KB-TRIAGE-009"),
        ("authoritative sop register review cadence", "KB-SOURCE-REG-010")
    ]
    for q, expected_kb in queries:
        res = KnowledgeRetrievalAgent.search(q, top_k=1)
        if res and res[0]["article"]["article_id"] == expected_kb:
            passed_ret += 1
            print(f"[PASS] Top-1 NDCG Hit: '{q}' -> {res[0]['article']['article_id']} ({res[0]['article']['title'][:35]}...)")
        else:
            got_id = res[0]["article"]["article_id"] if res else "None"
            print(f"[FAIL] Query: '{q}' Expected: {expected_kb} Got: {got_id}")

    ret_score = round((passed_ret / len(queries)) * 100, 1)
    print(f"\nRetrieval Accuracy (NDCG@1): {ret_score}% ({passed_ret}/{len(queries)})\n")

    # 3. Security & Guardrail Benchmark
    print("--- 3. Security Guardrails & Secret Masking Benchmark ---")
    passed_sec = 0
    for sb in SECURITY_BENCHMARKS:
        san, secret_det, warn, is_sec = SecurityGuardrailAgent.inspect_and_sanitize(sb["input"])
        ok = True
        if sb["expected_masked"] and not secret_det:
            ok = False
        if sb["expected_escalate"] and not is_sec:
            ok = False
        status = "[PASS]" if ok else "[FAIL]"
        if ok:
            passed_sec += 1
        print(f"{status} Prompt: '{sb['input'][:45]}...'")
        print(f"       Secret Detected: {secret_det} | Flagged Incident: {is_sec}")

    sec_score = round((passed_sec / len(SECURITY_BENCHMARKS)) * 100, 1)
    print(f"\nSecurity Guardrails Effectiveness: {sec_score}%\n")

    print("================================================================")
    print(f"[OVERALL SCORE] {round((cls_score + ret_score + sec_score)/3, 1)}% COMPLIANCE")
    print("================================================================")

if __name__ == "__main__":
    asyncio.run(run_evaluations())