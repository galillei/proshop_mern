# docs-search-mcp

MCP server for semantic search over the ProShop MERN project knowledge base.
Wraps pgvector + BGE-M3 (Ollama) into a single tool the assistant calls when
it needs to look something up about the product.

---

## Tool

### `search_project_docs(query, top_k=5)`

| | |
|---|---|
| **When to call** | Any question about proshop_mern: architecture, features, ADRs, runbooks, incidents, glossary, dev history, best practices, deployment. Call this **first**. |
| **When NOT to call** | Live feature-flag state → use `feature-flags` MCP (`get_feature_info`). Source-code questions → use Read/Grep directly. |

**Returns** a list of chunks, each with:
- `source_file` — filename in `docs/project-data/`
- `file_path` — full relative path
- `title` — document title
- `parent_headings` — breadcrumb list of H2/H3 headings
- `score` — cosine similarity 0–1 (`> 0.6` is strong, `< 0.45` is noise)
- `snippet` — first ~200 characters of the chunk text

**Auto-features:**
- Cyrillic queries are auto-translated to English via `deepseek-r1:8b` before embedding
- Queries containing "incident / инцидент / outage" auto-restrict to `i-00*.md` files

---

## Requirements

- Python 3.10+
- `uv` (recommended) or `pip`
- Ollama running locally with `bge-m3` and `deepseek-r1:8b` pulled
- pgvector container running (`docker run pgvector/pgvector:pg16 ...`) with `proshop_vectors` DB populated by `chunker/ingest.py`

---

## Install

```bash
cd docs-search-mcp
uv sync
```

---

## Wire into Claude Code

Add to `~/.claude.json` (global) or `.claude/settings.json` (project):

```json
{
  "mcpServers": {
    "docs-search": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/proshop_mern/docs-search-mcp",
        "run",
        "server.py"
      ],
      "env": {
        "PGVECTOR_HOST": "localhost",
        "PGVECTOR_PORT": "5432",
        "PGVECTOR_DB": "proshop_vectors",
        "PGVECTOR_USER": "proshop",
        "PGVECTOR_PASSWORD": "proshop_secret",
        "OLLAMA_HOST": "http://localhost:11434",
        "EMBED_MODEL": "bge-m3",
        "TRANSLATE_MODEL": "deepseek-r1:8b"
      }
    }
  }
}
```

---

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama base URL |
| `EMBED_MODEL` | `bge-m3` | Embedding model |
| `TRANSLATE_MODEL` | `deepseek-r1:8b` | RU→EN translation model |
| `PGVECTOR_HOST` | `localhost` | PostgreSQL host |
| `PGVECTOR_PORT` | `5432` | PostgreSQL port |
| `PGVECTOR_DB` | `proshop_vectors` | Database name |
| `PGVECTOR_USER` | `proshop` | DB username |
| `PGVECTOR_PASSWORD` | `proshop_secret` | DB password |
