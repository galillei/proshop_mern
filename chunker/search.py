#!/usr/bin/env python3
"""
search.py — Semantic search over pgvector chunks via BGE-M3 (Ollama).
Usage:
  python3 chunker/search.py "your query here"
  python3 chunker/search.py "your query" --top 5 --lang en
"""
import argparse
import json
import os
import re
import sys

import httpx
import psycopg2
import psycopg2.extras

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

OLLAMA_HOST    = os.getenv("OLLAMA_HOST",    "http://localhost:11434")
EMBED_MODEL    = os.getenv("EMBED_MODEL",    "bge-m3")
TRANSLATE_MODEL = os.getenv("TRANSLATE_MODEL", "deepseek-r1:8b")

PG_HOST = os.getenv("PGVECTOR_HOST", "localhost")
PG_PORT = os.getenv("PGVECTOR_PORT", "5432")
PG_DB   = os.getenv("PGVECTOR_DB",   "proshop_vectors")
PG_USER = os.getenv("PGVECTOR_USER", "proshop")
PG_PASS = os.getenv("PGVECTOR_PASSWORD", "proshop_secret")

_CYRILLIC  = re.compile(r"[а-яёА-ЯЁ]")
_INCIDENT  = re.compile(
    r"\b(incident|инцидент|outage|аутаж|bug|баг|issue|проблем|"
    r"что случилось|what happened|broke|сломал|failure|авари)\w*\b",
    re.IGNORECASE,
)


def _has_cyrillic(text: str) -> bool:
    return bool(_CYRILLIC.search(text))


def translate_to_english(text: str) -> str:
    """Translate to English via Ollama. Returns original if translation fails."""
    # Strict prompt: instruct the model to output ONLY the translated query, nothing else.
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
        # deepseek-r1 wraps thinking in <think>…</think> — strip it
        translated = re.sub(r"<think>.*?</think>", "", translated, flags=re.DOTALL).strip()
        # Take only the first line — reject multi-line "helpful" answers
        translated = translated.splitlines()[0].strip() if translated else ""
        return translated or text
    except Exception as exc:
        print(f"  [warn] translation failed: {exc}", file=sys.stderr)
        return text


def embed_query(text: str, auto_translate: bool = True) -> tuple[list[float], str]:
    """
    Returns (embedding_vector, text_that_was_embedded).
    If auto_translate=True and the text contains Cyrillic, translates to English first.
    """
    if auto_translate and _has_cyrillic(text):
        translated = translate_to_english(text)
        print(f"  [translate] {text!r}\n             → {translated!r}", file=sys.stderr)
        text = translated

    r = httpx.post(
        f"{OLLAMA_HOST}/api/embed",
        json={"model": EMBED_MODEL, "input": [text]},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0], text


def search(
    query: str,
    top_k: int = 5,
    lang: str | None = None,
    source_files: list[str] | None = None,
    source_file_like: str | None = None,
    auto_translate: bool = True,
) -> list[dict]:
    """
    Args:
        query:            free-text query (Russian is auto-translated to English)
        top_k:            number of results to return
        lang:             optional ISO-639-1 language filter ("en" / "ru")
        source_files:     exact source_file allowlist, e.g. ["adr-001-mongodb-vs-postgres.md"]
        source_file_like: LIKE pattern, e.g. "i-00%" for all incident files
        auto_translate:   translate Cyrillic queries to English before embedding (default True)
    """
    vec, translated = embed_query(query, auto_translate=auto_translate)
    vec_str = "[" + ",".join(str(x) for x in vec) + "]"

    # Auto-routing: queries about incidents → restrict to concrete incident files
    if source_file_like is None and source_files is None:
        probe = translated if translated != query else query
        if _INCIDENT.search(probe):
            source_file_like = "i-00%"
            print("  [route] incident query → filter source_file LIKE 'i-00%'",
                  file=sys.stderr)

    conditions = ["1=1"]
    params: dict = {"vec": vec_str, "k": top_k, "lang": lang}

    if lang:
        conditions.append("language = %(lang)s")
    if source_files:
        conditions.append("source_file = ANY(%(source_files)s)")
        params["source_files"] = source_files
    if source_file_like:
        conditions.append("source_file LIKE %(sf_like)s")
        params["sf_like"] = source_file_like

    where = " AND ".join(conditions)
    sql = f"""
        SELECT
            chunk_id,
            source_file,
            title,
            parent_headings,
            summary,
            language,
            text,
            1 - (embedding <=> %(vec)s::vector) AS score
        FROM chunks
        WHERE {where}
        ORDER BY embedding <=> %(vec)s::vector
        LIMIT %(k)s;
    """

    conn = psycopg2.connect(
        host=PG_HOST, port=PG_PORT, dbname=PG_DB,
        user=PG_USER, password=PG_PASS,
    )
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def print_results(results: list[dict], query: str):
    print(f'\nQuery: "{query}"')
    print(f"Top {len(results)} results:\n" + "─" * 60)
    for i, r in enumerate(results, 1):
        breadcrumb = " › ".join(r["parent_headings"]) if r["parent_headings"] else r["source_file"]
        print(f"[{i}] score={r['score']:.4f}  {r['chunk_id']}")
        print(f"    {r['title']}  ›  {breadcrumb}")
        print(f"    {r['summary']}")
        print()


def main():
    parser = argparse.ArgumentParser(description="Semantic search over project-data chunks")
    parser.add_argument("query", nargs="?", help="Search query (omit for interactive mode)")
    parser.add_argument("--top",          type=int, default=5,   help="Number of results (default: 5)")
    parser.add_argument("--lang",         choices=["en", "ru"],  default=None, help="Filter by language")
    parser.add_argument("--source",       nargs="+",             default=None, help="Exact source_file allowlist")
    parser.add_argument("--filter",       dest="sf_like",        default=None, help="LIKE pattern for source_file")
    parser.add_argument("--no-translate", dest="no_translate",   action="store_true",
                        help="Disable auto-translation of Cyrillic queries")
    parser.add_argument("--json",         dest="as_json",        action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    if args.query:
        results = search(args.query, top_k=args.top, lang=args.lang,
                         source_files=args.source, source_file_like=args.sf_like,
                         auto_translate=not args.no_translate)
        if args.as_json:
            print(json.dumps(results, ensure_ascii=False, indent=2))
        else:
            print_results(results, args.query)
        return

    # Interactive mode
    print("Semantic search (Ctrl+C to exit)")
    print(f"Model: {EMBED_MODEL}  DB: {PG_DB}  top_k={args.top}")
    print("─" * 60)
    while True:
        try:
            query = input("\nQuery: ").strip()
        except (KeyboardInterrupt, EOFError):
            print()
            break
        if not query:
            continue
        results = search(query, top_k=args.top, lang=args.lang)
        print_results(results, query)


if __name__ == "__main__":
    main()
