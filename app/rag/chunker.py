"""文本切分（阶段 3/6）：按 Markdown 标题 / 段落边界自适应切分，chunk 带章节上下文。"""
import re

# 空行（可能含空格）作为段落边界
_PARAGRAPH_SPLIT_RE = re.compile(r"\n\s*\n")
# Markdown 标题（1~6 级，# 前允许 0~3 个空格）
_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$")


def _hard_split(paragraph: str, size: int, overlap: int) -> list[str]:
    """超长段落按固定大小硬切，保留 overlap 字符重叠。"""
    step = max(size - overlap, 1)
    chunks: list[str] = []
    start = 0
    n = len(paragraph)
    while start < n:
        end = min(start + size, n)
        chunk = paragraph[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start += step
    return chunks


def chunk_text(text: str, size: int = 500, overlap: int = 50) -> list[dict]:
    """把长文本切成不超过 size 的块，返回 [{"text": str, "section": str}]。

    - Markdown 标题（# ~ ######）视为章节边界，其后内容归属该章节；
    - 空行/段落边界优先切分；超长段落按 size 硬切并保留 overlap；
    - section 用于检索结果的引用标注（来源：文件名 · 章节）。
    """
    text = (text or "").strip()
    if not text:
        return []

    chunks: list[dict] = []
    section = ""
    buffer: list[str] = []
    buffer_len = 0

    def flush() -> None:
        nonlocal buffer, buffer_len
        if buffer:
            content = "\n".join(buffer).strip()
            if content:
                chunks.append({"text": content, "section": section})
        buffer = []
        buffer_len = 0

    for line in text.splitlines():
        heading = _HEADING_RE.match(line)
        if heading:
            flush()
            section = heading.group(1).strip()
            continue
        if not line.strip():
            flush()
            continue
        buffer.append(line)
        buffer_len += len(line)
        if buffer_len >= size:
            flush()

    flush()

    # 超长块再硬切（保留章节信息）
    final: list[dict] = []
    for chunk in chunks:
        if len(chunk["text"]) > size * 2:
            for piece in _hard_split(chunk["text"], size, overlap):
                final.append({"text": piece, "section": chunk["section"]})
        else:
            final.append(chunk)

    if not final and text:
        final.append({"text": text[:size], "section": ""})

    return final
