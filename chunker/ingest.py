#!/usr/bin/env python3
"""
ingest.py — Load chunks.jsonl into pgvector via BGE-M3 (Ollama).
Usage: python3 chunker/ingest.py [--chunks chunks.jsonl] [--batch 16]
"""
import argparse
import json
import os
import sys
import time

import httpx
import psycopg2
from psycopg2.extras import execute_values

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

OLLAMA_HOST    = os.getenv("OLLAMA_HOST", "http://localhost:11434")
EMBED_MODEL    = os.getenv("EMBED_MODEL", "bge-m3")
EMBED_DIM      = int(os.getenv("EMBED_DIM", "1024"))
RETRY_ATTEMPTS = int(os.getenv("EMBED_RETRY", "4"))
RETRY_BACKOFF  = float(os.getenv("EMBED_BACKOFF", "2.0"))  # seconds, doubles each attempt

PG_HOST = os.getenv("PGVECTOR_HOST", "localhost")
PG_PORT = os.getenv("PGVECTOR_PORT", "5432")
PG_DB   = os.getenv("PGVECTOR_DB",   "proshop_vectors")
PG_USER = os.getenv("PGVECTOR_USER", "proshop")
PG_PASS = os.getenv("PGVECTOR_PASSWORD", "proshop_secret")

CREATE_EXTENSION = "CREATE EXTENSION IF NOT EXISTS vector;"

CREATE_TABLE = f"""
CREATE TABLE IF NOT EXISTS chunks (
    id              SERIAL PRIMARY KEY,
    chunk_id        TEXT NOT NULL UNIQUE,
    source_file     TEXT,
    file_path       TEXT,
    title           TEXT,
    parent_headings TEXT[],
    keywords        TEXT[],
    summary         TEXT,
    language        CHAR(2),
    text            TEXT NOT NULL,
    embedding       vector({EMBED_DIM})
);
"""

CREATE_INDEX = """
CREATE INDEX IF NOT EXISTS chunks_embedding_idx
ON chunks
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 50);
"""

UPSERT_SQL = """
INSERT INTO chunks
    (chunk_id, source_file, file_path, title,
     parent_headings, keywords, summary, language, text, embedding)
VALUES %s
ON CONFLICT (chunk_id) DO UPDATE SET
    source_file     = EXCLUDED.source_file,
    file_path       = EXCLUDED.file_path,
    title           = EXCLUDED.title,
    parent_headings = EXCLUDED.parent_headings,
    keywords        = EXCLUDED.keywords,
    summary         = EXCLUDED.summary,
    language        = EXCLUDED.language,
    text            = EXCLUDED.text,
    embedding       = EXCLUDED.embedding;
"""


def _augment_for_embedding(chunk: dict) -> str:
    """Prepend title + keywords to text so the embedding captures domain vocabulary."""
    m = chunk["metadata"]
    parts = []
    if m.get("title"):
        parts.append(m["title"])
    kw = m.get("keywords", [])
    if kw:
        parts.append("Tags: " + ", ".join(kw))
    parts.append(chunk["text"])
    return "\n".join(parts)


def embed_batch(texts: list[str]) -> list[list[float]]:
    last_exc: Exception | None = None
    delay = RETRY_BACKOFF
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            r = httpx.post(
                f"{OLLAMA_HOST}/api/embed",
                json={"model": EMBED_MODEL, "input": texts},
                timeout=120,
            )
            r.raise_for_status()
            return r.json()["embeddings"]
        except (httpx.HTTPStatusError, httpx.ConnectError, httpx.TimeoutException) as exc:
            last_exc = exc
            if attempt == RETRY_ATTEMPTS:
                break
            print(
                f"  [warn] embed attempt {attempt}/{RETRY_ATTEMPTS} failed: {exc}. "
                f"Retrying in {delay:.1f}s…",
                file=sys.stderr, flush=True,
            )
            time.sleep(delay)
            delay *= 2
    raise RuntimeError(f"Ollama embed failed after {RETRY_ATTEMPTS} attempts") from last_exc


def connect():
    return psycopg2.connect(
        host=PG_HOST, port=PG_PORT, dbname=PG_DB,
        user=PG_USER, password=PG_PASS,
    )


def setup_db(conn):
    with conn.cursor() as cur:
        cur.execute(CREATE_EXTENSION)
        cur.execute(CREATE_TABLE)
    conn.commit()
    print("DB schema ready.", flush=True)


def build_index(conn):
    print("Building ivfflat index...", flush=True)
    with conn.cursor() as cur:
        cur.execute(CREATE_INDEX)
    conn.commit()
    print("Index ready.", flush=True)


def ingest(chunks_path: str, batch_size: int):
    with open(chunks_path, encoding="utf-8") as f:
        chunks = [json.loads(l) for l in f if l.strip()]

    print(f"Loaded {len(chunks)} chunks from {chunks_path}", flush=True)

    conn = connect()
    setup_db(conn)

    total = len(chunks)
    inserted = 0
    t0 = time.time()

    for i in range(0, total, batch_size):
        batch = chunks[i:i + batch_size]
        texts = [_augment_for_embedding(c) for c in batch]

        embeddings = embed_batch(texts)

        rows = []
        for c, emb, raw_text in zip(batch, embeddings, texts):
            m = c["metadata"]
            rows.append((
                m["chunk_id"],
                m.get("source_file"),
                m.get("file_path"),
                m.get("title"),
                m.get("parent_headings", []),
                m.get("keywords", []),
                m.get("summary"),
                m.get("language"),
                c["text"],
                emb,
            ))

        with conn.cursor() as cur:
            execute_values(cur, UPSERT_SQL, rows)
        conn.commit()

        inserted += len(batch)
        elapsed = time.time() - t0
        rate = inserted / elapsed
        eta = (total - inserted) / rate if rate > 0 else 0
        print(
            f"  {inserted}/{total} chunks  "
            f"({rate:.1f}/s  ETA {eta:.0f}s)",
            flush=True,
        )

    build_index(conn)
    conn.close()

    elapsed = time.time() - t0
    print(f"\nDone: {inserted} chunks in {elapsed:.1f}s", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Ingest chunks.jsonl into pgvector")
    parser.add_argument("--chunks", default="chunks.jsonl")
    parser.add_argument("--batch",  type=int, default=16)
    args = parser.parse_args()

    if not os.path.isfile(args.chunks):
        print(f"Error: {args.chunks} not found", file=sys.stderr)
        sys.exit(1)

    ingest(args.chunks, args.batch)


if __name__ == "__main__":
    main()
