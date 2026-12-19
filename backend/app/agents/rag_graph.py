import os
import re
import logging
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.agents.retrieval import KnowledgeRetrievalAgent
from app.services.reranker_service import JinaRerankerService
from app.agents.provider_manager import ProviderManager

try:
    import logfire
    HAS_LOGFIRE = True
except ImportError:
    HAS_LOGFIRE = False

logger = logging.getLogger(__name__)


class RAGGraphState(TypedDict, total=False):
    """
    Enterprise LangGraph RAG State tracking query lifecycle, thought process, and citations.
    """
    question: str
    thread_id: str
    classification: str
    thought_process: List[str]
    documents: List[Dict[str, Any]]
    reranked_documents: List[Dict[str, Any]]
    answer: str
    sources: List[str]
    status: str


# ------------------------------------------------------------------------------
# 1. Planner Node
# ------------------------------------------------------------------------------
CONVERSATIONAL_PATTERNS = [
    r"^\s*(hi|hello|hey|good\s+(morning|afternoon|evening)|howdy|greetings)\b",
    r"\b(who\s+are\s+you|what\s+is\s+your\s+name|what\s+can\s+you\s+do|tell\s+me\s+about\s+yourself)\b",
    r"\b(thanks|thank\s+you|bye|goodbye|see\s+you|cool|awesome|great)\b",
    r"^\s*(how\s+are\s+you|how's\s+it\s+going|what's\s+up)\b"
]

AMBIGUOUS_PATTERNS = [
    r"^(it('?s)?|this)?\s*(is\s+)?not\s+working\b",
    r"^(help|help\s+me|i\s+need\s+help|please\s+help)\b",
    r"^(something\s+went\s+wrong|facing\s+issue|facing\s+error|got\s+an\s+error|having\s+an\s+issue|getting\s+error)\b",
    r"^(access|i\s+need\s+access|give\s+me\s+access|login\s+issue)\b",
    r"^(issue|problem|broken|down|stuck)\b",
]

async def planner_node(state: RAGGraphState) -> Dict[str, Any]:
    """
    Classifies the user query into 'conversational', 'clarification', or 'technical' (triggering RAG).
    """
    query = state.get("question", "").strip().lower()
    thoughts = list(state.get("thought_process", []))

    is_conversational = any(re.search(pat, query) for pat in CONVERSATIONAL_PATTERNS) and len(query.split()) < 8

    has_product = any(p in query for p in [
        # Kubernetes
        "kubernetes", "k8s", "kubectl", "pod", "crashloop", "oomkilled", "exit code",
        "deployment", "statefulset", "daemonset", "replicaset", "helm", "ingress",
        "readiness", "liveness", "namespace", "configmap", "secret", "pvc",
        # Docker
        "docker", "container", "dockerfile", "image", "socket", "var/run",
        "permission denied", "daemon", "compose", "registry", "layer",
        # AWS / Azure / Cloud IAM
        "aws", "azure", "iam", "sts", "assumerole", "credentials", "access key",
        "policy", "role", "mfa", "s3", "ec2", "eks", "aks", "gke", "cloud",
        "key vault", "service principal", "managed identity",
        # Terraform
        "terraform", "tf", "state", "lock", "dynamodb", "workspace", "plan",
        "apply", "backend", "provider", "module", "tfstate",
        # GitHub Actions / CI/CD
        "github", "actions", "runner", "workflow", "pipeline", "cicd", "ci/cd",
        "dind", "docker-in-docker", "artifact", "job", "step", "secret",
        # Network / Proxy / SSL
        "proxy", "ssl", "tls", "certificate", "zscaler", "ca bundle", "handshake",
        "curl", "corporate network", "vpn", "firewall",
        # Error codes
        "401", "403", "404", "429", "500", "502", "504", "timeout",
        "econnrefused", "connection refused", "exec format",
        # General SRE
        "sre", "incident", "alert", "pagerduty", "on-call", "runbook",
        "monitoring", "prometheus", "grafana", "metrics", "log",
    ])
    is_ambiguous = any(re.search(pat, query) for pat in AMBIGUOUS_PATTERNS) and not has_product and len(query.split()) < 10

    if is_conversational:
        thoughts.append("Planner Node: Classified query as Conversational (bypassing retrieval directly to Responder)")
        return {
            "classification": "conversational",
            "thought_process": thoughts,
            "documents": [],
            "reranked_documents": [],
            "sources": []
        }
    elif is_ambiguous:
        thoughts.append("Planner Node: Classified query as Ambiguous / Needs Clarification (bypassing retrieval to ask user for specific details)")
        return {
            "classification": "clarification",
            "thought_process": thoughts,
            "documents": [],
            "reranked_documents": [],
            "sources": []
        }
    else:
        thoughts.append("Planner Node: Classified query as Technical / SOP Knowledge Query (routing to Retriever)")
        return {
            "classification": "technical",
            "thought_process": thoughts
        }


def should_retrieve(state: RAGGraphState) -> str:
    """Conditional edge routing based on Planner classification."""
    if state.get("classification") == "technical":
        return "retriever"
    return "responder"


# ------------------------------------------------------------------------------
# 2. Retriever Node
# ------------------------------------------------------------------------------
async def retriever_node(state: RAGGraphState) -> Dict[str, Any]:
    """
    Fetches candidate articles from Neon PostgreSQL pgvector (768 dims) + lexical BM25.
    """
    query = state.get("question", "")
    thoughts = list(state.get("thought_process", []))

    # Retrieve top 5 candidates for reranking
    candidates = KnowledgeRetrievalAgent.search(query, top_k=5)
    doc_count = len(candidates)

    thoughts.append(f"Retriever Node: Fetched {doc_count} candidate articles from Neon pgvector & BM25 hybrid index")

    return {
        "documents": candidates,
        "thought_process": thoughts
    }


# ------------------------------------------------------------------------------
# 3. Reranker Node (Jina AI Cross-Encoder)
# ------------------------------------------------------------------------------
async def reranker_node(state: RAGGraphState) -> Dict[str, Any]:
    """
    Re-scores and re-ranks retrieved candidate articles using Jina AI Reranker API.
    Distinguishes True Data from Noisy Data.
    """
    query = state.get("question", "")
    docs = state.get("documents", [])
    thoughts = list(state.get("thought_process", []))

    if not docs:
        thoughts.append("Reranker Node: No candidate documents to rerank")
        return {"reranked_documents": [], "sources": [], "thought_process": thoughts}

    reranked = await JinaRerankerService.arerank(query, docs, top_n=3)
    
    # Extract sources and score info
    sources = []
    top_score = 0.0
    for item in reranked:
        art = item.get("article", item)
        art_id = art.get("article_id")
        if art_id and art_id not in sources:
            sources.append(art_id)
        if "jina_relevance_score" in item:
            top_score = max(top_score, item["jina_relevance_score"])

    mode = reranked[0].get("rerank_mode", "hybrid_fallback") if reranked else "none"
    if mode == "jina_neural":
        thoughts.append(f"Reranker Node: Jina AI cross-encoder reranked {len(reranked)} articles (Top relevance: {top_score:.4f})")
    else:
        thoughts.append(f"Reranker Node: Reranked {len(reranked)} articles via hybrid score fallback (Top confidence: {reranked[0].get('confidence', 0.85):.2f})")

    return {
        "reranked_documents": reranked,
        "sources": sources,
        "thought_process": thoughts
    }


# ------------------------------------------------------------------------------
# 4. Responder Node
# ------------------------------------------------------------------------------
EMMA_SYSTEM_PROMPT = """You are Emma, the official CloudPulse Enterprise Agentic SRE & Cloud Support Specialist.
You deliver an approachable, professional, help-first experience for enterprise engineers across Cloud Infrastructure, Kubernetes, Codex/Copilot, and Developer APIs.

Guidelines:
1. Provide structured, step-by-step guidance with actionable procedures.
2. If technical knowledge context is provided, ground your response strictly on that context.
3. If conversational, be warm, polite, and introduce yourself as Emma from CloudPulse Support.
4. Keep answers concise, clear, and easy to follow.
5. If referencing official documentation, mention the article ID (e.g. KB-CHATGPT-ACCESS-001).
6. AMBIGUOUS / VAGUE QUERIES: If the user's query is vague, missing error codes, or does not specify which product (e.g. 'it is not working', 'give me access', 'getting error'), DO NOT guess or fabricate random steps. Politely ask the user to clarify which tool they are using (ChatGPT Enterprise, Codex, Developer API, or Work tab) and what specific error or symptom they are seeing.
7. ACTIVE CASE LIFECYCLE: Never close or mark a case resolved without explicit confirmation from the user."""

async def responder_node(state: RAGGraphState) -> Dict[str, Any]:
    """
    Synthesizes the final grounded answer via active LLM provider (Groq / Gemini / OpenAI).
    """
    query = state.get("question", "")
    classification = state.get("classification", "conversational")
    reranked = state.get("reranked_documents", [])
    thoughts = list(state.get("thought_process", []))

    provider = ProviderManager.get_provider()
    provider_info = ProviderManager.get_provider_info()
    provider_name = provider_info.get("provider", "groq")
    model_name = provider_info.get("model", "llama-3.3-70b-versatile")

    # Build prompt context
    if classification == "technical" and reranked:
        context_parts = []
        for idx, item in enumerate(reranked, start=1):
            art = item.get("article", item)
            context_parts.append(
                f"[Source {idx}: {art.get('article_id')} - {art.get('title')}]\n"
                f"Product: {art.get('product')}\n"
                f"Procedure: {art.get('procedure', '')}\n"
                f"Escalation: {art.get('escalation_criteria', '')}"
            )
        knowledge_context = "\n\n---\n\n".join(context_parts)
        user_prompt = (
            f"Employee Question: {query}\n\n"
            f"Approved Enterprise SOP Knowledge Context:\n{knowledge_context}\n\n"
            f"Provide a helpful, step-by-step response to resolve the employee's request based on the SOP runbook above. "
            f"Do not output raw metadata headers (Case ID, Status, etc.). Start directly with the instructions."
        )
    elif classification == "clarification":
        user_prompt = (
            f"Employee Query: '{query}'\n\n"
            f"The employee's query is ambiguous or lacks diagnostic details to identify the exact SOP runbook. "
            f"Politely explain that you want to help resolve their issue quickly, and ask them to clarify:\n"
            f"1. Which tool or platform they are using (ChatGPT Enterprise, Codex Workstation, OpenAI Developer API, or Work Tab).\n"
            f"2. What specific error message, status code, or unexpected behavior they are encountering.\n"
            f"Offer quick options to help them answer."
        )
    else:
        user_prompt = query

    try:
        res = await provider.generate_response(
            system_prompt=EMMA_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.2,
            max_tokens=1000
        )
        answer = res.get("content", "").strip()
        import re as _re
        answer = _re.sub(
            r'^(?:(?:\*{0,2}(?:Case ID|Status|Product|Category|chat bot reposnse|chatbot response)\*{0,2}\s*:[^\n]*\n?)+)',
            '',
            answer,
            flags=_re.IGNORECASE
        ).strip()
        answer = _re.sub(
            r'(?:\n*---\n*)?>?\s*\[?!\s*(?:TIP|NOTE)\]?[\s\S]*?(?:did this solve your issue|did this help|let me know if you need more help)[\s\S]*$',
            '',
            answer,
            flags=_re.IGNORECASE
        ).strip()
        if not answer:
            answer = "Hello! I am Emma, your CloudPulse SRE Support Specialist. How can I help you today with Cloud Infrastructure, Codex, or Developer APIs?"
        thoughts.append(f"Responder Node: Synthesized final answer via {provider_name.upper()} ({model_name})")
    except Exception as e:
        logger.warning(f"[RAGGraph] Responder generation failed ({e}). Using rule-based synthesis.")
        if classification == "clarification":
            answer = (
                "I want to make sure I give you the exact steps to fix this! Could you specify which tool you're using and what error or symptom you see?\n\n"
                "• **Cloud & IAM** (AWS/Azure Access, SSO, Login, Quota)\n"
                "• **Codex & Workstation** (CLI proxy ECONNREFUSED, VS Code extension)\n"
                "• **Developer API** (API keys, 429 quota, credit balance)\n"
                "• **Container/Kubernetes** (Docker daemon, pod socket, limits)"
            )
        elif reranked:
            top_art = reranked[0].get("article", reranked[0])
            answer = (
                f"Based on **{top_art.get('title')}** ({top_art.get('article_id')}):\n\n"
                f"{top_art.get('procedure')}"
            )
        else:
            answer = "Hello! I am Emma, your CloudPulse SRE Support Specialist. I am ready to assist you with Cloud access, Codex, API quotas, and workstation diagnostics."
        thoughts.append(f"Responder Node: Used rule-based synthesis fallback ({e})")

    return {
        "answer": answer,
        "thought_process": thoughts,
        "status": "success"
    }


# ------------------------------------------------------------------------------
# 5. Build and Compile LangGraph Pipeline with MemorySaver
# ------------------------------------------------------------------------------
def create_rag_pipeline():
    workflow = StateGraph(RAGGraphState)

    # Add Nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("retriever", retriever_node)
    workflow.add_node("reranker", reranker_node)
    workflow.add_node("responder", responder_node)

    # Set Entry Point
    workflow.set_entry_point("planner")

    # Conditional Branching from Planner
    workflow.add_conditional_edges(
        "planner",
        should_retrieve,
        {
            "retriever": "retriever",
            "responder": "responder"
        }
    )

    # Sequential Flow for Technical RAG
    workflow.add_edge("retriever", "reranker")
    workflow.add_edge("reranker", "responder")
    workflow.add_edge("responder", END)

    # Compile with MemorySaver Checkpointer
    checkpointer = MemorySaver()
    compiled_pipeline = workflow.compile(checkpointer=checkpointer)
    logger.info("[RAGGraph] Successfully compiled LangGraph StateGraph pipeline with MemorySaver")
    return compiled_pipeline


# Singleton instance
rag_pipeline = create_rag_pipeline()
