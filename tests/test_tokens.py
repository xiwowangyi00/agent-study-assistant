"""token 估算单元测试。"""
from app.llm.tokens import estimate_messages_tokens, estimate_tokens


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("你好世界") == 4  # CJK 1 token/字
    assert estimate_tokens("hello world") == 3  # 11 字符 / 4 ≈ 3
    assert estimate_tokens("数据结构与算法") == 7


def test_estimate_messages_tokens():
    messages = [
        {"role": "system", "content": "你好"},
        {"role": "user", "content": "abcdefgh"},
    ]
    assert estimate_messages_tokens(messages) == 2 + 2
