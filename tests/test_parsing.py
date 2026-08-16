"""文档解析（阶段 3）单元测试。"""
import pytest

from app.parsing.parser import extract_text, is_supported


def test_extract_text_txt(tmp_path):
    p = tmp_path / "note.txt"
    p.write_text("第一行\n第二行", encoding="utf-8")
    assert extract_text(p) == "第一行\n第二行"


def test_extract_text_markdown(tmp_path):
    p = tmp_path / "note.md"
    p.write_text("# 标题\n\n正文内容", encoding="utf-8")
    text = extract_text(p)
    assert "标题" in text
    assert "正文内容" in text


def test_extract_text_unsupported_raises(tmp_path):
    p = tmp_path / "archive.zip"
    p.write_bytes(b"PK\x03\x04")
    with pytest.raises(ValueError):
        extract_text(p)


def test_is_supported():
    assert is_supported("a.txt")
    assert is_supported("a.md")
    assert is_supported("a.markdown")
    assert is_supported("a.pdf")
    assert is_supported("a.docx")
    assert is_supported("a.pptx")
    assert is_supported("a.png")
    assert is_supported("A.JPG")
    assert not is_supported("a.zip")
    assert not is_supported("noext")
