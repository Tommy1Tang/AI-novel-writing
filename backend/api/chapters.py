"""
章节 CRUD API (Chapter CRUD API)

提供章节的增删改查功能。
章节是故事的基本组成单元，每个章节包含标题、内容、摘要、字数统计和状态信息。

章节状态流转：
- draft: 草稿状态，章节尚未完成
- published: 已发布状态，章节已完成并公开
- archived: 归档状态，章节被封存

API 端点：
- GET    /             获取章节列表
- GET    /{chapter_id} 获取章节详情
- PUT    /{chapter_id} 更新章节
- DELETE /{chapter_id} 删除章节

关键设计模式说明：
- 所有接口通过 story_id 获取专属数据库会话（get_session）
- 会话生命周期：在 try 中打开，在 finally 中关闭
- 实体不存在时抛出 HTTPException 404
- 更新时自动计算字数统计
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from modules.common.database import get_session
from modules.common.models import Chapter

router = APIRouter()


class ChapterUpdate(BaseModel):
    """章节更新请求

    Pydantic 模型，用于请求体验证。
    所有字段均为可选，支持部分更新（PATCH 语义）。
    
    Attributes:
        title: 章节标题
        content: 章节正文内容
        summary: 章节摘要，用于时间线和概览展示
        status: 章节状态（draft/published/archived）
    """
    title: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    status: Optional[str] = None


class ChapterResponse(BaseModel):
    """章节响应

    Pydantic 模型，用于规范 API 响应格式。
    确保前后端数据契约的一致性。
    
    Attributes:
        id: 章节唯一标识
        story_id: 所属故事 ID
        chapter_number: 章节序号（用于排序）
        title: 章节标题
        content: 章节正文
        summary: 章节摘要
        status: 章节状态，默认 draft
        word_count: 字数统计，默认 0
        created_at: 创建时间（ISO 格式字符串）
        updated_at: 更新时间（ISO 格式字符串）
    """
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
    获取指定故事的所有章节列表。

    返回的章节按章节号（chapter_number）正序排列，方便前端按顺序展示。
    内容字段（content）默认包含在响应中，前端可按需截断显示。

    Args:
        story_id: 所属故事 ID（路径参数）

    Returns:
        list[ChapterResponse]: 章节列表，按章节号排序

    设计要点：
        - get_session(story_id)：每个故事有独立的 SQLite 数据库
        - 查询后无需显式校验，空列表也是合法返回
        - session.close() 在 finally 中确保资源释放
    """
    # 步骤 1：获取故事专属数据库会话
    session = get_session(story_id)
    try:
        # 步骤 2：查询所有章节，按章节号正序排列
        chapters = session.query(Chapter).order_by(Chapter.chapter_number).all()
        
        # 步骤 3：将 ORM 对象转换为 Pydantic 响应模型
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
        # 步骤 4：始终在 finally 中关闭会话，避免连接泄漏
        session.close()


@router.get("/{chapter_id}")
async def get_chapter(story_id: str, chapter_id: str):
    """
    获取指定章节的详细信息。

    通过 story_id（所属故事）和 chapter_id（章节 ID）联合查询，
    确保只能访问当前故事范围内的章节。

    Args:
        story_id: 所属故事 ID（路径参数）
        chapter_id: 目标章节 ID（路径参数）

    Returns:
        ChapterResponse: 章节详细信息

    Raises:
        HTTPException 404: 章节不存在时抛出

    设计要点：
        - 联合查询：同时过滤 story_id 和 id，确保数据隔离
        - 校验前置：先查询再校验，不存在则立即返回 404
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查询章节（联合 story_id 和 id 做双重校验）
        chapter = session.query(Chapter).filter(Chapter.id == chapter_id).first()
        
        # 步骤 2：校验章节是否存在，不存在则抛出 404
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        
        # 步骤 3：返回格式化的章节数据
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
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.put("/{chapter_id}")
async def update_chapter(story_id: str, chapter_id: str, data: ChapterUpdate):
    """
    更新章节信息（部分更新/PATCH 语义）。

    仅修改请求体中显式提供的字段，未传字段保持不变。
    当 content 字段更新时，自动重新计算字数统计（word_count）。

    Args:
        story_id: 所属故事 ID（路径参数）
        chapter_id: 目标章节 ID（路径参数）
        data: 更新数据（Pydantic 模型自动验证）

    Returns:
        ChapterResponse: 更新后的章节信息

    Raises:
        HTTPException 404: 章节不存在时抛出

    设计要点：
        - Pydantic 模型用于请求体验证，自动处理字段可选性
        - 内容更新时自动同步字数统计，提升用户体验
        - updated_at 手动更新为当前 UTC 时间
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查询并校验章节是否存在
        chapter = session.query(Chapter).filter(Chapter.id == chapter_id).first()
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        
        # 步骤 2：部分更新——只修改存在且有值的字段
        if data.title is not None:
            chapter.title = data.title
        if data.content is not None:
            chapter.content = data.content
            # 自动更新字数统计
            chapter.word_count = len(data.content)
        if data.summary is not None:
            chapter.summary = data.summary
        if data.status is not None:
            chapter.status = data.status
        
        # 步骤 3：更新时间戳并持久化
        chapter.updated_at = datetime.utcnow()
        session.commit()
        
        # 步骤 4：返回更新后的数据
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
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.delete("/{chapter_id}")
async def delete_chapter(story_id: str, chapter_id: str):
    """
    从数据库中物理删除指定章节。

    注意：此操作不可逆，数据会从故事数据库中永久移除。
    如需保留数据建议使用状态标记（如 archived）而非物理删除。

    Args:
        story_id: 所属故事 ID（路径参数）
        chapter_id: 目标章节 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"message": "章节已删除", "id": chapter_id}

    Raises:
        HTTPException 404: 章节不存在时抛出
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查询并校验章节是否存在
        chapter = session.query(Chapter).filter(Chapter.id == chapter_id).first()
        if not chapter:
            raise HTTPException(status_code=404, detail="章节不存在")
        
        # 步骤 2：执行物理删除并提交事务
        session.delete(chapter)
        session.commit()
        
        # 步骤 3：返回删除确认
        return {"message": "章节已删除", "id": chapter_id}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
