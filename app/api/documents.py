"""文档上传与管理 API（阶段 3/5：课程学习与论文文献）。"""
import re
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile

from app.api.deps import get_kb
from app.config import settings
from app.parsing.parser import extract_text, is_supported
from app.rag.kb import KnowledgeBase

router = APIRouter(prefix="/documents", tags=["documents"])

# 保留：字母、数字、下划线、点、连字符与中文；其余替换为下划线
_ILLEGAL_RE = re.compile(r"[^\w.\-]")

CATEGORIES = {"course", "thesis", "other"}


def _safe_filename(name: str) -> str:
    """安全化文件名：去路径分隔符、去非法字符、防路径穿越。"""
    basename = name.replace("\\", "/").split("/")[-1]
    cleaned = _ILLEGAL_RE.sub("_", basename).strip("._ ")
    return cleaned or "upload"


def _store_path(filename: str) -> Path:
    """解析上传目录内的落盘路径；文件名冲突时追加时间戳后缀。"""
    uploads = settings.uploads_path
    uploads.mkdir(parents=True, exist_ok=True)
    target = uploads / filename
    if target.exists():
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        target = uploads / f"{target.stem}_{ts}{target.suffix}"
    return target


@router.post("")
async def upload_document(
    file: UploadFile,
    category: str = Form(default="course", description="文档分类：course/thesis/other"),
    kb: KnowledgeBase = Depends(get_kb),
):
    """上传材料：解析文本 → 入库。成功 status='ready'；解析失败/空文本 status='failed'。"""
    from app.core.runtime import get_runtime

    if not get_runtime().permissions()["upload"]:
        raise HTTPException(status_code=403, detail="材料上传已禁用：请在设置 → 权限中开启")
    if category not in CATEGORIES:
        raise HTTPException(status_code=422, detail=f"不支持的分类：{category}，可选 {sorted(CATEGORIES)}")
    if not file.filename:
        raise HTTPException(status_code=422, detail="缺少文件名")
    if not is_supported(file.filename):
        ext = Path(file.filename).suffix or "未知"
        raise HTTPException(status_code=422, detail=f"不支持的文件格式：{ext}")

    filename = _safe_filename(file.filename)
    target = _store_path(filename)
    content = await file.read()
    target.write_bytes(content)

    try:
        text = extract_text(target)
    except Exception:  # noqa: BLE001 —— 解析异常转为 failed 记录
        return kb.add_failed_document(target.name, category=category)

    if not text or not text.strip():
        return kb.add_failed_document(target.name, char_count=len(text), category=category)

    record = kb.add_document(target.name, text, category=category)
    return {
        "id": record["id"],
        "name": record["name"],
        "category": record["category"],
        "status": "ready",
        "char_count": record["char_count"],
        "chunk_count": record["chunk_count"],
    }


@router.get("")
def list_documents(kb: KnowledgeBase = Depends(get_kb)):
    """列出知识库文档。"""
    return kb.list_documents()


@router.delete("/{doc_id}")
def delete_document(doc_id: int, kb: KnowledgeBase = Depends(get_kb)):
    """删除文档及其全部切片。"""
    if not kb.delete_document(doc_id):
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"deleted": doc_id}
