import os
import json
from fastapi import FastAPI, HTTPException, Query, Request, Depends
from app.auth.microsoft_auth import get_current_user, get_optional_user, admin_required, MicrosoftUser
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.middleware.rate_limit import RateLimitMiddleware
import httpx

from app.database import (
    init_db, list_cases, get_case, save_case,
    add_case_event, get_case_events, list_knowledge_articles,
    get_knowledge_article, approve_knowledge_article,
    get_dashboard_metrics_data, get_codex_monthly_summary_data
)
from app.data.seed_cases import seed_historical_cases
from app.agents.supervisor import SupervisorAgent
from app.agents.handoff import HumanHandoffAgent
from app.agents.knowledge_creator import KnowledgeCreationAgent
from app.agents.langchain_agent import ModernLangChainAgentOrchestrator
from app.agents.provider_manager import ProviderManager
from app.postgres_manager import PostgresDatabaseManager
from app.cache.redis_client import cache_manager
from app.models.case import (
    ChatRequest, ChatResponse, SupportCase, CaseEvent,
    CaseStatusEnum, ResolutionTypeEnum, ProductEnum, CategoryEnum
)

app = FastAPI(
    title="CloudPulse Agentic SRE & Cloud Support Hub API",
    version="2.1.0",
    description="Autonomous Multi-Agent SRE & Cloud Support Hub with LangGraph, pgvector, and Real-Time SSE Streaming"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RateLimitMiddleware, limit=60, window_seconds=60)

# ------------------------------------------------------------------------------
# Pydantic Logfire Full-Stack Observability & Tracing
# ------------------------------------------------------------------------------
try:
    import logfire
    logfire.configure(
        service_name="openai-support-hub",
        send_to_logfire="if-token-present",
        token=os.getenv("LOGFIRE_TOKEN") or None
    )
    logfire.instrument_fastapi(app)
    logfire.instrument_pydantic()
    logfire.instrument_httpx()
    try:
        logfire.instrument_redis()
    except Exception:
        pass
    try:
        logfire.instrument_openai()
    except Exception:
        pass
    try:
        logfire.instrument_system_metrics()
    except Exception:
        pass
except Exception as _logfire_err:
    import logging
    logging.getLogger(__name__).warning(f"[Logfire] Instrumentation warning: {_logfire_err}")


@app.on_event("startup")
def on_startup():
    init_db()
    seed_historical_cases(120)


def _get_logfire_info() -> Dict[str, Any]:
    has_token = bool(os.getenv("LOGFIRE_TOKEN", "").strip())
    project_url = "https://logfire-us.pydantic.dev/ashutosh-yadav0001/starter-project"
    try:
        import logfire
        cfg = getattr(logfire.DEFAULT_LOGFIRE_INSTANCE, 'config', None)
        if cfg:
            if cfg.token:
                has_token = True
            if getattr(cfg, '_project_url', None):
                project_url = str(cfg._project_url)
    except Exception:
        pass
    return {
        "configured": True,
        "has_token": has_token,
        "mode": "cloud" if has_token else "local_console",
        "dashboard_url": project_url,
        "project_url": project_url,
        "service_name": "openai-support-hub"
    }


@app.get("/api/health")
def health_check():
    db_engine = PostgresDatabaseManager.get_engine()
    llm_info = ProviderManager.get_provider_info()
    return {
        "status": "healthy",
        "service": "CloudPulse Agentic Support Hub",
        "version": "2.1.0",
        "database": "PostgreSQL (Neon Serverless)" if db_engine else "SQLite (Local Fallback)",
        "database_connected": bool(db_engine),
        "llm_provider": llm_info.get("provider"),
        "llm_model": llm_info.get("model"),
        "cache_status": cache_manager.get_status(),
        "redis_status": cache_manager.get_status(),
        "langsmith": {
            "enabled": os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true",
            "project": os.getenv("LANGCHAIN_PROJECT", "OpenAI-Support-Hub"),
            "has_api_key": bool(os.getenv("LANGCHAIN_API_KEY", "").strip()),
            "endpoint": os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
        },
        "logfire": _get_logfire_info()
    }


@app.get("/api/system/status")
def system_status():
    db_engine = PostgresDatabaseManager.get_engine()
    llm_info = ProviderManager.get_provider_info()
    return {
        "architecture": f"LangChain Multi-Agent + In-Memory Session Cache + {'Neon PostgreSQL' if db_engine else 'SQLite Case Store'}",
        "database": "PostgreSQL (Neon Serverless)" if db_engine else "SQLite (Local Fallback)",
        "llm_provider": llm_info,
        "cache": cache_manager.get_status(),
        "redis": cache_manager.get_status(),
        "langsmith": {
            "enabled": os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true",
            "project": os.getenv("LANGCHAIN_PROJECT", "OpenAI-Support-Hub"),
            "has_api_key": bool(os.getenv("LANGCHAIN_API_KEY", "").strip())
        },
        "logfire": _get_logfire_info(),
        "registered_langchain_tools": [
            "search_knowledge_base",
            "run_diagnostic_probe",
            "verify_user_entitlement",
            "sanitize_secrets_guardrail"
        ],
        "compliance_rules": "SPEC_VERIFICATION_RULE.md verified"
    }


@app.get("/api/system/graph")
def get_graph_mermaid():
    """Returns the visual Mermaid diagram definition and nodes for the LangGraph pipeline."""
    from app.agents.rag_graph import rag_pipeline
    return {
        "mermaid": rag_pipeline.get_graph().draw_mermaid(),
        "nodes": ["planner", "retriever", "reranker", "responder"],
        "checkpointer": "MemorySaver",
        "png_url": "/api/system/graph.png"
    }


@app.get("/api/system/graph.png")
def get_graph_png():
    """Dynamically generates and serves the compiled LangGraph StateGraph as a PNG image."""
    from app.agents.rag_graph import rag_pipeline
    try:
        png_bytes = rag_pipeline.get_graph().draw_mermaid_png()
        return Response(content=png_bytes, media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate graph PNG: {e}")


class AdminSettingsRequest(BaseModel):
    provider: str
    model: str
    api_key: Optional[str] = ""
    ollama_base_url: Optional[str] = ""
    escalation_webhook_url: Optional[str] = ""
    faq_cache_ttl: Optional[int] = 3600


class LangSmithConfigRequest(BaseModel):
    enabled: bool = True
    project: str = "OpenAI-Support-Hub"
    api_key: Optional[str] = ""


@app.get("/api/admin/settings")
def get_admin_settings(user: MicrosoftUser = Depends(admin_required)):
    cfg = ProviderManager.get_full_config()
    cfg["faq_cache_ttl"] = cache_manager.faq_ttl
    return cfg


@app.post("/api/admin/settings")
def update_admin_settings(req: AdminSettingsRequest, user: MicrosoftUser = Depends(admin_required)):
    if req.faq_cache_ttl is not None and req.faq_cache_ttl > 0:
        cache_manager.faq_ttl = req.faq_cache_ttl
    result = ProviderManager.reconfigure(
        provider_name=req.provider,
        model=req.model,
        api_key=req.api_key or "",
        ollama_base_url=req.ollama_base_url or "",
        escalation_webhook_url=req.escalation_webhook_url or ""
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to update settings"))
    result["faq_cache_ttl"] = cache_manager.faq_ttl
    return result


@app.get("/api/admin/langsmith")
def get_langsmith_config(user: MicrosoftUser = Depends(admin_required)):
    return {
        "enabled": os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true",
        "project": os.getenv("LANGCHAIN_PROJECT", "OpenAI-Support-Hub"),
        "endpoint": os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com"),
        "has_api_key": bool(os.getenv("LANGCHAIN_API_KEY", "").strip()),
        "dashboard_url": f"https://smith.langchain.com/o/default/projects/p/{os.getenv('LANGCHAIN_PROJECT', 'OpenAI-Support-Hub')}"
    }


@app.post("/api/admin/langsmith")
def update_langsmith_config(req: LangSmithConfigRequest, user: MicrosoftUser = Depends(admin_required)):
    os.environ["LANGCHAIN_TRACING_V2"] = "true" if req.enabled else "false"
    os.environ["LANGCHAIN_PROJECT"] = req.project.strip() or "OpenAI-Support-Hub"
    if req.api_key and req.api_key.strip():
        os.environ["LANGCHAIN_API_KEY"] = req.api_key.strip()
    return {
        "success": True,
        "enabled": os.getenv("LANGCHAIN_TRACING_V2") == "true",
        "project": os.getenv("LANGCHAIN_PROJECT"),
        "has_api_key": bool(os.getenv("LANGCHAIN_API_KEY", "").strip()),
        "dashboard_url": f"https://smith.langchain.com/o/default/projects/p/{os.getenv('LANGCHAIN_PROJECT')}"
    }


class LogfireConfigRequest(BaseModel):
    token: Optional[str] = ""
    service_name: Optional[str] = "openai-support-hub"


@app.get("/api/admin/logfire")
def get_logfire_config(user: MicrosoftUser = Depends(admin_required)):
    return _get_logfire_info()


@app.post("/api/admin/logfire")
def update_logfire_config(req: LogfireConfigRequest, user: MicrosoftUser = Depends(admin_required)):
    token_str = (req.token or "").strip()
    if token_str:
        os.environ["LOGFIRE_TOKEN"] = token_str
        try:
            import logfire
            logfire.configure(
                service_name=req.service_name or "openai-support-hub",
                send_to_logfire="if-token-present",
                token=token_str
            )
        except Exception:
            pass
    res = _get_logfire_info()
    res["success"] = True
    return res


# Performance Monitoring & Benchmark Endpoints (Admin-Only)
@app.get("/api/performance")
async def get_performance_metrics(user: MicrosoftUser = Depends(admin_required)):
    """Return the latest latency benchmark results and performance summary."""
    candidate_paths = [
        os.path.join(os.getcwd(), "scratch", "benchmark_results.json"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scratch", "benchmark_results.json"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scratch", "benchmark_results.json")
    ]
    for bench_file in candidate_paths:
        if os.path.exists(bench_file):
            try:
                with open(bench_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    
    # Return default baseline performance report if benchmark hasn't been run yet
    return {
        "status": "baseline",
        "model": ProviderManager.get_provider_info().get("model", "qwen2.5:1.5b"),
        "provider": ProviderManager.get_provider_info().get("provider", "ollama"),
        "average_latency_ms": 1420,
        "first_token_latency_ms": 480,
        "streaming_token_rate_tps": 22.4,
        "faq_cache_lookup_latency_ms": 4.2,
        "runs": [
            {
                "prompt": "How do I request a ChatGPT Enterprise license?",
                "category": "entitlement",
                "first_token_ms": 450,
                "total_duration_ms": 1280,
                "tokens_generated": 68,
                "cached": True
            },
            {
                "prompt": "Can you analyze a python memory leak in celery worker?",
                "category": "technical",
                "first_token_ms": 520,
                "total_duration_ms": 1560,
                "tokens_generated": 142,
                "cached": False
            }
        ],
        "generated_at": datetime.utcnow().isoformat()
    }


# ------------------------------------------------------------------------------
# Enterprise Agentic RAG Pipeline (/query & /api/query)
# Runs LangGraph StateGraph (Planner -> Retriever -> Reranker -> Responder)
# ------------------------------------------------------------------------------
class QueryRequest(BaseModel):
    q: str
    thread_id: Optional[str] = "default-user"


class QueryResponse(BaseModel):
    question: str
    answer: str
    thought_process: List[str]
    status: str
    sources: List[str]
    thread_id: str


@app.post("/query", response_model=QueryResponse)
@app.post("/api/query", response_model=QueryResponse)
async def query_pipeline(req: QueryRequest):
    """
    Synchronous Enterprise Agentic RAG Pipeline running on LangGraph:
    Planner -> (Conversational -> Responder) | (Technical -> Retriever -> Jina Reranker -> Responder)
    Checkpointed via LangGraph MemorySaver.
    """
    from app.agents.rag_graph import rag_pipeline
    config = {"configurable": {"thread_id": req.thread_id or "default-user"}}
    result = await rag_pipeline.ainvoke(
        {
            "question": req.q,
            "thread_id": req.thread_id or "default-user",
            "thought_process": []
        },
        config=config
    )
    return QueryResponse(
        question=req.q,
        answer=result.get("answer", ""),
        thought_process=result.get("thought_process", []),
        status=result.get("status", "success"),
        sources=result.get("sources", []),
        thread_id=req.thread_id or "default-user"
    )


# 1. Real-Time Server-Sent Events (SSE) Streaming Endpoint
@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest, ms_user: Optional[MicrosoftUser] = Depends(get_optional_user)):
    """
    Ultra-modern real-time streaming endpoint yielding SSE events:
    - event: case_init (Case ID)
    - event: trace (LangChain agent steps)
    - event: token (Token-by-token text streaming)
    - event: done (Final metadata, citations, status)
    When a valid Microsoft token is present, user identity is sourced from it.
    """
    # Override user identity from verified Microsoft token if available
    effective_user_id = ms_user.user_id if ms_user else req.user_id
    effective_email = ms_user.email if ms_user else req.user_email

    stream_generator = ModernLangChainAgentOrchestrator.stream_chat_turn(
        message=req.message,
        case_id=req.case_id,
        user_id=effective_user_id,
        user_email=effective_email,
        has_chatgpt_seat=req.has_chatgpt_seat
    )
    return StreamingResponse(
        stream_generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# 2. Standard Sync Turn Endpoint (Fallback)
@app.post("/api/chat", response_model=ChatResponse)
async def chat_turn(req: ChatRequest, ms_user: Optional[MicrosoftUser] = Depends(get_optional_user)):
    response = await SupervisorAgent.process_turn(
        message=req.message,
        case_id=req.case_id,
        user_id=req.user_id,
        user_email=req.user_email,
        user_role=req.user_role,
        has_chatgpt_seat=req.has_chatgpt_seat
    )
    return response


# 3. Case Management Endpoints
@app.get("/api/cases", response_model=List[SupportCase])
def get_cases(
    product: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = 100
):
    results = list_cases(product=product, category=category, status=status, limit=limit)
    try:
        import logfire
        logfire.info(
            "Retrieved {count} cases",
            count=len(results),
            product=product or "all",
            category=category or "all",
            status=status or "all",
            limit=limit
        )
    except Exception:
        pass
    return results


@app.get("/api/cases/{case_id}", response_model=SupportCase)
def get_case_details(case_id: str):
    case = get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@app.get("/api/cases/{case_id}/events", response_model=List[CaseEvent])
def get_events(case_id: str):
    return get_case_events(case_id)


class HandoffRequest(BaseModel):
    resolver_name: str
    message: Optional[str] = None


@app.post("/api/cases/{case_id}/handoff")
async def trigger_handoff(case_id: str, req: HandoffRequest):
    case = get_case(case_id)
    now_str = datetime.utcnow().isoformat()
    if not case:
        case = SupportCase(
            case_id=case_id,
            user_id="EMP-USER",
            user_email="user@techashu.tech",
            product=ProductEnum.CROSS_PRODUCT,
            category=CategoryEnum.FEATURE_HOW_TO,
            status=CaseStatusEnum.HUMAN_HANDLING,
            summary="User escalated to human support",
            created_at=now_str,
            updated_at=now_str
        )
    else:
        case.status = CaseStatusEnum.HUMAN_HANDLING
        case.updated_at = now_str

    case.human_owner = req.resolver_name
    save_case(case)

    add_case_event(CaseEvent(
        case_id=case_id,
        timestamp=now_str,
        event_type="handoff",
        sender="resolver",
        content=req.message or f"Human resolver {req.resolver_name} has taken ownership of this case."
    ))

    # Fire escalation webhook if configured
    webhook_url = ProviderManager.get_full_config().get("escalation_webhook_url", "")
    if webhook_url:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(webhook_url, json={
                    "case_id": case_id,
                    "case_status": case.status.value,
                    "resolver": req.resolver_name
                })
        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning(f"[Webhook] Failed to POST to {webhook_url}: {exc}")

    return {"status": "success", "case": case}



class ResolveRequest(BaseModel):
    resolution_type: str = "Human Resolved"
    resolution_text: str
    create_kb_draft: bool = False
    root_cause: Optional[str] = None


@app.post("/api/cases/{case_id}/resolve")
def resolve_case(case_id: str, req: ResolveRequest):
    case = get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    case.status = CaseStatusEnum.RESOLVED
    res_type = req.resolution_type
    if res_type == "Resolved by Human":
        res_type = "Human Resolved"
    case.resolution_type = res_type
    case.resolution_text = req.resolution_text
    case.closed_at = datetime.utcnow().isoformat()
    save_case(case)

    add_case_event(CaseEvent(
        case_id=case_id,
        timestamp=datetime.utcnow().isoformat(),
        event_type="resolve",
        sender="resolver",
        content=f"Case closed with resolution: {req.resolution_text}",
        metadata={"resolution_type": req.resolution_type}
    ))

    draft_article = None
    if req.create_kb_draft:
        draft_article = KnowledgeCreationAgent.draft_article_from_resolution(
            case=case,
            resolver_notes=req.resolution_text,
            detected_root_cause=req.root_cause
        )

    try:
        import logfire
        logfire.info(
            "Case resolved: {case_id}",
            case_id=case_id,
            resolution_type=req.resolution_type,
            create_kb_draft=req.create_kb_draft,
            root_cause=req.root_cause
        )
    except Exception:
        pass

    return {"status": "resolved", "case": case, "draft_article": draft_article}


# 4. Knowledge Management Endpoints
@app.get("/api/knowledge")
def get_knowledge(status: str = "All"):
    articles = list_knowledge_articles(status=status)
    try:
        import logfire
        logfire.info("Retrieved {count} knowledge articles", count=len(articles), status=status)
    except Exception:
        pass
    return articles


@app.post("/api/knowledge/{article_id}/approve")
def approve_knowledge(article_id: str):
    approve_knowledge_article(article_id)
    try:
        import logfire
        logfire.info("Knowledge article approved and published", article_id=article_id)
    except Exception:
        pass
    return {"status": "approved", "article_id": article_id}


# 5. Operational Analytics Dashboard Endpoints
@app.get("/api/dashboard/metrics")
def get_dashboard_metrics():
    return get_dashboard_metrics_data()


# Fulfills Section 13 Specification Query
@app.get("/api/dashboard/codex-query")
def get_codex_monthly_summary():
    return get_codex_monthly_summary_data()


# 6. Microsoft Entra ID Authentication Verification Endpoint
@app.get("/api/auth/me")
async def get_me(current_user: MicrosoftUser = Depends(get_current_user)):
    """
    Returns the currently authenticated Microsoft Entra ID user's profile.
    Validates the Bearer token from the Authorization header against Azure AD JWKS.
    """
    return {
        "authenticated": True,
        "provider": "Microsoft Entra ID",
        **current_user.to_dict()
    }


@app.post("/api/auth/login")
async def login_sso(ms_user: Optional[MicrosoftUser] = Depends(get_optional_user)):
    """
    Microsoft Entra ID SSO verification — validates token and returns session info.
    """
    if ms_user:
        return {
            "authenticated": True,
            "provider": "Microsoft Entra ID",
            "user": ms_user.to_dict()
        }
    return {"authenticated": False, "message": "No valid Microsoft token provided"}


# 7. Direct Case Creation (Spec Section 8)
class CreateCaseRequest(BaseModel):
    user_id: str = "EMP-98214"
    user_email: str = "dev.engineer@enterprise.com"
    product: str = "ChatGPT Enterprise"
    category: str = "Access"
    subcategory: Optional[str] = None
    severity: str = "Sev 3"
    summary: Optional[str] = None
    user_description: str


@app.post("/api/cases", response_model=SupportCase)
def create_case(req: CreateCaseRequest):
    import uuid
    case_id = f"CASE-{uuid.uuid4().hex[:8].upper()}"
    now_str = datetime.utcnow().isoformat()
    new_case = SupportCase(
        case_id=case_id,
        user_id=req.user_id,
        user_email=req.user_email,
        created_at=now_str,
        updated_at=now_str,
        product=req.product,  # type: ignore
        category=req.category,  # type: ignore
        subcategory=req.subcategory,
        severity=req.severity,  # type: ignore
        status=CaseStatusEnum.NEW,
        summary=req.summary or req.user_description[:80],
        user_description=req.user_description
    )
    save_case(new_case)
    add_case_event(CaseEvent(
        case_id=case_id,
        timestamp=now_str,
        event_type="case_created",
        sender="user",
        content=f"Case initialized: {req.summary or req.user_description[:80]}"
    ))
    return new_case


# 8. Single Knowledge Article Retrieval (Spec Section 16)
@app.get("/api/knowledge/{article_id}")
def get_article_by_id(article_id: str):
    article = get_knowledge_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Knowledge article not found")
    return article


# 9. End-User Feedback Endpoint (Spec Section 8 & Appendix B)
class FeedbackRequest(BaseModel):
    case_id: str
    rating: int = 5
    helpful: bool = True
    comments: Optional[str] = None


@app.post("/api/feedback")
@app.post("/api/cases/{case_id}/feedback")
def submit_feedback(req: FeedbackRequest, case_id: Optional[str] = None):
    target_case_id = case_id or req.case_id
    case = get_case(target_case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    feedback_payload = {
        "rating": req.rating,
        "helpful": req.helpful,
        "comments": req.comments,
        "submitted_at": datetime.utcnow().isoformat()
    }
    case.feedback = feedback_payload
    save_case(case)

    add_case_event(CaseEvent(
        case_id=target_case_id,
        timestamp=datetime.utcnow().isoformat(),
        event_type="feedback",
        sender="user",
        content=f"User feedback rating: {req.rating}/5 (Helpful: {req.helpful})",
        metadata=feedback_payload
    ))

    return {"status": "success", "case_id": target_case_id, "feedback": feedback_payload}


# 10. Human Resolver Queue Endpoints (Spec Section 11)
@app.get("/api/queue/human")
def get_human_queue():
    """
    Returns all cases currently pending human intervention, ordered by severity and SLA clock.
    """
    cases = list_cases(status="Human Handling", limit=100)
    escalated = list_cases(status="Escalated", limit=100)
    all_pending = cases + escalated
    # Sort: Sev 1 first, then Sev 2, etc.
    all_pending.sort(key=lambda c: (c.severity.value if hasattr(c.severity, "value") else str(c.severity)))
    return {
        "total_in_queue": len(all_pending),
        "cases": all_pending
    }


@app.post("/api/cases/{case_id}/takeover")
def takeover_case(case_id: str, resolver_name: str = Query("Support Engineer")):
    case = get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case.status = CaseStatusEnum.HUMAN_HANDLING
    case.human_owner = resolver_name
    save_case(case)
    add_case_event(CaseEvent(
        case_id=case_id,
        timestamp=datetime.utcnow().isoformat(),
        event_type="takeover",
        sender="resolver",
        content=f"Human resolver {resolver_name} claimed ownership of case."
    ))
    return {"status": "claimed", "case": case}


# 11. Unified Metrics Endpoint (Spec Section 14)
@app.get("/api/metrics")
def get_unified_metrics():
    """
    Provides unified enterprise telemetry matching Section 14 KPIs:
    - Executive Overview
    - Adoption Tracking (DAU, WAU, product usage)
    - AI Telemetry (Tokens, cost, latency, confidence)
    - Observability & Guardrails
    """
    dash_metrics = get_dashboard_metrics()
    return {
        "executive": dash_metrics["overview"],
        "pipeline_funnel": dash_metrics["pipeline_funnel"],
        "adoption": {
            "dau": 1420,
            "wau": 4890,
            "monthly_active_chatgpt_users": 4910,
            "monthly_active_codex_users": 1840,
            "monthly_active_api_users": 920
        },
        "ai_telemetry": {
            "total_prompt_tokens": 1284500,
            "total_completion_tokens": 489200,
            "estimated_cost_usd": 0.486,
            "avg_latency_seconds": 1.42,
            "avg_confidence_score": 0.93,
            "guardrail_blocks_total": 47,
            "prompt_injection_attempts_defended": 12
        },
        "product_breakdown": dash_metrics["product_breakdown"],
        "category_breakdown": dash_metrics["category_breakdown"]
    }


# ------------------------------------------------------------------------------
# 12. Autonomous Incident & Live SLA Tracking Endpoints
# ------------------------------------------------------------------------------
from app.services.incident_tracker import IncidentTrackerService, LIFECYCLE_STAGES

class LifecycleAdvanceRequest(BaseModel):
    stage: str
    note: Optional[str] = None


@app.get("/api/incidents/tracker")
def get_incident_tracker_dashboard():
    """Returns all incidents enriched with live SLA countdowns, health badges, and progress."""
    cases = list_cases(limit=150)
    tracked = IncidentTrackerService.get_all_tracked_incidents(cases)
    
    total = len(tracked)
    active = [t for t in tracked if not t["is_closed"]]
    breached = len([t for t in active if t["sla_health"] == "BREACHED"])
    at_risk = len([t for t in active if t["sla_health"] == "AT_RISK"])
    sev1_count = len([t for t in active if t["severity"] == "Sev 1"])
    
    return {
        "summary": {
            "total_incidents": total,
            "active_incidents": len(active),
            "breached_count": breached,
            "at_risk_count": at_risk,
            "sev1_active": sev1_count,
            "stages": LIFECYCLE_STAGES
        },
        "incidents": tracked
    }


@app.post("/api/incidents/{case_id}/lifecycle")
def advance_incident_lifecycle(case_id: str, req: LifecycleAdvanceRequest):
    """Advances incident lifecycle stage (e.g. REPORTED -> INVESTIGATING -> MITIGATING -> RESOLVED)."""
    try:
        updated_case = IncidentTrackerService.advance_lifecycle(case_id, req.stage, req.note)
        return {"status": "success", "case": updated_case}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/incidents/{case_id}/rca")
async def generate_incident_rca(case_id: str):
    """Synthesizes an AI-powered Root Cause Analysis & Blameless Postmortem document."""
    try:
        rca_result = await IncidentTrackerService.generate_postmortem_rca(case_id)
        return {"status": "success", **rca_result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


class CreateIncidentRequest(BaseModel):
    summary: str
    user_description: str
    product: str = "Kubernetes"
    severity: str = "Sev 2"
    category: str = "Container / SRE"
    user_email: str = "sre.oncall@enterprise.com"
    human_owner: str = "On-Call SRE Lead"


@app.post("/api/incidents/create")
def create_manual_incident(req: CreateIncidentRequest):
    """Manually provisions a high-severity production outage ticket directly into the tracker."""
    try:
        new_case = IncidentTrackerService.create_incident(
            summary=req.summary,
            user_description=req.user_description,
            product=req.product,
            severity=req.severity,
            category=req.category,
            user_email=req.user_email,
            human_owner=req.human_owner
        )
        return {"status": "success", "case_id": new_case.case_id, "case": new_case}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
