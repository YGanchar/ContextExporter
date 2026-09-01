import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.restorer import parse_markdown, _is_legacy_format, _parse_new, _parse_legacy


def build_new_doc(files):
    """Собирает выгрузку в новом length-prefixed формате (как воркер/CLI)."""
    header = "# Context Export\nProject: /proj\nMode: imports\nFiles: {}\n".format(len(files))
    tree = "main.py — 12 bytes\n"
    body = "".join(f"# {rel}\n{len(content)}\n{content}\n" for rel, content in files)
    return header + tree + "\n" + body


def build_legacy_doc(files):
    """Собирает выгрузку в старом four-backtick формате."""
    header = "# Context Export\nProject: /proj\nMode: imports\nFiles: {}\n".format(len(files))
    tree = "main.py — 12 bytes\n"
    body = "".join(f"# {rel}\n````\n{content}\n````\n" for rel, content in files)
    return header + tree + "\n" + body


def test_new_format_roundtrip_with_fences():
    # Контент .md-файла содержит четыре бэтика, тройные бэтики и строку-заголовок —
    # ровно то, что ломало старый парсер.
    md_body = "# Заголовок\n\nSome prose.\n\n```python\nx = 1\n```\n\n````\nescaped\n````\n"
    code_body = "def f():\n    return '````'  # literal four backticks\n"
    files = [("README.md", md_body), ("pkg/mod.py", code_body)]
    doc = build_new_doc(files)

    assert not _is_legacy_format(doc)
    restored = dict(parse_markdown(doc))

    assert restored["README.md"] == md_body
    assert restored["pkg/mod.py"] == code_body


def test_detect_is_structural_not_by_backticks():
    # Даже если в контенте первого файла четыре бэтика, формат — new (длина после
    # заголовка числовая), а не legacy.
    md_body = "````\n````\n"
    doc = build_new_doc([("README.md", md_body)])
    assert not _is_legacy_format(doc)
    assert dict(parse_markdown(doc))["README.md"] == md_body


def test_legacy_still_detected_and_parsed():
    doc = build_legacy_doc([("main.py", "import sys\n"), ("README.md", "hello\n")])
    assert _is_legacy_format(doc)
    restored = dict(parse_markdown(doc))
    assert restored["main.py"] == "import sys\n"
    assert restored["README.md"] == "hello\n"


def test_empty_content():
    doc = build_new_doc([("empty.txt", ""), ("pkg/__init__.py", "")])
    assert not _is_legacy_format(doc)
    restored = dict(parse_markdown(doc))
    assert restored["empty.txt"] == ""
    assert restored["pkg/__init__.py"] == ""


def test_content_with_hash_line_not_treated_as_header():
    # Строка '# Context Export' внутри контента не должна восприниматься как
    # заголовок нового файла.
    body = "# Context Export\nProject: /x\nMode: all\nFiles: 0\n"
    doc = build_new_doc([("notes.md", body)])
    restored = dict(parse_markdown(doc))
    assert "notes.md" in restored
    # Должен быть ровно один файл, а не «распад» на несколько.
    assert len(parse_markdown(doc)) == 1
    assert restored["notes.md"] == body


def test_integer_like_line_in_body_is_safe():
    # Строка, выглядящая как длина, но находящаяся внутри контента, не путается.
    body = "count = 42\n42\n# not a header\n"
    doc = build_new_doc([("data.txt", body)])
    assert dict(parse_markdown(doc))["data.txt"] == body


def test_unicode_length_is_codepoints():
    body = "café — naïve — 😀 — 日本語\n"
    doc = build_new_doc([("unicode.md", body)])
    assert len(body) < len(body.encode("utf-8"))  # не ASCII: длина в кодпоинтах < байт
    assert dict(parse_markdown(doc))["unicode.md"] == body


def test_truncated_legacy_no_closing_fence():
    # Старый формат: закрывающий fence опционален (обрезанный экспорт).
    header = "# Context Export\nProject: /proj\nMode: imports\nFiles: 1\n"
    tree = "main.py — 12 bytes\n"
    doc = header + tree + "\n# main.py\n````\nimport sys\n"
    assert _is_legacy_format(doc)
    restored = dict(parse_markdown(doc))
    assert restored["main.py"] == "import sys\n"


def test_parse_new_direct_offset_reading():
    # Прямая проверка: контент читается по длине, даже если внутри есть '\n' и '# '.
    rel = "a/b/c.py"
    content = "x = 1\n\n# comment\ny = 2\n"
    doc = f"# {rel}\n{len(content)}\n{content}\n"
    assert dict(_parse_new(doc)) == {rel: content}


if __name__ == '__main__':
    tests = [
        test_new_format_roundtrip_with_fences,
        test_detect_is_structural_not_by_backticks,
        test_legacy_still_detected_and_parsed,
        test_empty_content,
        test_content_with_hash_line_not_treated_as_header,
        test_integer_like_line_in_body_is_safe,
        test_unicode_length_is_codepoints,
        test_truncated_legacy_no_closing_fence,
        test_parse_new_direct_offset_reading,
    ]
    for t in tests:
        t()
    print(f'{len(tests)} tests passed')
