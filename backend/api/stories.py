# 故事管理 API
from fastapi import APIRouter, HTTPException
from typing import Optional

from modules.story.service import StoryService
from modules.story.schemas import StoryCreate, StoryUpdate, StoryResponse, StoryListResponse, StoryImportData

router = APIRouter()
story_service = StoryService()


@router.get("/", response_model=StoryListResponse)
async def list_stories():
    """获取所有故事"""
    return story_service.get_all_stories()


@router.get("/{story_id}", response_model=StoryResponse)
async def get_story(story_id: str):
    """获取故事详情"""
    try:
        return story_service.get_story(story_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/", response_model=StoryResponse)
async def create_story(data: StoryCreate):
    """创建故事"""
    return story_service.create_story(data)


@router.put("/{story_id}", response_model=StoryResponse)
async def update_story(story_id: str, data: StoryUpdate):
    """更新故事"""
    try:
        return story_service.update_story(story_id, data)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{story_id}")
async def delete_story(story_id: str):
    """删除故事"""
    try:
        story_service.delete_story(story_id)
        return {"success": True, "message": "Story deleted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{story_id}/export")
async def export_story(story_id: str):
    """导出故事"""
    try:
        return story_service.export_story(story_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/import", response_model=StoryResponse)
async def import_story(data: StoryImportData):
    """导入故事"""
    try:
        return story_service.import_story(data.dict())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
