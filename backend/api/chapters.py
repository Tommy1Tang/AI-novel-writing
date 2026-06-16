"""
章节 CRUD API

提供章节的增删改查功能：
- GET / - 获取章节列表
- GET /{chapter_id} - 获取章节详情
- PUT /{chapter_id} - 更新章节
- DELETE /{chapter_id} - 删除章节
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from modules.common.database import get_session
from modules.common.models import Chapter

router = APIRouter()


class ChapterUpdate(BaseModel):
    """章节更新请求"""
    title: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    status: Optional[str] = None


class ChapterResponse(BaseModel):
    """章节响应"""
    id: str
    story_id: str
    chapter_number: int
    title: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    status: str = "draft"
    word_count: int = 0
    created_at: str
    updated_at: str


@router.get("/")
async def list_chapters(story_id: str):
    """
    获取章节列表
    
    返回指定故事的所有章节，按章节号排序。
    """
    session = get_session(story_id)
    try:
        chapters = session.query(Chapter).order_by(Chapter.chapter_number).all()
        
        return [
            ChapterResponse(
                id=ch.id,
                story_id=ch.story_id,
                chapter_number=ch.chapter_number,
                title=ch.title,
                content=ch.content,
                summary=ch.summary,
                status=ch.status or "draft",
                word_count=ch.word_count or 0,
                created_at=ch.created_at.isoformat() if ch.created_at else "",
                updated_at=ch.updated_at.isoformat() if ch.updated_at else "",
            )
            for ch in chapters
        ]
    finally:
        session.close()


@router.get("/{chapter_id}")
async def get_chapter(story_id: str, chapter_id: str):
    """
    获取章节详情
    
    返回指定章节的完整信息。
    """
    session = get_session(story_id)
    try:
        chapter = session.query(Chapter).filter(Chapter.id == chapter_id).first()
        
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        
        return ChapterResponse(
            id=chapter.id,
            story_id=chapter.story_id,
            chapter_number=chapter.chapter_number,
            title=chapter.title,
            content=chapter.content,
            summary=chapter.summary,
            status=chapter.status or "draft",
            word_count=chapter.word_count or 0,
            created_at=chapter.created_at.isoformat() if chapter.created_at else "",
            updated_at=chapter.updated_at.isoformat() if chapter.updated_at else "",
        )
    finally:
        session.close()


@router.put("/{chapter_id}")
async def update_chapter(story_id: str, chapter_id: str, data: ChapterUpdate):
    """
    更新章节
    
    更新章节的标题、内容、摘要或状态。
    """
    session = get_session(story_id)
    try:
        chapter = session.query(Chapter).filter(Chapter.id == chapter_id).first()
        
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        
        # 更新字段
        if data.title is not None:
            chapter.title = data.title
        if data.content is not None:
            chapter.content = data.content
            # 更新字数统计
            chapter.word_count = len(data.content)
        if data.summary is not None:
            chapter.summary = data.summary
        if data.status is not None:
            chapter.status = data.status
        
        chapter.updated_at = datetime.utcnow()
        session.commit()
        
        return ChapterResponse(
            id=chapter.id,
            story_id=chapter.story_id,
            chapter_number=chapter.chapter_number,
            title=chapter.title,
            content=chapter.content,
            summary=chapter.summary,
            status=chapter.status or "draft",
            word_count=chapter.word_count or 0,
            created_at=chapter.created_at.isoformat() if chapter.created_at else "",
            updated_at=chapter.updated_at.isoformat() if chapter.updated_at else "",
        )
    finally:
        session.close()


@router.delete("/{chapter_id}")
async def delete_chapter(story_id: str, chapter_id: str):
    """
    删除章节
    
    删除指定章节。
    """
    session = get_session(story_id)
    try:
        chapter = session.query(Chapter).filter(Chapter.id == chapter_id).first()
        
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        
        session.delete(chapter)
        session.commit()
        
        return {"message": "章节已删除", "id": chapter_id}
    finally:
        session.close()
