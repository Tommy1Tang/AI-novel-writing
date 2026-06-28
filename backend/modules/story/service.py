"""
故事管理模块 - 业务逻辑层 (Service Layer)
=========================================

本模块封装故事相关的业务逻辑，作为 API 路由层和数据访问层之间的中间层。

分层架构中的角色
=================
```
┌─────────────────────────────────────────────────────────┐
│                    API 路由层 (Routers)                   │
│  - HTTP 请求/响应处理                                    │
│  - 路径参数解析                                         │
│  - 状态码返回                                           │
├─────────────────────────────────────────────────────────┤
│          Service 层 (业务逻辑层) ← 本模块                │
│  - 调用 Repository 进行数据操作                          │
│  - 将 ORM 模型转为 Pydantic Schema                      │
│  - 处理业务异常（如故事不存在）                          │
│  - 组装复合数据（如统计信息）                            │
├─────────────────────────────────────────────────────────┤
│          Repository 层 (数据访问层)                      │
│  - SQLAlchemy ORM 查询                                  │
│  - 数据库会话管理                                       │
│  - CRUD 基础操作                                        │
├─────────────────────────────────────────────────────────┤
│                    SQLite 数据库                         │
└─────────────────────────────────────────────────────────┘
"""

from typing import List, Optional
from fastapi import HTTPException
from modules.story.repository import StoryRepository
from modules.story.schemas import StoryCreate, StoryUpdate, StoryResponse, StoryListResponse


class StoryService:
    """
    故事业务逻辑服务类。

    封装所有故事相关的业务操作，桥接 API 层和数据持久化层。
    每个方法对应一个完整的业务用例（Use Case），
    包含"验证 → 处理 → 响应"的完整流程。

    Service 层的核心职责：
    ------------------
    1. 编排：组合多个 Repository 调用来完成复杂业务
    2. 转换：将 ORM 对象转换为 API 响应 Schema
    3. 验证：执行跨实体的业务规则校验
    4. 异常：将 Repository 的 None 返回值转换为明确的业务异常

    Service 层不负责：
    -----------------
    1. HTTP 细节：不处理状态码、请求头、Cookie
    2. 数据访问：不直接操作数据库，委托给 Repository
    3. 请求校验：不校验字段格式，委托给 Pydantic Schema

    使用示例：
        service = StoryService()
        stories = service.get_all_stories()
        story = service.create_story(StoryCreate(name="修仙传"))
    """

    def __init__(self):
        """初始化服务，创建 Repository 实例"""
        self.repo = StoryRepository()

    def get_all_stories(self) -> StoryListResponse:
        """
        获取所有未删除的故事列表。

        业务流程：
        1. 调用 repo.get_all() 获取所有故事 ORM 对象
        2. 对每个故事，调用 repo.get_stats() 获取统计数据
        3. 将 ORM 对象 + 统计数据组装为 StoryResponse
        4. 将所有 StoryResponse 包装为 StoryListResponse

        为什么在 Service 层遍历加载统计信息？
        - 这是一个"性能 vs 简洁"的权衡
        - 当前方案（N+1 查询）：先查故事列表，再逐个查统计
        - 替代方案（JOIN 查询）：在 Repository 层用 LEFT JOIN 一次查出
        - 当前选择 N+1 是因为故事数量通常很少（<100），性能差别可以忽略
        - 如果未来故事数量大增，可以在 Repository 层添加批量查询方法

        Returns:
            StoryListResponse: 包含故事列表和总数的响应对象
        """
        stories = self.repo.get_all()
        story_responses = []

        for story in stories:
            # 为每个故事加载统计数据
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

        业务流程：
        1. 调用 repo.get_by_id() 查找故事
        2. 如果不存在，抛出 StoryNotFoundException
        3. 如果存在，加载统计数据后返回

        这里的异常处理是关键模式：
        - Repository 返回 None 表示"没找到"
        - Service 将 None 转化为异常
        - 异常被 FastAPI 的全局处理器捕获，转为 HTTP 404

        Args:
            story_id: 故事的唯一标识

        Returns:
            StoryResponse: 包含故事元数据和统计信息的响应对象

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        story = self.repo.get_by_id(story_id)
        if not story:
            raise HTTPException(status_code=404, detail=f"Story not found: {story_id}")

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

        业务流程：
        1. 从请求 Schema 中提取故事名称和描述
        2. 调用 repo.create() 创建故事（包含主数据库记录 + 故事独立数据库）
        3. 新故事的统计信息均为 0（因为数据库还是空的）

        为什么接受 StoryCreate 而不是平摊参数？
        - Type Safety：调用方传递正确的数据类型，IDE 有自动补全
        - 未来兼容：如果 StoryCreate 增加字段，Service 接口不变
        - 单一职责：Schema 负责定义输入格式，Service 负责业务逻辑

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

        支持部分更新（PATCH 语义）：
        - 只更新 StoryUpdate 中明确提供的字段
        - 未提供的字段（为 None）保持不变
        - 这是通过 repo.update() 中的 None 过滤逻辑实现的

        业务流程：
        1. 调用 repo.update() 尝试更新
        2. 如果返回 None（故事不存在），抛出异常
        3. 如果更新成功，重新加载统计数据返回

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
            raise HTTPException(status_code=404, detail=f"Story not found: {story_id}")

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

        业务流程：
        1. 调用 repo.delete() 尝试软删除
        2. 如果返回 False（故事不存在），抛出异常
        3. 返回 True 表示删除成功

        Args:
            story_id: 目标故事的 ID

        Returns:
            bool: 删除成功返回 True

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        success = self.repo.delete(story_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Story not found: {story_id}")
        return True

    def get_deleted_stories(self) -> list:
        """
        获取所有已软删除的故事列表。

        用于"回收站"功能。返回的是纯字典列表而不是 Pydantic 模型，
        因为已删除的故事数据结构比较简单，不需要完整的 Schema。

        Args:
            None

        Returns:
            list: 已删除的故事列表（字典格式）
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

        这是不可逆的操作，通常只应在用户明确确认"永久删除"后调用。
        接口设计上将其与软删除分开，防止误调用。

        Args:
            story_id: 目标故事的 ID

        Returns:
            bool: 删除成功返回 True

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        success = self.repo.physical_delete(story_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Story not found: {story_id}")
        return True

    def export_story(self, story_id: str) -> dict:
        """
        导出故事的完整数据。

        导出的数据包含所有关联实体，可用于备份或在另一个实例中恢复。
        格式与 import_story() 的输入兼容。

        Args:
            story_id: 目标故事的 ID

        Returns:
            dict: 包含故事所有实体数据的完整字典

        Raises:
            StoryNotFoundException: 故事不存在时抛出
        """
        data = self.repo.export_story(story_id)
        if not data:
            raise HTTPException(status_code=404, detail=f"Story not found: {story_id}")
        return data

    def import_story(self, data: dict) -> StoryResponse:
        """
        从导出的数据字典中导入完整故事。

        导入流程：
        1. 委托 repo.import_story() 完成实际导入
        2. repo.import_story 内部先创建故事，再导入所有关联实体
        3. 返回创建成功的故事信息

        注意：导入后的故事统计信息初始为 0，
        因为 repo.import_story 只恢复实体记录，不触发统计缓存更新。
        如果需要精确统计，前端可以调用 get_story 刷新。

        Args:
            data: 符合导出格式的完整故事数据字典

        Returns:
            StoryResponse: 导入后创建的故事信息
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
