"""文档解析（阶段 3）：按扩展名分派，提取纯文本。

支持：.txt/.md/.markdown、.pdf、.docx、.pptx；图片返回空串（OCR 后续阶段实现）。
"""
from pathlib import Path

TEXT_EXTS = {".txt", ".md", ".markdown"}
PDF_EXTS = {".pdf"}
DOCX_EXTS = {".docx"}
PPTX_EXTS = {".pptx"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}

_SUPPORTED_EXTS = TEXT_EXTS | PDF_EXTS | DOCX_EXTS | PPTX_EXTS | IMAGE_EXTS


def is_supported(path: str | Path) -> bool:
    """判断文件扩展名是否受支持（图片暂返回空文本，仍视为已识别格式）。"""
    return Path(path).suffix.lower() in _SUPPORTED_EXTS


def _extract_pdf(path: Path) -> str:
    import fitz  # PyMuPDF

    doc = fitz.open(str(path))
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


def _extract_docx(path: Path) -> str:
    import docx  # python-docx

    document = docx.Document(str(path))
    return "\n".join(para.text for para in document.paragraphs)


def _extract_pptx(path: Path) -> str:
    from pptx import Presentation  # python-pptx

    prs = Presentation(str(path))
    texts: list[str] = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                texts.extend(para.text for para in shape.text_frame.paragraphs)
    return "\n".join(texts)


def extract_text(path: str | Path) -> str:
    """按扩展名提取文本；不支持的格式抛 ValueError。"""
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"文件不存在：{p}")
    ext = p.suffix.lower()

    if ext in TEXT_EXTS:
        return p.read_text(encoding="utf-8", errors="replace")
    if ext in PDF_EXTS:
        return _extract_pdf(p)
    if ext in DOCX_EXTS:
        return _extract_docx(p)
    if ext in PPTX_EXTS:
        return _extract_pptx(p)
    if ext in IMAGE_EXTS:
        print(f"[parser] 图片 {ext} 暂不支持 OCR，返回空文本（OCR 后续阶段实现）")
        return ""

    raise ValueError(f"不支持的文件格式：{ext or '无扩展名'}")
