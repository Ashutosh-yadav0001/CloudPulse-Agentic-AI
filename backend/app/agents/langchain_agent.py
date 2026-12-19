import asyncio
import json
import re
import uuid
from datetime import datetime
from typing import AsyncGenerator, Dict, Any, List, Optional

from langchain_core.tools import tool
from app.models.case import (
    SupportCase, ProductEnum, CategoryEnum, SeverityEnum,
    CaseStatusEnum, ResolutionTypeEnum, AgentTraceStep, TargetQueueEnum
)
from app.agents.guardrails import SecurityGuardrailAgent
from app.agents.retrieval import KnowledgeRetrievalAgent
from app.agents.diagnostic import DiagnosticAgent
from app.agents.entitlement import EntitlementRoutingAgent
from app.agents.handoff import HumanHandoffAgent
from app.agents.supervisor import SupervisorAgent
from app.cache.redis_client import cache_manager
from app.database import get_case, save_case, add_case_event, CaseEvent

try:
    from langsmith import traceable
except ImportError:
    def traceable(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

try:
    import logfire
    HAS_LOGFIRE = True
except ImportError:
    HAS_LOGFIRE = False


# 1. Expandable LangChain Tools
@tool
def search_knowledge_base(query: str, product: Optional[str] = None) -> List[Dict[str, Any]]:
    """Searches official CloudPulse support knowledge base and returns ranked SOP runbooks with confidence scores."""
    return KnowledgeRetrievalAgent.search(query, product=product, top_k=2)


@tool
def run_diagnostic_probe(issue_type: str, details: Optional[str] = None) -> Dict[str, Any]:
    """Runs automated workstation probes for proxy errors, socket timeouts, and file constraints."""
    if "codex" in issue_type.lower():
        return DiagnosticAgent.run_codex_diagnostics(details or "")
    return DiagnosticAgent.run_file_upload_diagnostics("analysis_report.pdf", 45.0)


@tool
def verify_user_entitlement(email: str, has_chatgpt_seat: bool = False) -> Dict[str, Any]:
    """Validates corporate identity, SSO session status, and active product seat provisioning."""
    return EntitlementRoutingAgent.check_user_entitlement(email, has_chatgpt_seat)


@tool
def sanitize_secrets_guardrail(prompt: str) -> Dict[str, Any]:
    """Scans and masks credentials, passwords, private keys, and detects security escalation incidents."""
    sanitized, detected, warnings, is_incident = SecurityGuardrailAgent.inspect_and_sanitize(prompt)
    return {
        "sanitized_content": sanitized,
        "secret_detected": detected,
        "warnings": warnings,
        "is_security_incident": is_incident
    }


class ModernLangChainAgentOrchestrator:
    """
    Modern LangChain Supervisor agent orchestrating specialized tools,
    Redis session caching, and streaming response delivery.
    """

    @classmethod
    @traceable(name="EMMa Support Orchestrator", run_type="chain")
    async def stream_chat_turn(
        cls,
        message: str,
        case_id: Optional[str] = None,
        user_id: str = "EMP-98214",
        user_email: str = "dev.engineer@enterprise.com",
        has_chatgpt_seat: bool = False
    ) -> AsyncGenerator[str, None]:
        
        # 1. Initialize or fetch case
        if not case_id:
            case_id = f"CASE-{uuid.uuid4().hex[:8].upper()}"
        
        # Root Logfire Span
        logfire_span = None
        if HAS_LOGFIRE:
            try:
                logfire_span = logfire.span(
                    "EMMA Multi-Agent Chat: {msg_preview}",
                    msg_preview=message[:60],
                    case_id=case_id,
                    user_id=user_id,
                    user_email=user_email,
                    has_chatgpt_seat=has_chatgpt_seat
                )
                logfire_span.__enter__()
            except Exception:
                logfire_span = None

        try:
            # Yield initial case metadata event
            yield f"event: case_init\ndata: {json.dumps({'case_id': case_id})}\n\n"

            # Cache turn in native in-memory session memory
            cache_manager.append_message_history(case_id, "user", message)

            # 2. Step 1: NeMo Semantic Guardrail & Secret Inspection Execution
            if HAS_LOGFIRE:
                try:
                    with logfire.span("SecurityGuardrailAgent.ainspect_and_sanitize", prompt_len=len(message)):
                        sanitized_content, secret_detected, warnings, is_incident, nemo_refusal = (
                            await SecurityGuardrailAgent.ainspect_and_sanitize(message)
                        )
                        logfire.info(
                            "Guardrail evaluated prompt",
                            secret_detected=secret_detected,
                            warnings=warnings,
                            is_incident=is_incident,
                            nemo_refusal=nemo_refusal
                        )
                except Exception:
                    sanitized_content, secret_detected, warnings, is_incident, nemo_refusal = (
                        await SecurityGuardrailAgent.ainspect_and_sanitize(message)
                    )
            else:
                sanitized_content, secret_detected, warnings, is_incident, nemo_refusal = (
                    await SecurityGuardrailAgent.ainspect_and_sanitize(message)
                )
            
            trace_step_1 = {
                "agent": "LangChain::SecurityGuardrail (NeMo)",
                "action": "Semantic Rail Inspection & Credential Redaction",
                "confidence": 1.0 if not secret_detected and not is_incident else 0.99,
                "details": {
                    "secret_detected": secret_detected,
                    "warnings": warnings,
                    "is_incident": is_incident,
                    "nemo_blocked": nemo_refusal is not None,
                    "nemo_refusal": nemo_refusal
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            yield f"event: trace\ndata: {json.dumps(trace_step_1)}\n\n"
            await asyncio.sleep(0.08)

            conversation_history = cache_manager.get_message_history(case_id)

            # If security incident / jailbreak detected, bypass downstream tools and escalate immediately
            if not is_incident:
                # 3. Step 2: Entitlement Lookup Tool
                if HAS_LOGFIRE:
                    try:
                        with logfire.span("EntitlementRoutingAgent", email=user_email, has_seat=has_chatgpt_seat):
                            entitlement_result = verify_user_entitlement.invoke({
                                "email": user_email,
                                "has_chatgpt_seat": has_chatgpt_seat
                            })
                            logfire.info(
                                "Entitlement verified",
                                user_state=entitlement_result.get("user_state"),
                                sso_status=entitlement_result.get("sso_status")
                            )
                    except Exception:
                        entitlement_result = verify_user_entitlement.invoke({
                            "email": user_email,
                            "has_chatgpt_seat": has_chatgpt_seat
                        })
                else:
                    entitlement_result = verify_user_entitlement.invoke({
                        "email": user_email,
                        "has_chatgpt_seat": has_chatgpt_seat
                    })
                trace_step_2 = {
                    "agent": "LangChain::EntitlementAgent",
                    "action": "Corporate SSO & Provisioning Validation",
                    "confidence": 0.98,
                    "details": {
                        "user_state": entitlement_result.get("user_state", "Unprovisioned / Prospective User"),
                        "sso_session": entitlement_result.get("sso_status", "Active Entra ID Session")
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }
                yield f"event: trace\ndata: {json.dumps(trace_step_2)}\n\n"
                await asyncio.sleep(0.08)

                # 4. Supervisor Classification & Knowledge Tool
                prod, cat, sub, sev = SupervisorAgent._classify_intent(
                    sanitized_content,
                    conversation_history
                )
                if HAS_LOGFIRE:
                    try:
                        logfire.info(
                            "Supervisor Intent Classified",
                            product=prod.value,
                            category=cat.value,
                            severity=sev.value,
                            confidence=0.94
                        )
                    except Exception:
                        pass
                trace_step_3 = {
                    "agent": "LangChain::SupervisorRouter",
                    "action": "Intent & Taxonomy Routing",
                    "confidence": 0.94,
                    "details": {
                        "product": prod.value,
                        "category": cat.value,
                        "severity": sev.value
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }
                yield f"event: trace\ndata: {json.dumps(trace_step_3)}\n\n"
                await asyncio.sleep(0.08)

                # Knowledge Tool Call
                if HAS_LOGFIRE:
                    try:
                        with logfire.span("KnowledgeRetrievalAgent", query=sanitized_content[:80], product=prod.value):
                            retrieval_results = search_knowledge_base.invoke({
                                "query": sanitized_content,
                                "product": prod.value
                            })
                            if retrieval_results:
                                logfire.info(
                                    "Knowledge SOPs Matched",
                                    top_article=retrieval_results[0]["article"]["title"],
                                    article_id=retrieval_results[0]["article"]["article_id"],
                                    confidence=retrieval_results[0]["confidence"]
                                )
                    except Exception:
                        retrieval_results = search_knowledge_base.invoke({
                            "query": sanitized_content,
                            "product": prod.value
                        })
                else:
                    retrieval_results = search_knowledge_base.invoke({
                        "query": sanitized_content,
                        "product": prod.value
                    })

                citations = []
                if retrieval_results:
                    citations = [
                        {
                            "article_id": r["article"]["article_id"],
                            "title": r["article"]["title"],
                            "source": r["article"]["source"],
                            "confidence": r["confidence"]
                        }
                        for r in retrieval_results
                    ]
                    trace_step_4 = {
                        "agent": "LangChain::KnowledgeRetriever",
                        "action": "RAG SOP Citation Retrieval",
                        "confidence": retrieval_results[0]["confidence"],
                        "details": {
                            "top_article_id": retrieval_results[0]["article"]["article_id"],
                            "top_title": retrieval_results[0]["article"]["title"]
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    yield f"event: trace\ndata: {json.dumps(trace_step_4)}\n\n"
                    await asyncio.sleep(0.08)

                # Diagnostic Tool Call (if applicable)
                diagnostics = {}
                if "codex" in message.lower() and any(w in message.lower() for w in ["error", "cli", "proxy", "fail", "econnrefused"]):
                    if HAS_LOGFIRE:
                        try:
                            with logfire.span("DiagnosticProbeAgent", issue_type="Codex"):
                                diagnostics = run_diagnostic_probe.invoke({"issue_type": "Codex", "details": message})
                                logfire.info("Diagnostic probe completed", results=diagnostics)
                        except Exception:
                            diagnostics = run_diagnostic_probe.invoke({"issue_type": "Codex", "details": message})
                    else:
                        diagnostics = run_diagnostic_probe.invoke({"issue_type": "Codex", "details": message})

                    trace_step_5 = {
                        "agent": "LangChain::DiagnosticProbe",
                        "action": "Workstation Environment Probe",
                        "confidence": 0.92,
                        "details": diagnostics,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    yield f"event: trace\ndata: {json.dumps(trace_step_5)}\n\n"
                    await asyncio.sleep(0.08)

            # 5. Full Turn Execution via Supervisor (with conversation history)
            if HAS_LOGFIRE:
                try:
                    with logfire.span("SupervisorAgent.process_turn", case_id=case_id):
                        full_response = await SupervisorAgent.process_turn(
                            message=message,
                            case_id=case_id,
                            user_id=user_id,
                            user_email=user_email,
                            has_chatgpt_seat=has_chatgpt_seat,
                            conversation_history=conversation_history
                        )
                        logfire.info(
                            "AI Turn Completed",
                            case_id=case_id,
                            resolution_type=str(full_response.resolution_type),
                            status=str(full_response.status),
                            can_escalate=full_response.can_escalate
                        )
                except Exception:
                    full_response = await SupervisorAgent.process_turn(
                        message=message,
                        case_id=case_id,
                        user_id=user_id,
                        user_email=user_email,
                        has_chatgpt_seat=has_chatgpt_seat,
                        conversation_history=conversation_history
                    )
            else:
                full_response = await SupervisorAgent.process_turn(
                    message=message,
                    case_id=case_id,
                    user_id=user_id,
                    user_email=user_email,
                    has_chatgpt_seat=has_chatgpt_seat,
                    conversation_history=conversation_history
                )

            # 6. Stream reply tokens smoothly to frontend with valid SSE formatting
            reply_text = full_response.reply
            words = re.split(r"(\s+)", reply_text)
            for chunk in words:
                if not chunk:
                    continue
                yield f"event: token\ndata: {json.dumps({'token': chunk})}\n\n"
                await asyncio.sleep(0.012)  # Natural typing cadence

            # Cache AI reply in in-memory session cache
            cache_manager.append_message_history(case_id, "ai", reply_text)

            # Detect if this was a clarification response
            needs_clarification = (
                full_response.supervisor_decision is not None and
                getattr(full_response.supervisor_decision, "next_action", "") == "clarification_requested"
            )

            # 7. Final Completion Metadata Event
            metadata_event = {
                "case_id": full_response.case_id,
                "product": full_response.product,
                "category": full_response.category,
                "severity": full_response.severity,
                "status": full_response.status,
                "resolution_type": full_response.resolution_type,
                "citations": full_response.citations,
                "suggested_actions": full_response.suggested_actions,
                "can_escalate": full_response.can_escalate,
                "reply": reply_text,
                "needs_clarification": needs_clarification,
                "cached": True,
                "redis_cached": False
            }
            yield f"event: done\ndata: {json.dumps(metadata_event)}\n\n"
        except Exception as stream_err:
            import logging
            logging.getLogger(__name__).exception(f"stream_chat_turn error for {case_id}: {stream_err}")
            fallback_text = (
                "I hit a temporary processing issue while analyzing that request. "
                "Please retry in a moment or click **No -> Transfer to Human Support** if urgent."
            )
            yield f"event: token\ndata: {json.dumps({'token': fallback_text})}\n\n"
            yield f"event: done\ndata: {json.dumps({'case_id': case_id, 'reply': fallback_text, 'can_escalate': True, 'needs_clarification': False})}\n\n"
        finally:
            if logfire_span:
                try:
                    logfire_span.__exit__(None, None, None)
                except Exception:
                    pass
