"""鲁棒性与安全护栏测试（阶段 8）。"""
from app.config import settings
from app.parsing.parser import is_supported
from app.rag.chunker import chunk_text


def test_long_document_chunks_bounded():
    """超长文档切分：每块有界、产生多个块。"""
    text = "知识就是力量，" * 5000  # ~50000 字符
    chunks = chunk_text(text, size=500, overlap=50)
    assert chunks
    assert len(chunks) > 50
    assert all(len(c["text"]) <= 500 for c in chunks)


def test_empty_and_tiny_text_chunking():
    assert chunk_text("") == []
    tiny = chunk_text("短文本")
    assert tiny and tiny[0]["text"] == "短文本"


def test_guardrails_in_system_prompt():
    """学术诚信护栏：系统提示词包含作业引导与论文红线。"""
    sp = settings.system_prompt
    assert ("不主动代写答案" in sp) or ("不代写" in sp)
    assert "作业" in sp and "论文" in sp


def test_skills_contain_redlines():
    """三大模块技能文档包含合规红线。"""
    from app.agent.skills import load_skill

    thesis = load_skill("thesis")
    assert "不代写" in thesis and "不编造文献" in thesis and "降重" in thesis

    homework = load_skill("homework")
    assert "先引导" in homework and "不直接给最终答案" in homework


def test_unsupported_formats_rejected():
    """文件格式白名单。"""
    assert is_supported("notes.md") is True
    assert is_supported("book.pdf") is True
    assert is_supported("slide.pptx") is True
    assert is_supported("a.exe") is False
    assert is_supported("a.zip") is False
