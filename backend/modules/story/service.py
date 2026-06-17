"""
故事管理模块 - 业务逻辑层 (Service Layer)

本模块封装故事相关的业务逻辑，作为 API 路由层和数据访问层之间的中间层。
Service 层负责：
1. 调用 Repository 层进行数据操作
2. 将 ORM 模型转换为 Pydantic 响应 Schema
3. 处理业务异常（如故事不存在）
4. 组装统计信息（章节数、角色数等）
"""

from typing import List, Optional
from modules.story.repository import StoryRepository
from modules.story.schemas import StoryCreate, StoryUpdate, StoryResponse, StoryListResponse
from modules.common.exceptions import StoryNotFoundException


class StoryService:
    """
    故事业务逻辑服务类。

    封装所有故事相关的业务操作，桥接 API 层和数据持久化层。
    每个方法对应一个完整的业务用例，包含验证→处理→响应的完整流程。

    使用示例：
        service = StoryService()
        stories = service.get_all_stories()
        story = service.create_story(StoryCreate(name="修仙传"))
    """
    
    def __init__(self):
        """初始化服务，创建 Repository 实例用于数据访问"""
        self.repo = StoryRepository()
    
    def get_all_stories(self) -> StoryListResponse:
        """
        获取所有未删除的故事列表。

        遍历每个故事并附加统计信息（章节数、角色数、场景数），
        返回包含完整元数据的列表响应。

        Returns:
            StoryListResponse: 包含故事列表和总数的响应对象
        """
        stories = self.repo.get_all()
        story_responses = []
        
        # 为每个故事加载统计数据（章节数、角色数、场景数）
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
        """
        获取指定故事的详细信息。

        Args:
            story_id: 故事的唯一标识

        Returns:
            StoryResponse: 包含故事元数据和统计信息的响应对象

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        story = self.repo.get_by_id(story_id)
        if not story:
            raise StoryNotFoundException(story_id)
        
        # 加载统计信息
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
        """
        创建一个新的故事。

        通过 Repository 创建故事记录并初始化对应的故事数据库。
        新创建的故事统计信息均为 0。

        Args:
            data: StoryCreate Schema，包含 name 和可选 description

        Returns:
            StoryResponse: 创建成功的故事信息，统计信息初始为 0
        """
        story = self.repo.create(
            name=data.name,
            description=data.description
        )
        
        # 新故事的各实体计数初始为 0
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
        """
        更新故事的信息字段。

        支持更新故事名称、描述和状态。不更新的字段保持不变。

        Args:
            story_id: 目标故事的 ID
            data: StoryUpdate Schema，包含可选的 name、description、status

        Returns:
            StoryResponse: 更新后的故事信息（含最新统计数据）

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        story = self.repo.update(
            story_id,
            name=data.name,
            description=data.description,
            status=data.status
        )
        
        if not story:
            raise StoryNotFoundException(story_id)
        
        # 更新后重新加载统计数据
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
        """
        软删除指定故事（标记为 deleted 状态）。

        Args:
            story_id: 目标故事的 ID

        Returns:
            bool: 删除成功返回 True

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        success = self.repo.delete(story_id)
        if not success:
            raise StoryNotFoundException(story_id)
        return True
    
    def get_deleted_stories(self) -> list:
        """
        获取所有已软删除的故事列表。

        Returns:
            list: 已删除的故事列表
        """
        stories = self.repo.get_deleted_stories()
        return [
            {
                "id": story.id,
                "name": story.name,
                "description": story.description,
                "status": story.status,
                "created_at": str(story.created_at) if story.created_at else None,
                "updated_at": str(story.updated_at) if story.updated_at else None,
            }
            for story in stories
        ]
    
    def physical_delete_story(self, story_id: str) -> bool:
        """
        物理删除故事（删除数据库记录和数据文件）。

        Args:
            story_id: 目标故事的 ID

        Returns:
            bool: 删除成功返回 True

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        success = self.repo.physical_delete(story_id)
        if not success:
            raise StoryNotFoundException(story_id)
        return True
    
    def export_story(self, story_id: str) -> dict:
        """
        导出故事的完整数据（含特征定义、角色、场景、物品、写作规则）。

        导出数据可用于在其他实例中导入恢复。

        Args:
            story_id: 目标故事的 ID

        Returns:
            dict: 包含故事所有实体数据的完整字典

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        data = self.repo.export_story(story_id)
        if not data:
            raise StoryNotFoundException(story_id)
        return data
    
    def import_story(self, data: dict) -> StoryResponse:
        """
        从导出的数据字典中导入完整故事。

        先创建故事，再导入特征定义、角色、场景、物品和写作规则。

        Args:
            data: 符合导出格式的完整故事数据字典

        Returns:
            StoryResponse: 导入后创建的故事信息（统计信息初始为 0）
        """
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
