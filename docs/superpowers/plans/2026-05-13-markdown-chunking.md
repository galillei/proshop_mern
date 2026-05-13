# Markdown Chunking Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Parse 38 markdown files from `docs/project-data/` into semantically chunked JSONL for vector DB ingestion, output to `chunks.jsonl`.

**Architecture:** A single pure-stdlib Python script (`chunker/chunk.py`) handles all chunking logic — H3-level splitting with greedy merging up to 600 tokens, paragraph-level fallback for long sections. Seven parallel Sonnet subagents each process a file group and write partial JSONL; the main agent merges them into `chunks.jsonl`.

**Tech Stack:** Python 3, stdlib only (`os`, `re`, `json`, `argparse`), pytest for tests, `gh` CLI for GitHub download.

---

## File Map

| Action | Path | Responsibility |
|--------|------|----------------|
| Create | `docs/project-data/` | Source markdown files (downloaded) |
| Create | `chunker/chunk.py` | CLI + all chunking logic |
| Create | `chunker/test_chunk.py` | pytest unit tests |
| Create | `chunker/partial/` | Per-group JSONL (intermediate) |
| Create | `chunks.jsonl` | Final merged output |
| Modify | `report.md` | Add path + summary stats |

---

## Task 1: Download docs/project-data/ from GitHub

**Files:**
- Create: `docs/project-data/` (directory with all source files)

- [ ] **Step 1: Clone sparse from GitHub into temp dir**

```bash
git clone --depth=1 --filter=blob:none --sparse \
  https://github.com/Serg1kk/aidev-course-materials.git \
  /tmp/aidev-src
cd /tmp/aidev-src
git sparse-checkout set M3/project-data
```

Expected: exits 0, `/tmp/aidev-src/M3/project-data/` exists with files.

- [ ] **Step 2: Copy into project**

Working directory: `/path/to/proshop_mern` (project root)

```bash
cp -r /tmp/aidev-src/M3/project-data docs/
```

- [ ] **Step 3: Verify file count**

```bash
find docs/project-data -name "*.md" | wc -l
```

Expected output: `38`

- [ ] **Step 4: Commit**

```bash
git add docs/project-data
git commit -m "feat: add project-data markdown source files"
```

---

## Task 2: Write failing tests for chunker/chunk.py

**Files:**
- Create: `chunker/test_chunk.py`

- [ ] **Step 1: Create chunker/ directory and write test file**

```bash
mkdir -p chunker/partial
```

Create `chunker/test_chunk.py`:

```python
import json
import os
import subprocess
import sys
import pytest

sys.path.insert(0, os.path.dirname(__file__))
from chunk import (
    count_tokens,
    detect_language,
    extract_title,
    extract_summary,
    extract_keywords,
    parse_leaf_nodes,
    chunk_file,
)


# --- count_tokens ---

def test_count_tokens_empty():
    assert count_tokens("") == 0

def test_count_tokens_basic():
    assert count_tokens("a" * 4) == 1
    assert count_tokens("a" * 8) == 2
    assert count_tokens("a" * 12) == 3


# --- detect_language ---

def test_detect_language_english():
    assert detect_language("hello world this is plain english text here") == "en"

def test_detect_language_russian():
    # 100% Cyrillic → far above 15% threshold
    assert detect_language("Привет мир это русский текст для теста проверки") == "ru"

def test_detect_language_mixed_below_threshold():
    # ~9% Cyrillic (10 chars out of 110)
    assert detect_language("a" * 100 + "абвгд" * 2) == "en"

def test_detect_language_empty():
    assert detect_language("") == "en"


# --- extract_title ---

def test_extract_title_found():
    assert extract_title("# My Great Title\n## Section\ncontent") == "My Great Title"

def test_extract_title_with_leading_space():
    # H1 may be preceded by frontmatter or blank lines
    assert extract_title("\n\n# Title Here\n## H2") == "Title Here"

def test_extract_title_missing_uses_fallback():
    assert extract_title("## Section\nno h1 here", fallback="my-file") == "my-file"


# --- extract_summary ---

def test_extract_summary_first_sentence():
    result = extract_summary("This is sentence one. This is sentence two.")
    assert result == "This is sentence one."

def test_extract_summary_strips_markdown_bold():
    result = extract_summary("**Bold intro** starts here. Second sentence.")
    assert "**" not in result

def test_extract_summary_strips_backticks():
    result = extract_summary("`code` is important. Another sentence.")
    assert "`" not in result

def test_extract_summary_strips_links():
    result = extract_summary("[Click here](http://example.com) for more. Done.")
    assert "http" not in result
    assert "[" not in result

def test_extract_summary_max_200_chars():
    long_sentence = "A" * 250 + "."
    result = extract_summary(long_sentence)
    assert len(result) <= 200

def test_extract_summary_no_sentence_end():
    # Falls back to first 200 chars if no sentence terminator found
    result = extract_summary("no terminator here at all")
    assert len(result) <= 200
    assert result  # non-empty


# --- extract_keywords ---

def test_extract_keywords_top_by_frequency():
    text = "MongoDB MongoDB MongoDB database database schema schema schema"
    kw = extract_keywords(text, [])
    assert "mongodb" in kw
    assert "schema" in kw

def test_extract_keywords_max_8():
    text = " ".join([f"uniqueword{i} " * (10 - i) for i in range(12)])
    kw = extract_keywords(text, [])
    assert len(kw) <= 8

def test_extract_keywords_excludes_stop_words_en():
    text = "the a an is are was were be been with for and or not"
    kw = extract_keywords(text, [])
    for stop in ["the", "and", "for", "not", "with"]:
        assert stop not in kw

def test_extract_keywords_excludes_stop_words_ru():
    kw = extract_keywords("в на с по за при о об из для и или но что как", [])
    for stop in ["в", "на", "для", "или", "что"]:
        assert stop not in kw

def test_extract_keywords_includes_headings():
    kw = extract_keywords("some generic text here", ["AuthMiddleware", "JWT"])
    assert "authmiddleware" in kw or "jwt" in kw


# --- parse_leaf_nodes ---

def test_parse_leaf_nodes_returns_list():
    nodes = parse_leaf_nodes("# T\n## H2\ncontent")
    assert isinstance(nodes, list)
    assert len(nodes) >= 1

def test_parse_leaf_nodes_h2_with_h3():
    md = "# Title\n## Section\nIntro\n### Sub A\ncontent A\n### Sub B\ncontent B"
    nodes = parse_leaf_nodes(md)
    h3s = [n["h3"] for n in nodes if n["h3"]]
    assert "Sub A" in h3s
    assert "Sub B" in h3s

def test_parse_leaf_nodes_h2_without_h3():
    md = "# Title\n## Section One\njust text\n## Section Two\nmore text"
    nodes = parse_leaf_nodes(md)
    assert all(n["h3"] is None for n in nodes)

def test_parse_leaf_nodes_preamble_before_first_h2():
    md = "# Title\npreamble text\n## Section\ncontent"
    nodes = parse_leaf_nodes(md)
    preamble_nodes = [n for n in nodes if n["h2"] is None]
    assert any("preamble" in n["text"] for n in preamble_nodes)

def test_parse_leaf_nodes_text_excludes_heading_lines():
    md = "# Title\n## My Section\nactual content line"
    nodes = parse_leaf_nodes(md)
    texts = " ".join(n["text"] for n in nodes)
    assert "## My Section" not in texts
    assert "actual content line" in texts


# --- chunk_file ---

def test_chunk_file_returns_list(tmp_path):
    f = tmp_path / "simple.md"
    f.write_text("# Title\n## Section\nSome content here.", encoding="utf-8")
    result = chunk_file(str(f))
    assert isinstance(result, list)
    assert len(result) >= 1

def test_chunk_file_metadata_all_fields_present(tmp_path):
    f = tmp_path / "meta.md"
    f.write_text("# My Title\n## Section\n### Sub\nContent.", encoding="utf-8")
    chunks = chunk_file(str(f))
    meta = chunks[0]["metadata"]
    required = {
        "chunk_id", "source_file", "file_path", "title",
        "parent_headings", "keywords", "summary", "language",
    }
    assert required.issubset(meta.keys())

def test_chunk_file_title_from_h1(tmp_path):
    f = tmp_path / "titled.md"
    f.write_text("# ProShop Architecture\n## Sec\ncontent.", encoding="utf-8")
    chunks = chunk_file(str(f))
    assert chunks[0]["metadata"]["title"] == "ProShop Architecture"

def test_chunk_file_source_file_is_basename(tmp_path):
    f = tmp_path / "myfile.md"
    f.write_text("# T\n## S\ncontent.", encoding="utf-8")
    chunks = chunk_file(str(f))
    assert chunks[0]["metadata"]["source_file"] == "myfile.md"

def test_chunk_file_chunk_ids_sequential(tmp_path):
    # Force multiple chunks by making each H3 just above MIN_TOKENS boundary
    section = "word " * 160  # 800 chars = 200 tokens — will accumulate two before flush at 600
    f = tmp_path / "seq.md"
    f.write_text(
        "# T\n## S\n" + "\n".join(f"### H{i}\n{section}" for i in range(4)),
        encoding="utf-8",
    )
    chunks = chunk_file(str(f))
    ids = [c["metadata"]["chunk_id"] for c in chunks]
    expected = [f"seq.md:{i}" for i in range(len(chunks))]
    assert ids == expected

def test_chunk_file_small_h3s_merged_into_one_chunk(tmp_path):
    # Two H3s of ~50 tokens each (200 chars) → both fit under 600 → 1 chunk
    small = "word " * 40  # 200 chars = 50 tokens
    f = tmp_path / "merge.md"
    f.write_text(
        f"# Title\n## Section\n### Part A\n{small}\n### Part B\n{small}",
        encoding="utf-8",
    )
    chunks = chunk_file(str(f))
    assert len(chunks) == 1

def test_chunk_file_large_section_splits_into_multiple(tmp_path):
    # One H3 section of ~800 tokens (3200 chars) → split into 2+ chunks
    para = "interesting technical content about systems " * 18 + "\n\n"  # ~800 chars ≈ 200 tokens per para
    f = tmp_path / "large.md"
    f.write_text(f"# Title\n## Sec\n### Sub\n{para * 4}", encoding="utf-8")
    chunks = chunk_file(str(f))
    assert len(chunks) >= 2

def test_chunk_file_parent_headings_h2_and_h3(tmp_path):
    f = tmp_path / "breadcrumb.md"
    f.write_text("# Title\n## My Section\n### My Subsection\nContent here.", encoding="utf-8")
    chunks = chunk_file(str(f))
    ph = chunks[0]["metadata"]["parent_headings"]
    assert "My Section" in ph
    assert "My Subsection" in ph

def test_chunk_file_language_russian(tmp_path):
    f = tmp_path / "ru.md"
    f.write_text(
        "# Заголовок\n## Раздел\nЭто русскоязычный контент для проверки определения языка.",
        encoding="utf-8",
    )
    chunks = chunk_file(str(f))
    assert chunks[0]["metadata"]["language"] == "ru"

def test_chunk_file_language_english(tmp_path):
    f = tmp_path / "en.md"
    f.write_text("# Title\n## Section\nThis is all English content.", encoding="utf-8")
    chunks = chunk_file(str(f))
    assert chunks[0]["metadata"]["language"] == "en"


# --- CLI ---

def test_cli_creates_valid_jsonl(tmp_path):
    md = tmp_path / "cli.md"
    md.write_text("# Title\n## Section\nContent here.", encoding="utf-8")
    out = tmp_path / "out.jsonl"
    result = subprocess.run(
        [sys.executable, "chunker/chunk.py", "--files", str(md), "--out", str(out)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
    lines = out.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) >= 1
    obj = json.loads(lines[0])
    assert "text" in obj
    assert "metadata" in obj

def test_cli_skips_non_md_files(tmp_path):
    json_file = tmp_path / "data.json"
    json_file.write_text('{"key": "value"}', encoding="utf-8")
    out = tmp_path / "out.jsonl"
    result = subprocess.run(
        [sys.executable, "chunker/chunk.py", "--files", str(json_file), "--out", str(out)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    # Output should exist but be empty (no chunks from non-.md file)
    content = out.read_text(encoding="utf-8").strip() if out.exists() else ""
    assert content == ""
```

- [ ] **Step 2: Run tests to verify they all fail**

```bash
python3 -m pytest chunker/test_chunk.py -v 2>&1 | head -30
```

Expected: `ImportError: No module named 'chunk'` or similar — all fail. If you see anything else, stop and investigate.

---

## Task 3: Implement chunker/chunk.py

**Files:**
- Create: `chunker/chunk.py`

- [ ] **Step 1: Write chunk.py**

Create `chunker/chunk.py`:

```python
#!/usr/bin/env python3
"""
chunk.py — Markdown → JSONL chunker for vector DB ingestion.
CLI: python chunker/chunk.py --files file1.md file2.md ... --out output.jsonl
"""
import argparse
import json
import os
import re
import sys

TARGET_TOKENS = 450
MIN_TOKENS = 300
MAX_TOKENS = 600

STOP_WORDS = {
    # English
    "the","a","an","is","are","was","were","be","been","being","have","has","had",
    "do","does","did","will","would","could","should","may","might","shall",
    "to","of","in","on","at","for","with","by","from","as","and","or","not",
    "this","that","these","those","it","its","we","our","you","your","they",
    "their","i","my","he","she","his","her","if","when","then","so","but",
    "also","all","any","no","up","out","can","use","used","into","than","more",
    "about","its","such","each","been","than","their","them","they","then",
    # Russian
    "в","на","с","по","за","при","о","об","из","для","к","от","до",
    "и","или","но","что","как","это","та","те","он","она","они",
    "его","её","их","мы","вы","я","не","же","бы","ли","все","при",
    "который","которая","которые","если","то","да","нет","также","здесь",
}


def count_tokens(text: str) -> int:
    return len(text) // 4


def detect_language(text: str) -> str:
    if not text:
        return "en"
    cyrillic = sum(1 for c in text if "Ѐ" <= c <= "ӿ")
    return "ru" if cyrillic / len(text) > 0.15 else "en"


def extract_title(content: str, fallback: str = "") -> str:
    m = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    return m.group(1).strip() if m else fallback


def extract_summary(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^#+\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\*\*|__|\*|_", "", cleaned)
    cleaned = re.sub(r"`[^`]*`", "", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    m = re.search(r"[^.!?]*[.!?]", cleaned)
    sentence = m.group(0).strip() if m else cleaned[:200].strip()
    return sentence[:200]


def extract_keywords(text: str, headings: list) -> list:
    combined = " ".join(headings) + " " + text
    tokens = re.findall(r"[a-zа-яёA-ZА-ЯЁ]{3,}", combined.lower())
    freq: dict = {}
    for t in tokens:
        if t not in STOP_WORDS:
            freq[t] = freq.get(t, 0) + 1
    return [w for w, _ in sorted(freq.items(), key=lambda x: -x[1])[:8]]


def _strip_heading(line: str) -> str:
    return re.sub(r"^#+\s+", "", line).strip()


def parse_leaf_nodes(content: str) -> list:
    """
    Returns list of dicts: {h2, h3, text}
      h2=None, h3=None  → preamble (content before first H2)
      h2="...", h3=None → H2 block with no H3 children
      h2="...", h3="…"  → H3 block within an H2
    Heading lines are NOT included in text.
    """
    lines = content.split("\n")
    nodes: list = []
    current_h2 = None
    current_h3 = None
    buffer: list = []

    def flush():
        t = "\n".join(buffer).strip()
        if t:
            nodes.append({"h2": current_h2, "h3": current_h3, "text": t})

    for line in lines:
        if re.match(r"^##\s+", line) and not re.match(r"^###", line):
            flush()
            buffer.clear()
            current_h2 = _strip_heading(line)
            current_h3 = None
        elif re.match(r"^###\s+", line):
            flush()
            buffer.clear()
            current_h3 = _strip_heading(line)
        else:
            buffer.append(line)

    flush()
    return nodes


def _split_by_paragraphs(text: str) -> list:
    """Split text at blank lines when > MAX_TOKENS. Adds 1-paragraph overlap on mid-splits."""
    paragraphs = [p for p in re.split(r"\n{2,}", text.strip()) if p.strip()]
    if not paragraphs:
        return [text]

    result = []
    current: list = []
    current_tokens = 0

    for para in paragraphs:
        para_tokens = count_tokens(para)
        if current_tokens + para_tokens > MAX_TOKENS and current:
            result.append("\n\n".join(current))
            overlap = current[-1]
            current = [overlap, para]
            current_tokens = count_tokens(overlap) + para_tokens
        else:
            current.append(para)
            current_tokens += para_tokens

    if current:
        result.append("\n\n".join(current))

    return result if result else [text]


def _emit_parts(parts: list, h2_label, emit_fn) -> None:
    """Emit one or more chunks from accumulated (h3, text) pairs."""
    if not parts:
        return
    text = "\n\n".join(t for _, t in parts)
    h3_labels = [h3 for h3, _ in parts if h3]
    h3 = h3_labels[0] if len(h3_labels) == 1 else None
    emit_fn(h2_label, h3, text)


def chunk_file(filepath: str) -> list:
    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    basename = os.path.basename(filepath)
    title = extract_title(content, fallback=os.path.splitext(basename)[0])
    nodes = parse_leaf_nodes(content)
    language = detect_language(content)

    chunks: list = []
    idx = [0]

    def emit(h2, h3, text):
        parent = [x for x in [h2, h3] if x]
        parts = _split_by_paragraphs(text) if count_tokens(text) > MAX_TOKENS else [text]
        for part in parts:
            if not part.strip():
                continue
            chunks.append({
                "text": part,
                "metadata": {
                    "chunk_id": f"{basename}:{idx[0]}",
                    "source_file": basename,
                    "file_path": filepath,
                    "title": title,
                    "parent_headings": parent,
                    "keywords": extract_keywords(part, parent),
                    "summary": extract_summary(part),
                    "language": language,
                },
            })
            idx[0] += 1

    # Group leaf nodes by H2, preserving document order
    h2_order: list = []
    h2_groups: dict = {}
    for node in nodes:
        key = node["h2"] or "__preamble__"
        if key not in h2_groups:
            h2_order.append(key)
            h2_groups[key] = []
        h2_groups[key].append(node)

    for h2_key in h2_order:
        group = h2_groups[h2_key]
        h2_label = None if h2_key == "__preamble__" else h2_key
        acc_parts: list = []
        acc_tokens = 0

        for node in group:
            node_tokens = count_tokens(node["text"])
            if acc_tokens + node_tokens > MAX_TOKENS and acc_parts:
                _emit_parts(acc_parts, h2_label, emit)
                acc_parts = []
                acc_tokens = 0
            acc_parts.append((node["h3"], node["text"]))
            acc_tokens += node_tokens

        _emit_parts(acc_parts, h2_label, emit)

    return chunks


def main():
    parser = argparse.ArgumentParser(description="Chunk markdown files into JSONL")
    parser.add_argument("--files", nargs="+", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    all_chunks: list = []
    for fp in args.files:
        if not fp.endswith(".md"):
            print(f"skip (not .md): {fp}", file=sys.stderr)
            continue
        if not os.path.isfile(fp):
            print(f"not found: {fp}", file=sys.stderr)
            continue
        try:
            file_chunks = chunk_file(fp)
            all_chunks.extend(file_chunks)
            print(f"{fp}: {len(file_chunks)} chunks", file=sys.stderr)
        except Exception as exc:
            print(f"error: {fp}: {exc}", file=sys.stderr)
            raise

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    with open(args.out, "w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"total: {len(all_chunks)} chunks → {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run all tests**

```bash
python3 -m pytest chunker/test_chunk.py -v
```

Expected: all tests pass (`PASSED`). If any fail, read the error and fix `chunk.py` before continuing.

- [ ] **Step 3: Commit**

```bash
git add chunker/chunk.py chunker/test_chunk.py
git commit -m "feat: implement markdown chunker with tests"
```

---

## Task 4: Run 7 parallel subagents to generate partial JSONL

**Files:**
- Create: `chunker/partial/group_1.jsonl` through `group_7.jsonl`

**Important:** Dispatch ALL 7 subagents in a single `Agent` tool call batch so they run in parallel. Each subagent:
1. `cd` to the project root first (or use absolute paths)
2. Runs `chunk.py` with its file list
3. Verifies the output file exists and has > 0 lines

- [ ] **Step 1: Dispatch 7 parallel Sonnet subagents**

Send one message with 7 simultaneous `Agent` tool calls (subagent_type=`claude`, model=`sonnet`).

**Group 1 prompt:**
> Run from the project root `/path/to/proshop_mern`. Execute:
> ```bash
> python3 chunker/chunk.py \
>   --files docs/project-data/architecture.md \
>           docs/project-data/dev-history.md \
>           docs/project-data/glossary.md \
>   --out chunker/partial/group_1.jsonl
> wc -l chunker/partial/group_1.jsonl
> ```
> Report the exit code and line count.

**Group 2 prompt:**
> Run from the project root. Execute:
> ```bash
> python3 chunker/chunk.py \
>   --files docs/project-data/best-practices.md \
>   --out chunker/partial/group_2.jsonl
> wc -l chunker/partial/group_2.jsonl
> ```

**Group 3 prompt:**
> Run from the project root. Execute:
> ```bash
> python3 chunker/chunk.py \
>   --files docs/project-data/feature-flags-spec.md \
>           docs/project-data/features-analysis-ru.md \
>   --out chunker/partial/group_3.jsonl
> wc -l chunker/partial/group_3.jsonl
> ```

**Group 4 prompt:**
> Run from the project root. Execute:
> ```bash
> python3 chunker/chunk.py \
>   --files docs/project-data/features/admin.md \
>           docs/project-data/features/auth.md \
>           docs/project-data/features/cart.md \
>           docs/project-data/features/catalog.md \
>           docs/project-data/features/checkout.md \
>           docs/project-data/features/payments.md \
>   --out chunker/partial/group_4.jsonl
> wc -l chunker/partial/group_4.jsonl
> ```

**Group 5 prompt:**
> Run from the project root. Execute:
> ```bash
> python3 chunker/chunk.py \
>   --files docs/project-data/adrs/adr-001-mongodb-vs-postgres.md \
>           docs/project-data/adrs/adr-002-redux-vs-context.md \
>           docs/project-data/adrs/adr-003-jwt-vs-session.md \
>           docs/project-data/adrs/adr-004-paypal-vs-stripe.md \
>           docs/project-data/adrs/adr-005-bootstrap-vs-tailwind.md \
>           docs/project-data/incidents/i-001-paypal-double-charge.md \
>           docs/project-data/incidents/i-002-mongo-connection-pool-exhaustion.md \
>           docs/project-data/incidents/i-003-jwt-secret-leak.md \
>   --out chunker/partial/group_5.jsonl
> wc -l chunker/partial/group_5.jsonl
> ```

**Group 6 prompt:**
> Run from the project root. Execute:
> ```bash
> python3 chunker/chunk.py \
>   --files docs/project-data/api/auth.md \
>           docs/project-data/api/orders.md \
>           docs/project-data/api/products.md \
>           docs/project-data/api/uploads.md \
>           docs/project-data/api/users.md \
>           docs/project-data/pages/INDEX.md \
>           docs/project-data/pages/admin-orders.md \
>           docs/project-data/pages/admin-product-edit.md \
>           docs/project-data/pages/admin-products.md \
>           docs/project-data/pages/admin-user-edit.md \
>           docs/project-data/pages/admin-users.md \
>           docs/project-data/pages/cart.md \
>           docs/project-data/pages/home.md \
>           docs/project-data/pages/login.md \
>           docs/project-data/pages/order.md \
>           docs/project-data/pages/payment.md \
>           docs/project-data/pages/place-order.md \
>           docs/project-data/pages/product.md \
>           docs/project-data/pages/profile.md \
>           docs/project-data/pages/register.md \
>           docs/project-data/pages/shipping.md \
>   --out chunker/partial/group_6.jsonl
> wc -l chunker/partial/group_6.jsonl
> ```

**Group 7 prompt:**
> Run from the project root. Execute:
> ```bash
> python3 chunker/chunk.py \
>   --files docs/project-data/runbooks/ab-test-setup.md \
>           docs/project-data/runbooks/db-seed-and-reset.md \
>           docs/project-data/runbooks/deploy.md \
>           docs/project-data/runbooks/feature-flag-toggle.md \
>           docs/project-data/runbooks/incident-response.md \
>           docs/project-data/runbooks/local-setup.md \
>   --out chunker/partial/group_7.jsonl
> wc -l chunker/partial/group_7.jsonl
> ```

- [ ] **Step 2: Verify all 7 partial files exist and are non-empty**

```bash
for f in chunker/partial/group_{1..7}.jsonl; do
  echo -n "$f: "; wc -l < "$f"
done
```

Expected: all files exist, all have > 0 lines.

---

## Task 5: Merge partial files → chunks.jsonl and update report.md

**Files:**
- Create: `chunks.jsonl`
- Modify: `report.md`

- [ ] **Step 1: Merge all partial files**

```bash
cat chunker/partial/group_{1..7}.jsonl > chunks.jsonl
```

- [ ] **Step 2: Verify total chunk count and JSONL validity**

```bash
wc -l chunks.jsonl
python3 -c "
import json
with open('chunks.jsonl') as f:
    lines = [json.loads(l) for l in f if l.strip()]
langs = {}
for c in lines:
    l = c['metadata']['language']
    langs[l] = langs.get(l, 0) + 1
print(f'Total chunks: {len(lines)}')
print(f'Languages: {langs}')
files = len({c[\"metadata\"][\"source_file\"] for c in lines})
print(f'Source files: {files}')
"
```

Expected: total ≥ 200, both `en` and `ru` present, source files = 38.

- [ ] **Step 3: Update report.md**

Add the following section to `report.md` (append at end):

```markdown
## Chunking Pipeline

- **Output file:** `chunks.jsonl` (one JSON object per line)
- **Source:** `docs/project-data/` (38 markdown files from [Serg1kk/aidev-course-materials](https://github.com/Serg1kk/aidev-course-materials/tree/main/M3/project-data))
- **Chunk schema fields:** `text`, `chunk_id`, `source_file`, `file_path`, `title`, `parent_headings`, `keywords`, `summary`, `language`
- **Chunking script:** `chunker/chunk.py` — pure stdlib Python, no external deps
- **Total chunks:** [fill in from Step 2 output]
- **Languages detected:** en, ru
```

Replace `[fill in from Step 2 output]` with the actual number.

- [ ] **Step 4: Final commit**

```bash
git add chunks.jsonl chunker/partial/ report.md
git commit -m "feat: generate chunks.jsonl from project-data markdown files"
```

---

## Self-Review

**Spec coverage check:**
- ✅ Download docs/project-data/ → Task 1
- ✅ chunk size 300-600 tokens → `MAX_TOKENS=600`, `TARGET_TOKENS=450` in chunk.py
- ✅ All metadata fields → `emit()` in chunk.py, verified in `test_chunk_file_metadata_all_fields_present`
- ✅ Semantic splitting by H2/H3 → `parse_leaf_nodes` + H2-group accumulation loop
- ✅ Merge small H3s → greedy accumulation up to MAX_TOKENS
- ✅ Split large sections by paragraphs → `_split_by_paragraphs` called in `emit()`
- ✅ Overlap on mid-section splits → `_split_by_paragraphs` keeps last paragraph as overlap
- ✅ keywords heuristic → `extract_keywords` (freq + stop-words)
- ✅ summary heuristic → `extract_summary` (first sentence)
- ✅ language detection → `detect_language` (15% Cyrillic threshold)
- ✅ features.json skipped → `if not fp.endswith(".md")` in CLI
- ✅ Output chunks.jsonl → Task 5
- ✅ 7 parallel subagents → Task 4
- ✅ report.md updated → Task 5, Step 3

**Placeholder scan:** None found. All code steps contain actual code.

**Type consistency:** `parse_leaf_nodes` returns `list[dict]` with keys `h2`, `h3`, `text` — used correctly in `chunk_file`. `_emit_parts` receives `list[tuple[str|None, str]]` — matches how `acc_parts` is built.
