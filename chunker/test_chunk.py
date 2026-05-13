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
    assert detect_language("Привет мир это русский текст для теста проверки") == "ru"

def test_detect_language_mixed_below_threshold():
    assert detect_language("a" * 100 + "абвгд" * 2) == "en"

def test_detect_language_empty():
    assert detect_language("") == "en"


# --- extract_title ---

def test_extract_title_found():
    assert extract_title("# My Great Title\n## Section\ncontent") == "My Great Title"

def test_extract_title_with_leading_space():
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
    result = extract_summary("no terminator here at all")
    assert len(result) <= 200
    assert result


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
    section = "word " * 160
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
    small = "word " * 40
    f = tmp_path / "merge.md"
    f.write_text(
        f"# Title\n## Section\n### Part A\n{small}\n### Part B\n{small}",
        encoding="utf-8",
    )
    chunks = chunk_file(str(f))
    assert len(chunks) == 1

def test_chunk_file_large_section_splits_into_multiple(tmp_path):
    para = "interesting technical content about systems " * 18 + "\n\n"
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
    content = out.read_text(encoding="utf-8").strip() if out.exists() else ""
    assert content == ""
