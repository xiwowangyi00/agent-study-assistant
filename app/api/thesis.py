"""论文项目档案 API（阶段 5：论文与科研）。"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_thesis_projects
from app.store.thesis import STAGES, ThesisProjectStore

router = APIRouter(prefix="/thesis-projects", tags=["thesis"])


@router.get("")
def list_projects(store: ThesisProjectStore = Depends(get_thesis_projects)):
    """论文项目列表。"""
    return store.list()


class ThesisProjectIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="论文题目")
    direction: str = Field(default="", max_length=500, description="研究方向")
    stage: str = Field(default="选题", max_length=50, description=f"阶段：{STAGES}")
    deadline: str = Field(default="", max_length=100, description="截止时间，如：2026-12-01")
    outline: str = Field(default="", max_length=8000, description="大纲/备注")


@router.post("")
def save_project(
    body: ThesisProjectIn,
    store: ThesisProjectStore = Depends(get_thesis_projects),
):
    """新增/更新论文项目（同题目视为更新）。"""
    return store.save(
        title=body.title,
        direction=body.direction,
        stage=body.stage,
        deadline=body.deadline,
        outline=body.outline,
    )


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    store: ThesisProjectStore = Depends(get_thesis_projects),
):
    """删除论文项目。"""
    if not store.delete(project_id):
        raise HTTPException(status_code=404, detail="论文项目不存在")
    return {"deleted": project_id}
