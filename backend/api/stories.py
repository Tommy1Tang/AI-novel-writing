"""
故事管理 API

本模块提供故事的 CRUD 操作、导出和导入功能。
故事是系统的核心实体，每个故事拥有独立的数据库和向量索引。

API 端点：
- GET    /              获取所有故事列表
- GET    /{story_id}    获取故事详情
- POST   /              创建故事
- PUT    /{story_id}    更新故事
- DELETE /{story_id}    删除故事（包括数据库和向量索引）
- GET    /{story_id}/export  导出故事
- POST   /import        导入故事
"""

from fastapi import APIRouter, HTTPException
from typing import Optional

from modules.story.service import StoryService
from modules.story.schemas import StoryCreate, StoryUpdate, StoryResponse, StoryListResponse, StoryImportData

router = APIRouter()

# 故事服务实例
story_service = StoryService()


@router.get("/", response_model=StoryListResponse)
async def list_stories():
    """
    获取所有故事列表

    Returns:
        故事列表，包含每个故事的基本信息和统计（章节数、角色数、场景数）
    """
    return story_service.get_all_stories()


@router.get("/{story_id}", response_model=StoryResponse)
async def get_story(story_id: str):
    """
    获取故事详情

    Args:
        story_id: 故事 ID

    Returns:
        故事详细信息

    Raises:
        HTTPException 404: 故事不存在
    """
    try:
        return story_service.get_story(story_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/", response_model=StoryResponse)
async def create_story(data: StoryCreate):
    """
    创建故事

    创建故事时会自动：
    1. 在主数据库中创建故事记录
    2. 创建独立的故事数据库
    3. 初始化向量索引目录

    Args:
        data: 故事创建数据（name, description）

    Returns:
        创建的故事信息
    """
    return story_service.create_story(data)


@router.put("/{story_id}", response_model=StoryResponse)
async def update_story(story_id: str, data: StoryUpdate):
    """
    更新故事信息

    Args:
        story_id: 故事 ID
        data: 更新数据

    Returns:
        更新后的故事信息
    """
    try:
        return story_service.update_story(story_id, data)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{story_id}")
async def delete_story(story_id: str):
    """
    软删除故事

    将故事状态标记为 "deleted"，但保留数据文件。

    Args:
        story_id: 故事 ID

    Returns:
        {"success": true, "message": "Story deleted"}
    """
    try:
        story_service.delete_story(story_id)
        return {"success": True, "message": "Story deleted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/deleted")
async def get_deleted_stories():
    """
    获取所有已软删除的故事列表。

    Returns:
        已删除的故事列表
    """
    try:
        return story_service.get_deleted_stories()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{story_id}/physical")
async def physical_delete_story(story_id: str):
    """
    物理删除故事

    删除数据库记录和数据文件，此操作不可恢复。

    Args:
        story_id: 故事 ID

    Returns:
        {"success": true, "message": "Story physically deleted"}
    """
    try:
        story_service.physical_delete_story(story_id)
        return {"success": True, "message": "Story physically deleted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{story_id}/export")
async def export_story(story_id: str):
    """
    导出故事

    将故事的所有数据（章节、角色、场景、物品等）导出为 JSON 格式。

    Args:
        story_id: 故事 ID

    Returns:
        故事的完整数据（JSON 格式）
    """
    try:
        return story_service.export_story(story_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/import", response_model=StoryResponse)
async def import_story(data: StoryImportData):
    """
    导入故事

    从 JSON 数据导入故事，包括章节、角色、场景等所有数据。

    Args:
        data: 故事导入数据

    Returns:
        导入的故事信息
    """
    try:
        return story_service.import_story(data.dict())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
