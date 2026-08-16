"""轻量 token 估算（无外部 tokenizer）。

启发式：CJK 字符 ≈ 1 token/字，其余字符 ≈ 1 token/4 字符。
用于输入栏「上下文用量」显示，不是精确计数。
"""
import re

_CJK_RE = re.compile(r"[\u3000-\u9fff]")


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = len(_CJK_RE.findall(text))
    other = max(len(text) - cjk, 0)
    return cjk + (other + 3) // 4


def estimate_messages_tokens(messages) -> int:
    return sum(estimate_tokens(m.get("content") or "") for m in messages)
