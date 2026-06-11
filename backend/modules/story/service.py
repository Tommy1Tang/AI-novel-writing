# 故事管理模块 - 业务逻辑
from typing import List, Optional
from modules.story.repository import StoryRepository
from modules.story.schemas import StoryCreate, StoryUpdate, StoryResponse, StoryListResponse
from modules.common.exceptions import StoryNotFoundException


class StoryService:
    """故事业务逻辑"""
    
    def __init__(self):
        self.repo = StoryRepository()
    
    def get_all_stories(self) -> StoryListResponse:
        """获取所有故事"""
        stories = self.repo.get_all()
        story_responses = []
        
        for story in stories:
            stats = self.repo.get_stats(story.id)
            story_responses.append(StoryResponse(
                id=story.id,
                name=story.name,
                description=story.description,
                status=story.status,
                created_at=story.created_at,
                updated_at=story.updated_at,
                chapter_count=stats.get("chapter_count", 0),
                character_count=stats.get("character_count", 0),
                location_count=stats.get("location_count", 0)
            ))
        
        return StoryListResponse(
            items=story_responses,
            total=len(story_responses)
        )
    
    def get_story(self, story_id: str) -> StoryResponse:
        """获取故事详情"""
        story = self.repo.get_by_id(story_id)
        if not story:
            raise StoryNotFoundException(story_id)
        
        stats = self.repo.get_stats(story_id)
        
        return StoryResponse(
            id=story.id,
            name=story.name,
            description=story.description,
            status=story.status,
            created_at=story.created_at,
            updated_at=story.updated_at,
            chapter_count=stats.get("chapter_count", 0),
            character_count=stats.get("character_count", 0),
            location_count=stats.get("location_count", 0)
        )
    
    def create_story(self, data: StoryCreate) -> StoryResponse:
        """创建故事"""
        story = self.repo.create(
            name=data.name,
            description=data.description
        )
        
        return StoryResponse(
            id=story.id,
            name=story.name,
            description=story.description,
            status=story.status,
            created_at=story.created_at,
            updated_at=story.updated_at,
            chapter_count=0,
            character_count=0,
            location_count=0
        )
    
    def update_story(self, story_id: str, data: StoryUpdate) -> StoryResponse:
        """更新故事"""
        story = self.repo.update(
            story_id,
            name=data.name,
            description=data.description,
            status=data.status
        )
        
        if not story:
            raise StoryNotFoundException(story_id)
        
        stats = self.repo.get_stats(story_id)
        
        return StoryResponse(
            id=story.id,
            name=story.name,
            description=story.description,
            status=story.status,
            created_at=story.created_at,
            updated_at=story.updated_at,
            chapter_count=stats.get("chapter_count", 0),
            character_count=stats.get("character_count", 0),
            location_count=stats.get("location_count", 0)
        )
    
    def delete_story(self, story_id: str) -> bool:
        """删除故事"""
        success = self.repo.delete(story_id)
        if not success:
            raise StoryNotFoundException(story_id)
        return True
    
    def export_story(self, story_id: str) -> dict:
        """导出故事"""
        data = self.repo.export_story(story_id)
        if not data:
            raise StoryNotFoundException(story_id)
        return data
    
    def import_story(self, data: dict) -> StoryResponse:
        """导入故事"""
        story = self.repo.import_story(data)
        
        return StoryResponse(
            id=story.id,
            name=story.name,
            description=story.description,
            status=story.status,
            created_at=story.created_at,
            updated_at=story.updated_at,
            chapter_count=0,
            character_count=0,
            location_count=0
        )
