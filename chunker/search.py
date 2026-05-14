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
import sys

import httpx
import psycopg2
import psycopg2.extras

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")

PG_HOST = os.getenv("PGVECTOR_HOST", "localhost")
PG_PORT = os.getenv("PGVECTOR_PORT", "5432")
PG_DB   = os.getenv("PGVECTOR_DB",   "proshop_vectors")
PG_USER = os.getenv("PGVECTOR_USER", "proshop")
PG_PASS = os.getenv("PGVECTOR_PASSWORD", "proshop_secret")


def embed_query(text: str) -> list[float]:
    r = httpx.post(
        f"{OLLAMA_HOST}/api/embed",
        json={"model": EMBED_MODEL, "input": [text]},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0]


def search(query: str, top_k: int = 5, lang: str | None = None) -> list[dict]:
    vec = embed_query(query)
    vec_str = "[" + ",".join(str(x) for x in vec) + "]"

    lang_filter = "AND language = %(lang)s" if lang else ""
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
        WHERE 1=1 {lang_filter}
        ORDER BY embedding <=> %(vec)s::vector
        LIMIT %(k)s;
    """

    conn = psycopg2.connect(
        host=PG_HOST, port=PG_PORT, dbname=PG_DB,
        user=PG_USER, password=PG_PASS,
    )
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, {"vec": vec_str, "k": top_k, "lang": lang})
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
    parser.add_argument("--top",  type=int, default=5, help="Number of results (default: 5)")
    parser.add_argument("--lang", choices=["en", "ru"], default=None, help="Filter by language")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    if args.query:
        results = search(args.query, top_k=args.top, lang=args.lang)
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
