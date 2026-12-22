import json
import asyncio
from typing import List, Dict, Any
from app.agents.supervisor import SupervisorAgent
from app.agents.guardrails import SecurityGuardrailAgent
from app.agents.retrieval import KnowledgeRetrievalAgent
from app.database import init_db
from app.models.case import ProductEnum, CategoryEnum, SeverityEnum, CaseStatusEnum

CLASSIFICATION_BENCHMARKS = [
    {"input": "Kubernetes pod is in CrashLoopBackOff with OOMKilled exit code 137", "expected_product": ProductEnum.KUBERNETES, "expected_category": CategoryEnum.CONTAINER_SRE},
    {"input": "Docker socket is dead and the container cannot start", "expected_product": ProductEnum.DOCKER, "expected_category": CategoryEnum.CONTAINER_SRE},
    {"input": "AWS STS AssumeRole access token expired for cross-account IAM role", "expected_product": ProductEnum.AWS_CLOUD, "expected_category": CategoryEnum.ACCESS_IAM},
    {"input": "Terraform state lock in DynamoDB is blocking apply", "expected_product": ProductEnum.TERRAFORM, "expected_category": CategoryEnum.INFRA_DEPLOYMENT},
    {"input": "GitHub Actions self-hosted runner is offline and pipeline build is queued", "expected_product": ProductEnum.GITHUB_ACTIONS, "expected_category": CategoryEnum.CI_CD_PIPELINE},
    {"input": "Azure service principal secret expired and Key Vault access is failing", "expected_product": ProductEnum.AZURE_DEVOPS, "expected_category": CategoryEnum.ACCESS_IAM},
    {"input": "Proxy SSL certificate handshake fails through Zscaler on the corporate network", "expected_product": ProductEnum.DEVELOPER_TOOLS, "expected_category": CategoryEnum.NETWORK_PROXY},
    {"input": "Kubernetes ingress returns 502 gateway errors from the pod endpoints", "expected_product": ProductEnum.KUBERNETES, "expected_category": CategoryEnum.CONTAINER_SRE},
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
    init_db()
    print("================================================================")
    print("[FDE BENCHMARK] Running Enterprise Agentic Support Hub Evaluation")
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
        ("kubernetes pod crashloopbackoff oomkilled exit code 137", "SOP-K8S-CRASHLOOP-001"),
        ("docker socket permission denied docker.sock", "SOP-DOCKER-SOCK-002"),
        ("aws sts assumerole token expiration iam", "SOP-AWS-IAM-STS-003"),
        ("terraform dynamodb state lock force unlock", "SOP-TF-STATE-LOCK-004"),
        ("github actions self-hosted runner offline dind", "SOP-GHA-RUNNER-005"),
        ("proxy ssl handshake zscaler ca bundle certificate", "SOP-PROXY-CERT-006"),
        ("kubernetes ingress 502 504 readiness probe gateway", "SOP-K8S-INGRESS-007"),
        ("azure service principal secret expiration key vault", "SOP-AZURE-SP-008"),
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
    overall = round((cls_score + ret_score + sec_score)/3, 1)
    print(f"[OVERALL SCORE] {overall}% COMPLIANCE")
    print("================================================================")
    return overall

if __name__ == "__main__":
    import sys
    score = asyncio.run(run_evaluations())
    sys.exit(0 if score >= 80 else 1)