"""长期记忆 API：学生画像 + 课程列表 + 模块列表（阶段 2）。"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_memory
from app.config import settings
from app.store.memory import MemoryStore

router = APIRouter(tags=["memory"])


@router.get("/profile")
def get_profile(memory: MemoryStore = Depends(get_memory)):
    """获取学生画像（未设置返回空对象）。"""
    return memory.get_profile() or {}


class ProfileIn(BaseModel):
    school: str = Field(default="", max_length=100, description="学校")
    major: str = Field(default="", max_length=100, description="专业")
    grade: str = Field(default="", max_length=50, description="年级，如：大二")


@router.put("/profile")
def put_profile(body: ProfileIn, memory: MemoryStore = Depends(get_memory)):
    """保存/更新学生画像。"""
    return memory.upsert_profile(body.model_dump())


@router.get("/courses")
def list_courses(memory: MemoryStore = Depends(get_memory)):
    """列出课程。"""
    return memory.list_courses()


class CourseIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="课程名")
    term: str = Field(default="", max_length=50, description="学期，如：2026秋")


@router.post("/courses")
def add_course(body: CourseIn, memory: MemoryStore = Depends(get_memory)):
    """添加课程。"""
    return memory.add_course(body.name, body.term)


@router.delete("/courses/{course_id}")
def delete_course(course_id: int, memory: MemoryStore = Depends(get_memory)):
    """删除课程。"""
    if not memory.delete_course(course_id):
        raise HTTPException(status_code=404, detail="课程不存在")
    return {"deleted": course_id}


@router.get("/modules")
def list_modules():
    """模块列表与开关状态。"""
    return [
        {"id": "course", "name": "课程学习与知识梳理", "enabled": settings.module_course},
        {"id": "homework", "name": "作业与考试", "enabled": settings.module_homework},
        {"id": "thesis", "name": "论文与科研", "enabled": settings.module_thesis},
        {"id": "general", "name": "普通问答", "enabled": True},
    ]
