"""引用格式工具测试（本地规则，确定性输出）。"""
from app.agent import tools as tools_mod


def _run(args_json: str) -> str:
    registry = tools_mod.build_default_registry()
    return registry.execute("citation_format", args_json)


def test_journal_citation():
    out = _run(
        '{"type": "journal", "authors": "San Zhang", "title": "Attention Mechanisms", '
        '"journal": "Journal of AI", "year": "2024", "volume": "12", "issue": "3", "pages": "45-60"}'
    )
    assert "GB/T 7714-2015" in out
    assert "Journal of AI" in out
    assert "Zhang, S." in out  # APA 英文姓名转换
    assert "[J]" in out


def test_chinese_authors_gb():
    out = _run(
        '{"type": "book", "authors": "张三, 李四", "title": "机器学习", '
        '"publisher": "清华大学出版社", "place": "北京", "year": "2023"}'
    )
    assert "[M]" in out
    assert "张三、李四" in out  # GB/T 用顿号
    assert "清华大学出版社" in out


def test_thesis_and_web():
    out = _run(
        '{"type": "thesis", "authors": "王五", "title": "基于深度学习的推荐系统", '
        '"city": "北京", "school": "北京大学", "year": "2024"}'
    )
    assert "[D]" in out

    out2 = _run(
        '{"type": "web", "authors": "OpenAI", "title": "GPT-4 Technical Report", '
        '"site": "OpenAI", "url": "https://openai.com/gpt-4", "year": "2023", "access_date": "2026-08-15"}'
    )
    assert "[EB/OL]" in out2
    assert "https://openai.com/gpt-4" in out2


def test_invalid_type():
    out = _run('{"type": "video", "authors": "a", "title": "t", "year": "2024"}')
    assert "错误" in out
