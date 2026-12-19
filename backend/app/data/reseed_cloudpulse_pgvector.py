"""
CloudPulse Enterprise Agentic SRE & Cloud Support Hub
Reseed Script — Clears old pgvector embeddings and re-embeds all 8 CloudPulse
DevOps SRE runbooks into Neon PostgreSQL using Gemini text-embedding-004.

Usage:
    cd <project-root>
    python backend/app/data/reseed_cloudpulse_pgvector.py

Requirements:
    - backend/.env must be populated with valid NEON_DATABASE_URL and GOOGLE_API_KEY
    - Neon DB must be reachable
    - pip install python-dotenv google-generativeai psycopg2-binary
"""
import os
import sys
import json
import time

# ── Bootstrap path so we can import from the app package ──────────────────────
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, project_root)

from dotenv import load_dotenv
load_dotenv(os.path.join(project_root, "backend", ".env"))

import psycopg2
from psycopg2.extras import execute_values
import requests

# ── Configuration ──────────────────────────────────────────────────────────────
NEON_URL = os.environ.get("DATABASE_URL", os.environ.get("NEON_DATABASE_URL", ""))
GEMINI_API_KEY = os.environ.get(
    "GEMINI_API_KEY",
    os.environ.get("GEMINI_API_KEY_PRIMARY",
    os.environ.get("GOOGLE_API_KEY", ""))
)
# Use gemini-embedding-001 which is what the live backend uses (768-dim, REST v1beta)
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{EMBEDDING_MODEL}:embedContent"
# gemini-embedding-001 returns 3072-dim vectors (not 768 as originally documented)
EMBEDDING_DIM = 768   # Force 768-dim via outputDimensionality for compatibility with existing schema
TABLE_NAME = "knowledge_embeddings"
BATCH_SIZE = 4   # Stay within Gemini free-tier rate limits

if not NEON_URL:
    print("[ERROR] DATABASE_URL is not set in backend/.env. Aborting.")
    sys.exit(1)
if not GEMINI_API_KEY:
    print("[ERROR] GEMINI_API_KEY is not set in backend/.env. Aborting.")
    sys.exit(1)


# ── Import runbooks ────────────────────────────────────────────────────────────
from backend.app.data.seed_knowledge import INITIAL_KNOWLEDGE_ARTICLES


def get_embedding(text: str) -> list:
    """Generate a 768-dim embedding using Gemini gemini-embedding-001 REST API."""
    url = f"{EMBEDDING_URL}?key={GEMINI_API_KEY}"
    payload = {
        "model": f"models/{EMBEDDING_MODEL}",
        "content": {"parts": [{"text": text}]},
        "taskType": "RETRIEVAL_DOCUMENT",
        "outputDimensionality": EMBEDDING_DIM,  # Force 768-dim for schema compatibility
    }
    resp = requests.post(url, json=payload, timeout=30)
    if resp.status_code != 200:
        raise RuntimeError(f"Gemini embedding API error {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    values = data.get("embedding", {}).get("values", [])
    if not values:
        raise RuntimeError(f"Empty embedding returned: {data}")
    return values



def build_document_text(article: dict) -> str:
    """
    Build a rich text representation of a knowledge article for embedding.
    Combines title, symptoms, procedure, escalation criteria, and tags for
    maximum retrieval recall across all query phrasings.
    """
    symptoms_text = "\n".join(f"- {s}" for s in article.get("symptoms", []))
    tags_text = ", ".join(article.get("tags", []))
    return f"""
ARTICLE: {article['article_id']} — {article['title']}
PRODUCT: {article['product']}
CATEGORY: {article['category']}
OWNER: {article['owner']}
AUDIENCE: {article['audience']}

SYMPTOMS / TRIGGERS:
{symptoms_text}

PROCEDURE:
{article['procedure']}

ESCALATION CRITERIA: {article['escalation_criteria']}
SECURITY NOTES: {article['security_notes']}
TAGS: {tags_text}
""".strip()


def reseed():
    print("=" * 70)
    print("CloudPulse pgvector Reseed — CloudPulse DevOps SRE Runbooks")
    print("=" * 70)
    print(f"Connecting to Neon PostgreSQL...")

    conn = psycopg2.connect(NEON_URL, connect_timeout=15)
    conn.autocommit = False
    cur = conn.cursor()

    # ── Ensure pgvector extension and table ────────────────────────────────────
    print("Ensuring pgvector extension is enabled...")
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    print(f"Dropping and recreating '{TABLE_NAME}' table...")
    cur.execute(f"DROP TABLE IF EXISTS {TABLE_NAME};")
    cur.execute(f"""
        CREATE TABLE {TABLE_NAME} (
            id          SERIAL PRIMARY KEY,
            article_id  TEXT NOT NULL UNIQUE,
            title       TEXT NOT NULL,
            product     TEXT,
            category    TEXT,
            tags        TEXT[],
            content     TEXT NOT NULL,
            metadata    JSONB,
            embedding   VECTOR({EMBEDDING_DIM})
        );
    """)

    # ── Create HNSW index for fast cosine similarity ───────────────────────────
    print("Creating HNSW cosine index...")
    cur.execute(f"""
        CREATE INDEX IF NOT EXISTS {TABLE_NAME}_hnsw_idx
        ON {TABLE_NAME}
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64);
    """)

    conn.commit()
    print(f"Table and index ready. Embedding {len(INITIAL_KNOWLEDGE_ARTICLES)} articles...\n")

    # ── Embed and insert ───────────────────────────────────────────────────────
    rows = []
    for i, article in enumerate(INITIAL_KNOWLEDGE_ARTICLES):
        article_id = article["article_id"]
        title = article["title"]
        doc_text = build_document_text(article)

        print(f"[{i+1}/{len(INITIAL_KNOWLEDGE_ARTICLES)}] Embedding: {article_id}")
        print(f"    '{title[:80]}...'")

        try:
            embedding = get_embedding(doc_text)
        except Exception as e:
            print(f"    [ERROR] Embedding failed: {e}")
            print("    Retrying in 5 seconds...")
            time.sleep(5)
            embedding = get_embedding(doc_text)

        rows.append((
            article_id,
            title,
            article.get("product", ""),
            article.get("category", ""),
            article.get("tags", []),
            doc_text,
            json.dumps({
                "version": article.get("version"),
                "owner": article.get("owner"),
                "audience": article.get("audience"),
                "status": article.get("status"),
                "effective_date": article.get("effective_date"),
                "usage_count": article.get("usage_count", 0),
                "escalation_criteria": article.get("escalation_criteria", ""),
                "security_notes": article.get("security_notes", ""),
                "symptoms": article.get("symptoms", []),
                "subcategory": article.get("subcategory", ""),
            }),
            embedding,
        ))

        # Rate-limit: small sleep between batches to respect Gemini API limits
        if (i + 1) % BATCH_SIZE == 0:
            print(f"    [Rate-limit pause: 1.5s after batch of {BATCH_SIZE}]")
            time.sleep(1.5)

    # ── Bulk insert ────────────────────────────────────────────────────────────
    print(f"\nInserting {len(rows)} rows into '{TABLE_NAME}'...")
    execute_values(
        cur,
        f"""
        INSERT INTO {TABLE_NAME}
            (article_id, title, product, category, tags, content, metadata, embedding)
        VALUES %s
        ON CONFLICT (article_id) DO UPDATE SET
            title     = EXCLUDED.title,
            product   = EXCLUDED.product,
            category  = EXCLUDED.category,
            tags      = EXCLUDED.tags,
            content   = EXCLUDED.content,
            metadata  = EXCLUDED.metadata,
            embedding = EXCLUDED.embedding;
        """,
        rows,
        template="(%s, %s, %s, %s, %s, %s, %s::jsonb, %s::vector)",
    )
    conn.commit()

    # ── Verify ─────────────────────────────────────────────────────────────────
    cur.execute(f"SELECT COUNT(*) FROM {TABLE_NAME};")
    count = cur.fetchone()[0]
    cur.close()
    conn.close()

    print("\n" + "=" * 70)
    print(f"[SUCCESS] Reseed complete! {count} articles embedded into Neon pgvector.")
    print(f"    Table: {TABLE_NAME}")
    print(f"    Embedding model: {EMBEDDING_MODEL}")
    print(f"    Vector dimensions: {EMBEDDING_DIM}")
    print(f"    Index: HNSW (m=16, ef_construction=64, cosine distance)")
    print("=" * 70)
    print("\nNext steps:")
    print("  1. Restart the FastAPI backend: uvicorn app.main:app --reload")
    print("  2. Test with: 'My pod is stuck in CrashLoopBackOff'")
    print("  3. Verify RAG grounding cites SOP-K8S-CRASHLOOP-001")


if __name__ == "__main__":
    reseed()
