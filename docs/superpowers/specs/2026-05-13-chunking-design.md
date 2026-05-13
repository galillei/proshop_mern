# Chunking Design: project-data → chunks.jsonl

**Date:** 2026-05-13  
**Status:** Approved

---

## Overview

Parse 38 markdown files from `docs/project-data/` (downloaded from [Serg1kk/aidev-course-materials](https://github.com/Serg1kk/aidev-course-materials/tree/main/M3/project-data)) into semantically meaningful chunks for vector database ingestion. Output: `chunks.jsonl` (one JSON object per line).

---

## File Structure

```
proshop_mern/
├── docs/
│   └── project-data/          ← downloaded from GitHub
│       ├── architecture.md
│       ├── best-practices.md
│       ├── dev-history.md
│       ├── feature-flags-spec.md
│       ├── features-analysis-ru.md
│       ├── features.json
│       ├── glossary.md
│       ├── adrs/              (5 files)
│       ├── api/               (5 files)
│       ├── features/          (6 files)
│       ├── incidents/         (3 files)
│       ├── pages/             (16 files)
│       └── runbooks/          (6 files)
├── chunker/
│   ├── chunk.py               ← main CLI script
│   └── partial/               ← intermediate per-group JSONL
│       ├── group_1.jsonl
│       ├── group_2.jsonl
│       ├── group_3.jsonl
│       ├── group_4.jsonl
│       ├── group_5.jsonl
│       ├── group_6.jsonl
│       └── group_7.jsonl
└── chunks.jsonl               ← final merged output
```

---

## Chunk Schema

Every line in `chunks.jsonl` is a JSON object:

```json
{
  "text": "<chunk text content>",
  "metadata": {
    "chunk_id": "<source_file_basename>:<index>",
    "source_file": "<basename>.md",
    "file_path": "docs/project-data/<relative/path>.md",
    "title": "<H1 heading of the file>",
    "parent_headings": ["<H2 text>", "<H3 text>"],
    "keywords": ["word1", "word2", "..."],
    "summary": "<First complete sentence of chunk text, max 200 chars>",
    "language": "en | ru"
  }
}
```

### Field Rules

| Field | Source |
|-------|--------|
| `chunk_id` | `"{basename}:{zero-based-index}"` |
| `source_file` | `os.path.basename(filepath)` |
| `file_path` | Path relative to project root |
| `title` | First `# ` heading in the file |
| `parent_headings` | `[H2, H3]` for current section; `[H2]` if no H3; `[]` for pre-H2 content |
| `keywords` | Tokenize chunk text + headings → remove stop-words (EN + RU list) → top-8 by frequency |
| `summary` | First complete sentence ending in `.` / `?` / `!`, max 200 chars |
| `language` | `"ru"` if Cyrillic chars > 15% of total chars, else `"en"` |

---

## Chunking Algorithm

**Token approximation:** `len(text) // 4` (1 token ≈ 4 characters). No external library.

**Target range:** 300–600 tokens per chunk. Target for mid-splits: ~450 tokens.

### Section traversal

```
for each file:
  extract H1 → title
  split into H2-blocks (content before first H2 = preamble block)

  for each H2-block:
    if H2-block has H3 children:
      process each H3 as a candidate chunk
    else:
      treat entire H2-block as one candidate chunk

  process candidate chunks:
    accumulate candidates until:
      - adding next candidate would exceed 600 tokens → flush current, start new
      - candidate itself > 600 tokens → split by paragraph boundaries
    if last candidate < 300 tokens and buffer non-empty → merge into previous

  preamble block (before first H2):
    if > 0 tokens → emit as its own chunk with parent_headings=[]
```

### Long-section splitting (> 600 tokens)

Split at blank-line paragraph boundaries. Target ~450 tokens per sub-chunk.
Add overlap: last paragraph of chunk N = first paragraph of chunk N+1 (only when splitting mid-section, not at H3 boundaries).

### Small-file handling (e.g. `pages/`)

Files with no H3 headings (most `pages/` files are ~400 tokens total): each H2-block becomes one chunk. If the entire file is < 600 tokens, the whole file is one chunk.

---

## Orchestration

### Step 1 — Preparation (main agent, sequential)

1. Download `docs/project-data/` from GitHub using `gh` CLI or `git sparse-checkout`.
2. Write `chunker/chunk.py`.
3. Create `chunker/partial/` directory.

### Step 2 — Parallel execution (7 Sonnet subagents)

| Group | Files | Approx size |
|-------|-------|-------------|
| 1 | `architecture.md`, `dev-history.md`, `glossary.md` | 64 KB |
| 2 | `best-practices.md` | 41 KB |
| 3 | `feature-flags-spec.md`, `features-analysis-ru.md` | 61 KB |
| 4 | `features/` (6 files) | 104 KB |
| 5 | `adrs/` (5 files), `incidents/` (3 files) | 56 KB |
| 6 | `api/` (5 files), `pages/` (16 files) | 50 KB |
| 7 | `runbooks/` (6 files) | 57 KB |

Each subagent runs:
```bash
python chunker/chunk.py --files <file1> <file2> ... --out chunker/partial/group_N.jsonl
```

### Step 3 — Merge (main agent, sequential)

```bash
cat chunker/partial/group_*.jsonl > chunks.jsonl
wc -l chunks.jsonl   # expected: 400–600 chunks
```

### Step 4 — Update report.md

Add path to `chunks.jsonl` and a summary line (total chunks, files processed, languages detected).

---

## Keyword Stop-Word Lists

Hardcoded in `chunk.py`:

**English:** `the, a, an, is, are, was, were, be, been, being, have, has, had, do, does, did, will, would, could, should, may, might, shall, to, of, in, on, at, for, with, by, from, as, and, or, not, this, that, these, those, it, its, we, our, you, your, they, their, i, my, he, she, his, her`

**Russian:** `в, на, с, по, за, при, о, об, из, для, к, от, до, и, или, но, что, как, это, та, те, он, она, они, его, её, их, мы, вы, я, не, же, бы, ли`

---

## Constraints & Assumptions

- `features.json` is skipped (not a markdown file; already structured data).
- Files with frontmatter (`---` blocks) — extract `title` from frontmatter if present, else from H1.
- No external Python dependencies beyond stdlib (`os`, `re`, `json`, `sys`, `argparse`).
- Script is idempotent: re-running overwrites the output file.
