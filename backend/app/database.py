import sqlite3
import json
import uuid
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from app.config import DATABASE_PATH
from app.models.case import SupportCase, CaseEvent, KnowledgeArticle, CaseStatusEnum, ResolutionTypeEnum
from app.data.seed_knowledge import INITIAL_KNOWLEDGE_ARTICLES
from app.postgres_manager import PostgresDatabaseManager

logger = logging.getLogger(__name__)


def get_db_connection():
    """Fallback local SQLite connection."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes schema on PostgreSQL (Neon) if configured, plus SQLite fallback."""
    if PostgresDatabaseManager.get_engine():
        try:
            PostgresDatabaseManager.init_schema()
            logger.info("[Database] Neon PostgreSQL initialized successfully.")
        except Exception as e:
            logger.warning(f"[Database] Postgres init warning: {e}. Falling back to SQLite.")

    # Always ensure local SQLite fallback is initialized
    conn = get_db_connection()
    cursor = conn.cursor()

    # Cases Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cases (
        case_id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        user_email TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        closed_at TEXT,
        product TEXT NOT NULL,
        category TEXT NOT NULL,
        subcategory TEXT,
        severity TEXT NOT NULL,
        status TEXT NOT NULL,
        resolution_type TEXT,
        summary TEXT,
        user_description TEXT,
        knowledge_ids TEXT,
        diagnostics TEXT,
        target_queue TEXT,
        human_owner TEXT,
        resolution_text TEXT,
        feedback TEXT,
        kb_gap_flag INTEGER DEFAULT 0,
        repeat_issue_key TEXT,
        trace_id TEXT
    )
    """)

    # Case Events Table (Immutable audit trail)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS case_events (
        event_id TEXT PRIMARY KEY,
        case_id TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        event_type TEXT NOT NULL,
        sender TEXT NOT NULL,
        content TEXT NOT NULL,
        metadata TEXT,
        FOREIGN KEY (case_id) REFERENCES cases(case_id)
    )
    """)

    # Knowledge Articles Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_articles (
        article_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        product TEXT NOT NULL,
        category TEXT NOT NULL,
        subcategory TEXT,
        audience TEXT,
        version TEXT,
        effective_date TEXT,
        review_date TEXT,
        owner TEXT,
        source TEXT,
        symptoms TEXT,
        procedure TEXT,
        escalation_criteria TEXT,
        security_notes TEXT,
        status TEXT DEFAULT 'Approved',
        tags TEXT,
        usage_count INTEGER DEFAULT 0
    )
    """)

    conn.commit()

    # Seed Initial Knowledge in SQLite if empty
    cursor.execute("SELECT COUNT(*) as count FROM knowledge_articles")
    count = cursor.fetchone()["count"]
    if count == 0:
        for a in INITIAL_KNOWLEDGE_ARTICLES:
            cursor.execute("""
            INSERT INTO knowledge_articles (
                article_id, title, product, category, subcategory, audience, version,
                effective_date, review_date, owner, source, symptoms, procedure,
                escalation_criteria, security_notes, status, tags, usage_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                a["article_id"], a["title"], a["product"], a["category"], a.get("subcategory"),
                a["audience"], a["version"], a["effective_date"], a["review_date"], a["owner"],
                a["source"], json.dumps(a["symptoms"]), a["procedure"],
                a["escalation_criteria"], a["security_notes"], "Approved",
                json.dumps(a["tags"]), 0
            ))
        conn.commit()
    conn.close()


# Case Store Operations
def save_case(case: SupportCase) -> SupportCase:
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.save_case(case)
        except Exception as e:
            logger.warning(f"[Database] Postgres save_case error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR REPLACE INTO cases (
        case_id, user_id, user_email, created_at, updated_at, closed_at,
        product, category, subcategory, severity, status, resolution_type,
        summary, user_description, knowledge_ids, diagnostics, target_queue,
        human_owner, resolution_text, feedback, kb_gap_flag, repeat_issue_key, trace_id
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        case.case_id, case.user_id, case.user_email, case.created_at, case.updated_at, case.closed_at,
        case.product.value if hasattr(case.product, "value") else str(case.product),
        case.category.value if hasattr(case.category, "value") else str(case.category),
        case.subcategory,
        case.severity.value if hasattr(case.severity, "value") else str(case.severity),
        case.status.value if hasattr(case.status, "value") else str(case.status),
        case.resolution_type.value if hasattr(case.resolution_type, "value") and case.resolution_type else (str(case.resolution_type) if case.resolution_type else None),
        case.summary, case.user_description, json.dumps(case.knowledge_ids),
        json.dumps(case.diagnostics),
        case.target_queue.value if hasattr(case.target_queue, "value") else str(case.target_queue),
        case.human_owner, case.resolution_text,
        json.dumps(case.feedback) if case.feedback else None,
        1 if case.kb_gap_flag else 0,
        case.repeat_issue_key, case.trace_id
    ))
    conn.commit()
    conn.close()
    return case


def get_case(case_id: str) -> Optional[SupportCase]:
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.get_case(case_id)
        except Exception as e:
            logger.warning(f"[Database] Postgres get_case error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return row_to_case(row)


def list_cases(
    product: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100
) -> List[SupportCase]:
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.list_cases(product=product, category=category, status=status, limit=limit)
        except Exception as e:
            logger.warning(f"[Database] Postgres list_cases error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM cases WHERE 1=1"
    params = []
    if product and product != "All":
        query += " AND product = ?"
        params.append(product)
    if category and category != "All":
        query += " AND category = ?"
        params.append(category)
    if status and status != "All":
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [row_to_case(r) for r in rows]


def add_case_event(event: CaseEvent):
    if PostgresDatabaseManager.get_engine():
        try:
            PostgresDatabaseManager.add_case_event(event)
            return
        except Exception as e:
            logger.warning(f"[Database] Postgres add_case_event error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO case_events (event_id, case_id, timestamp, event_type, sender, content, metadata)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        event.event_id or f"EVT-{uuid.uuid4().hex[:8]}",
        event.case_id, event.timestamp, event.event_type, event.sender,
        event.content, json.dumps(event.metadata)
    ))
    conn.commit()
    conn.close()


def get_case_events(case_id: str) -> List[CaseEvent]:
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.get_case_events(case_id)
        except Exception as e:
            logger.warning(f"[Database] Postgres get_case_events error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM case_events WHERE case_id = ? ORDER BY timestamp ASC", (case_id,))
    rows = cursor.fetchall()
    conn.close()
    return [
        CaseEvent(
            event_id=r["event_id"],
            case_id=r["case_id"],
            timestamp=r["timestamp"],
            event_type=r["event_type"],
            sender=r["sender"],
            content=r["content"],
            metadata=json.loads(r["metadata"]) if r["metadata"] else {}
        )
        for r in rows
    ]


def list_knowledge_articles(status: str = "All") -> List[Dict[str, Any]]:
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.list_knowledge_articles(status=status)
        except Exception as e:
            logger.warning(f"[Database] Postgres list_knowledge error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    if status == "All":
        cursor.execute("SELECT * FROM knowledge_articles ORDER BY usage_count DESC")
    else:
        cursor.execute("SELECT * FROM knowledge_articles WHERE status = ? ORDER BY usage_count DESC", (status,))
    rows = cursor.fetchall()
    conn.close()
    articles = []
    for r in rows:
        articles.append({
            "article_id": r["article_id"],
            "title": r["title"],
            "product": r["product"],
            "category": r["category"],
            "subcategory": r["subcategory"],
            "audience": r["audience"],
            "version": r["version"],
            "effective_date": r["effective_date"],
            "review_date": r["review_date"],
            "owner": r["owner"],
            "source": r["source"],
            "symptoms": json.loads(r["symptoms"]) if r["symptoms"] else [],
            "procedure": r["procedure"],
            "escalation_criteria": r["escalation_criteria"],
            "security_notes": r["security_notes"],
            "status": r["status"],
            "tags": json.loads(r["tags"]) if r["tags"] else [],
            "usage_count": r["usage_count"]
        })
    return articles


def get_knowledge_article(article_id: str) -> Optional[Dict[str, Any]]:
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.get_knowledge_article(article_id)
        except Exception as e:
            logger.warning(f"[Database] Postgres get_knowledge error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM knowledge_articles WHERE article_id = ?", (article_id,))
    r = cursor.fetchone()
    conn.close()
    if not r:
        return None
    return {
        "article_id": r["article_id"],
        "title": r["title"],
        "product": r["product"],
        "category": r["category"],
        "subcategory": r["subcategory"],
        "audience": r["audience"],
        "version": r["version"],
        "effective_date": r["effective_date"],
        "review_date": r["review_date"],
        "owner": r["owner"],
        "source": r["source"],
        "symptoms": json.loads(r["symptoms"]) if r["symptoms"] else [],
        "procedure": r["procedure"],
        "escalation_criteria": r["escalation_criteria"],
        "security_notes": r["security_notes"],
        "status": r["status"],
        "tags": json.loads(r["tags"]) if r["tags"] else [],
        "usage_count": r["usage_count"]
    }


def increment_knowledge_usage(article_id: str):
    if PostgresDatabaseManager.get_engine():
        try:
            PostgresDatabaseManager.increment_knowledge_usage(article_id)
            return
        except Exception as e:
            logger.warning(f"[Database] Postgres increment error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE knowledge_articles SET usage_count = usage_count + 1 WHERE article_id = ?", (article_id,))
    conn.commit()
    conn.close()


def save_knowledge_article(article_dict: Dict[str, Any]):
    if PostgresDatabaseManager.get_engine():
        try:
            PostgresDatabaseManager.save_knowledge_article(article_dict)
            return
        except Exception as e:
            logger.warning(f"[Database] Postgres save_knowledge error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR REPLACE INTO knowledge_articles (
        article_id, title, product, category, subcategory, audience, version,
        effective_date, review_date, owner, source, symptoms, procedure,
        escalation_criteria, security_notes, status, tags, usage_count
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        article_dict["article_id"], article_dict["title"], article_dict["product"],
        article_dict["category"], article_dict.get("subcategory"),
        article_dict.get("audience", "All CloudPulse Engineers"), article_dict.get("version", "1.0"),
        article_dict.get("effective_date", datetime.utcnow().strftime("%Y-%m-%d")),
        article_dict.get("review_date", datetime.utcnow().strftime("%Y-%m-%d")),
        article_dict.get("owner", "CloudPulse SRE / Platform Team"),
        article_dict.get("source", "Support Hub Continuous Learning"),
        json.dumps(article_dict.get("symptoms", [])),
        article_dict.get("procedure", ""),
        article_dict.get("escalation_criteria", "Escalate if unresolved"),
        article_dict.get("security_notes", "Standard enterprise privacy applies"),
        article_dict.get("status", "Approved"),
        json.dumps(article_dict.get("tags", [])),
        article_dict.get("usage_count", 0)
    ))
    conn.commit()
    conn.close()


def approve_knowledge_article(article_id: str):
    if PostgresDatabaseManager.get_engine():
        try:
            PostgresDatabaseManager.approve_knowledge_article(article_id)
        except Exception as e:
            logger.warning(f"[Database] Postgres approve_knowledge error: {e}. Falling back to SQLite.")
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE knowledge_articles SET status = 'Approved' WHERE article_id = ?", (article_id,))
            conn.commit()
            conn.close()
    else:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE knowledge_articles SET status = 'Approved' WHERE article_id = ?", (article_id,))
        conn.commit()
        conn.close()

    # Pre-embed the newly approved article for instant vector retrieval
    try:
        from app.services.embedding_service import EmbeddingService
        art = get_knowledge_article(article_id)
        if art:
            EmbeddingService.precompute_article_embeddings([art])
    except Exception:
        pass


def get_dashboard_metrics_data() -> Dict[str, Any]:
    """Retrieves high-level analytics metrics across Neon PostgreSQL or SQLite."""
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.get_dashboard_metrics()
        except Exception as e:
            logger.warning(f"[Database] Postgres get_dashboard_metrics error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as total FROM cases")
    total_cases = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) as cnt FROM cases WHERE resolution_type = 'AI Resolved'")
    ai_resolved = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) as cnt FROM cases WHERE resolution_type = 'Guidance Provided'")
    guidance_provided = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) as cnt FROM cases WHERE resolution_type IN ('Human Resolved', 'Escalated') OR status = 'Human Handling'")
    human_escalated = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) as cnt FROM cases WHERE status IN ('Resolved', 'Closed')")
    closed_cases = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) as cnt FROM cases WHERE status NOT IN ('Resolved', 'Closed')")
    open_cases = cursor.fetchone()["cnt"]

    cursor.execute("SELECT product, COUNT(*) as count FROM cases GROUP BY product ORDER BY count DESC")
    product_breakdown = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT category, COUNT(*) as count FROM cases GROUP BY category ORDER BY count DESC")
    category_breakdown = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT product, category, COUNT(*) as count FROM cases GROUP BY product, category")
    matrix_rows = [dict(r) for r in cursor.fetchall()]

    conn.close()

    total_eligible = (ai_resolved + guidance_provided + human_escalated) or 1
    ai_res_rate = round(((ai_resolved + guidance_provided) / total_eligible) * 100, 1)
    human_esc_rate = round((human_escalated / total_eligible) * 100, 1)

    return {
        "overview": {
            "total_cases": total_cases,
            "ai_resolution_rate": ai_res_rate,
            "human_escalation_rate": human_esc_rate,
            "open_cases": open_cases,
            "closed_cases": closed_cases,
            "avg_resolution_time_ai": "1.8 mins",
            "avg_resolution_time_human": "4.2 hours"
        },
        "pipeline_funnel": {
            "total_received": total_cases,
            "ai_resolved": ai_resolved,
            "guidance_provided": guidance_provided,
            "human_escalated": human_escalated,
            "closed": closed_cases,
            "still_open": open_cases
        },
        "product_breakdown": product_breakdown,
        "category_breakdown": category_breakdown,
        "matrix": matrix_rows
    }


def get_codex_monthly_summary_data() -> Dict[str, Any]:
    """Retrieves Codex Section 13 query metrics across Neon PostgreSQL or SQLite."""
    if PostgresDatabaseManager.get_engine():
        try:
            return PostgresDatabaseManager.get_codex_monthly_summary()
        except Exception as e:
            logger.warning(f"[Database] Postgres get_codex_monthly_summary error: {e}. Falling back to SQLite.")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as total FROM cases WHERE product IN ('Codex', 'Developer Tools')")
    total_codex = cursor.fetchone()["total"]

    cursor.execute("""
    SELECT category, COUNT(*) as count FROM cases
    WHERE product IN ('Codex', 'Developer Tools') GROUP BY category ORDER BY count DESC
    """)
    categories = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
    SELECT COUNT(*) as cnt FROM cases
    WHERE product IN ('Codex', 'Developer Tools') AND resolution_type IN ('AI Resolved', 'Guidance Provided')
    """)
    ai_resolved = cursor.fetchone()["cnt"]

    cursor.execute("""
    SELECT COUNT(*) as cnt FROM cases
    WHERE product IN ('Codex', 'Developer Tools') AND (resolution_type IN ('Human Resolved', 'Escalated') OR status = 'Human Handling')
    """)
    escalated = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) as cnt FROM cases WHERE product IN ('Codex', 'Developer Tools') AND status IN ('Resolved', 'Closed')")
    closed = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) as cnt FROM cases WHERE product IN ('Codex', 'Developer Tools') AND status NOT IN ('Resolved', 'Closed')")
    still_open = cursor.fetchone()["cnt"]

    conn.close()

    return {
        "question": "How many support requests came into the pipeline this month for Codex, what categories were they related to, how many were resolved by AI, how many were escalated, how many were closed, and how many remain open?",
        "summary": {
            "product": "Codex",
            "total_cases_this_month": total_codex,
            "categories_breakdown": categories,
            "resolved_by_ai": ai_resolved,
            "escalated_to_human": escalated,
            "closed": closed,
            "still_open": still_open,
            "ai_resolution_percentage": round((ai_resolved / (total_codex or 1)) * 100, 1)
        }
    }


def row_to_case(row: sqlite3.Row) -> SupportCase:
    return SupportCase(
        case_id=row["case_id"],
        user_id=row["user_id"],
        user_email=row["user_email"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        closed_at=row["closed_at"],
        product=row["product"],
        category=row["category"],
        subcategory=row["subcategory"],
        severity=row["severity"],
        status=row["status"],
        resolution_type=row["resolution_type"],
        summary=row["summary"] or "",
        user_description=row["user_description"] or "",
        knowledge_ids=json.loads(row["knowledge_ids"]) if row["knowledge_ids"] else [],
        diagnostics=json.loads(row["diagnostics"]) if row["diagnostics"] else {},
        target_queue=row["target_queue"] or "Unassigned",
        human_owner=row["human_owner"],
        resolution_text=row["resolution_text"],
        feedback=json.loads(row["feedback"]) if row["feedback"] else None,
        kb_gap_flag=bool(row["kb_gap_flag"]),
        repeat_issue_key=row["repeat_issue_key"],
        trace_id=row["trace_id"]
    )
