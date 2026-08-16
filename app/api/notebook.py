"""错题本 API（阶段 4：作业与考试）。"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.deps import get_notebook
from app.store.notebook import WrongQuestionStore

router = APIRouter(prefix="/wrong-questions", tags=["notebook"])


@router.get("")
def list_wrong_questions(
    subject: str | None = None,
    knowledge_point: str | None = None,
    reviewed: bool | None = None,
    notebook: WrongQuestionStore = Depends(get_notebook),
):
    """错题列表（可按学科 / 考点 / 掌握状态过滤）。"""
    return notebook.list(
        subject=subject, knowledge_point=knowledge_point, reviewed=reviewed
    )


class WrongQuestionIn(BaseModel):
    question: str = Field(..., min_length=1, max_length=8000, description="题目原文")
    subject: str = Field(default="", max_length=100, description="学科")
    answer: str = Field(default="", max_length=4000, description="正确答案")
    analysis: str = Field(default="", max_length=4000, description="解析/错因")
    knowledge_points: list[str] | None = Field(default=None, description="考点/知识点列表")


@router.post("")
def add_wrong_question(
    body: WrongQuestionIn,
    notebook: WrongQuestionStore = Depends(get_notebook),
):
    """新增错题。"""
    return notebook.add(
        question=body.question,
        subject=body.subject,
        answer=body.answer,
        analysis=body.analysis,
        knowledge_points=body.knowledge_points,
        source="api",
    )


@router.get("/stats")
def wrong_question_stats(notebook: WrongQuestionStore = Depends(get_notebook)):
    """按考点聚合统计（复习优先级参考）。"""
    return notebook.stats()


@router.get("/practice")
def practice_set(
    count: int = Query(default=3, ge=1, le=20),
    subject: str | None = None,
    knowledge_point: str | None = None,
    notebook: WrongQuestionStore = Depends(get_notebook),
):
    """错题重练组卷：未掌握优先，其余随机。"""
    return notebook.practice(count=count, subject=subject, knowledge_point=knowledge_point)


class ReviewIn(BaseModel):
    reviewed: bool = Field(..., description="是否已掌握")


@router.put("/{qid}/review")
def set_reviewed(
    qid: int,
    body: ReviewIn,
    notebook: WrongQuestionStore = Depends(get_notebook),
):
    """标记已掌握 / 未掌握。"""
    if not notebook.set_reviewed(qid, body.reviewed):
        raise HTTPException(status_code=404, detail="错题不存在")
    return {"id": qid, "reviewed": body.reviewed}


@router.delete("/{qid}")
def delete_wrong_question(qid: int, notebook: WrongQuestionStore = Depends(get_notebook)):
    """删除错题。"""
    if not notebook.delete(qid):
        raise HTTPException(status_code=404, detail="错题不存在")
    return {"deleted": qid}
