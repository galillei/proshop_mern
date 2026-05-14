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

# When any key term appears in a chunk, its synonyms are also injected into keywords.
# This bridges vocabulary gaps between user queries and document terms.
KEYWORD_EXPANSIONS: dict[str, list[str]] = {
    "paypal":    ["checkout", "payment", "billing"],
    "payment":   ["checkout", "billing"],
    "ispaid":    ["checkout", "payment", "billing"],
    "payorder":  ["checkout", "payment"],
    "onapprove": ["checkout", "payment", "paypal"],
    "order":     ["checkout"],
    "stripe":    ["checkout", "payment", "billing"],
    "invoice":   ["billing", "payment"],
    "incident":  ["outage", "bug", "issue"],
    "outage":    ["incident", "downtime"],
    "connection": ["database", "db"],
    "mongoose":  ["database", "mongodb", "db"],
    "jwt":       ["auth", "token", "security"],
    "secret":    ["security", "credential", "auth"],
}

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

    # Top-8 by frequency
    top = [w for w, _ in sorted(freq.items(), key=lambda x: -x[1])[:8]]

    # Guaranteed domain synonyms: injected regardless of frequency ranking
    extra: set[str] = set()
    for term, synonyms in KEYWORD_EXPANSIONS.items():
        if term in freq:
            extra.update(s for s in synonyms if s not in freq)

    return top + sorted(extra)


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
        elif re.match(r"^#\s+", line):
            # Skip H1 heading lines — they are the document title, not content
            pass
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
