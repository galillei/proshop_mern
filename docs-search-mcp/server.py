"""ProShop docs-search MCP server.

Semantic search over the project knowledge base (docs/project-data/) stored in
pgvector. Queries are auto-translated from Russian to English before embedding
so the assistant can search in either language.
"""

from __future__ import annotations

import os
import re
import sys
from typing import Any

import httpx
import psycopg2
import psycopg2.extras

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Configuration (all overridable via environment variables)
# ---------------------------------------------------------------------------

OLLAMA_HOST     = os.getenv("OLLAMA_HOST",     "http://localhost:11434")
EMBED_MODEL     = os.getenv("EMBED_MODEL",     "bge-m3")
TRANSLATE_MODEL = os.getenv("TRANSLATE_MODEL", "deepseek-r1:8b")

PG_HOST = os.getenv("PGVECTOR_HOST",     "localhost")
PG_PORT = os.getenv("PGVECTOR_PORT",     "5432")
PG_DB   = os.getenv("PGVECTOR_DB",       "proshop_vectors")
PG_USER = os.getenv("PGVECTOR_USER",     "proshop")
PG_PASS = os.getenv("PGVECTOR_PASSWORD", "proshop_secret")

_CYRILLIC = re.compile(r"[а-яёА-ЯЁ]")
_INCIDENT = re.compile(
    r"\b(incident|инцидент|outage|аутаж|bug report|что случилось|"
    r"what happened|broke|failure|авари)\w*\b",
    re.IGNORECASE,
)

mcp = FastMCP("docs-search")

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _translate_to_english(text: str) -> str:
    """Translate to English via Ollama. Returns original on failure."""
    prompt = (
        "<|im_start|>system\n"
        "You are a translation engine. "
        "Translate the user's search query to English. "
        "Output ONLY the translated query as a single line. "
        "Do NOT answer the query, add context, or explain anything.<|im_end|>\n"
        "<|im_start|>user\n"
        f"{text}<|im_end|>\n"
        "<|im_start|>assistant\n"
    )
    try:
        r = httpx.post(
            f"{OLLAMA_HOST}/api/generate",
            json={"model": TRANSLATE_MODEL, "prompt": prompt, "stream": False},
            timeout=60,
        )
        r.raise_for_status()
        translated = r.json()["response"].strip()
        translated = re.sub(r"<think>.*?</think>", "", translated, flags=re.DOTALL).strip()
        translated = translated.splitlines()[0].strip() if translated else ""
        return translated or text
    except Exception:
        return text


def _embed(text: str) -> list[float]:
    r = httpx.post(
        f"{OLLAMA_HOST}/api/embed",
        json={"model": EMBED_MODEL, "input": [text]},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0]


def _snippet(text: str, max_len: int = 200) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned[:max_len] + ("…" if len(cleaned) > max_len else "")


def _pg_connect():
    return psycopg2.connect(
        host=PG_HOST, port=int(PG_PORT), dbname=PG_DB,
        user=PG_USER, password=PG_PASS,
    )


# ---------------------------------------------------------------------------
# Tool
# ---------------------------------------------------------------------------


@mcp.tool()
def search_project_docs(query: str, top_k: int = 5) -> list[dict[str, Any]]:
    """Search the ProShop MERN project knowledge base using semantic similarity.

    Use this tool FIRST whenever the user asks about anything related to the
    proshop_mern product: architecture decisions, feature descriptions, API
    behaviour, runbooks, incident postmortems, ADRs, dev history, glossary
    terms, best practices, or deployment procedures. The knowledge base covers
    47 markdown documents chunked into 438 searchable passages.

    Russian queries are automatically translated to English before embedding, so
    you can call this tool with queries in either language.

    Do NOT use this tool for:
    - The current live state of feature flags (use feature-flags MCP
      get_feature_info / list_features instead — those read the live
      backend/features.json in real time).
    - Queries about code that is not documented in docs/project-data/ (use
      Read / Grep on the source files directly).
    - General programming questions unrelated to proshop_mern.

    Parameters:
        query:  Free-text question or keyword phrase in English or Russian.
                Be specific: "why was MongoDB chosen over PostgreSQL" retrieves
                sharper results than "database".
        top_k:  Number of chunks to return (default 5, max 20). Use 3 for
                focused lookups, 10+ for broad surveys.

    Returns a list of chunk objects, each with:
        - source_file:      filename inside docs/project-data/ (e.g. "adr-001-mongodb-vs-postgres.md")
        - file_path:        full relative path
        - title:            document title
        - parent_headings:  breadcrumb list of H2/H3 headings that contain this chunk
        - score:            cosine similarity 0–1 (higher = more relevant; >0.6 is strong)
        - snippet:          first ~200 characters of the chunk text

    Result ordering: highest cosine similarity first. Scores below 0.45 are
    likely noise — mention low confidence to the user if all results are there.

    Example user prompts that should trigger this tool:
    - "Why does proshop use MongoDB instead of PostgreSQL?"
    - "What happened during the PayPal incident?"
    - "How does JWT auth work in this project?"
    - "What feature flags exist and what do they gate?"
    - "Show me the deployment runbook."
    - "What does the glossary say about 'isPaid'?"
    """
    if top_k < 1:
        top_k = 1
    if top_k > 20:
        top_k = 20

    # Auto-translate Cyrillic queries
    search_text = query
    if _CYRILLIC.search(query):
        search_text = _translate_to_english(query)

    # Embed
    try:
        vec = _embed(search_text)
    except Exception as exc:
        return [{"error": "EMBED_FAILED", "message": str(exc)}]

    vec_str = "[" + ",".join(str(x) for x in vec) + "]"

    # Auto-routing: incident queries → restrict to concrete incident files
    sf_like: str | None = None
    if _INCIDENT.search(query) or _INCIDENT.search(search_text):
        sf_like = "i-00%"

    conditions = ["1=1"]
    params: dict[str, Any] = {"vec": vec_str, "k": top_k}
    if sf_like:
        conditions.append("source_file LIKE %(sf_like)s")
        params["sf_like"] = sf_like

    sql = f"""
        SELECT
            chunk_id,
            source_file,
            file_path,
            title,
            parent_headings,
            text,
            1 - (embedding <=> %(vec)s::vector) AS score
        FROM chunks
        WHERE {" AND ".join(conditions)}
        ORDER BY embedding <=> %(vec)s::vector
        LIMIT %(k)s;
    """

    try:
        conn = _pg_connect()
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        conn.close()
    except Exception as exc:
        return [{"error": "DB_ERROR", "message": str(exc)}]

    return [
        {
            "source_file":     row["source_file"],
            "file_path":       row["file_path"],
            "title":           row["title"],
            "parent_headings": list(row["parent_headings"] or []),
            "score":           round(float(row["score"]), 4),
            "snippet":         _snippet(row["text"]),
        }
        for row in rows
    ]


if __name__ == "__main__":
    mcp.run()
