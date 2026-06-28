"""
故事管理 API (Story Management API)

本模块提供故事的 CRUD 操作、导出和导入功能。
故事是系统的核心实体，每个故事拥有独立的 SQLite 数据库和 ChromaDB 向量索引。

关键概念：
- 每个故事有独立的 story.db（SQLite），数据完全隔离
- 每个故事有独立的 vectors/ 目录（ChromaDB），用于语义搜索
- 主数据库 main.db 仅存储故事列表和元信息

故事状态：
- active:   活跃状态，故事可正常使用
- deleted:  软删除状态，数据保留但不可访问

API 端点：
- GET    /                   获取所有故事列表
- GET    /deleted            获取已软删除的故事列表
- GET    /{story_id}         获取故事详情
- POST   /                   创建故事
- PUT    /{story_id}         更新故事
- DELETE /{story_id}         软删除故事
- DELETE /{story_id}/physical 物理删除故事（不可恢复）
- GET    /{story_id}/export  导出故事
- POST   /import             导入故事

注意：与其他 API 路由不同，本模块使用 StoryService（服务层）而非直接数据库操作。
这是因为故事涉及多个数据源（主数据库 + 独立数据库 + 向量索引）的协调操作。
"""

from fastapi import APIRouter, HTTPException
from typing import Optional

from modules.story.service import StoryService
from modules.story.schemas import StoryCreate, StoryUpdate, StoryResponse, StoryListResponse, StoryImportData

router = APIRouter()

# 故事服务实例：封装了多数据源协调逻辑
story_service = StoryService()


@router.get("/", response_model=StoryListResponse)
async def list_stories():
    """
    获取所有故事的列表。

    返回每个故事的基本信息和统计数据（章节数、角色数、场景数等）。
    仅返回 active 状态的故事（不包含已软删除的）。

    Returns:
        StoryListResponse: 故事列表响应，包含每个故事的概要信息和统计
    """
    # 委托 StoryService 获取列表
    return story_service.get_all_stories()


@router.get("/deleted")
async def get_deleted_stories():
    """
    获取所有已软删除的故事列表。

    用于「回收站」功能，允许用户查看和恢复已删除的故事。
    软删除仅标记状态，不删数据文件。

    Returns:
        list: 已软删除的故事列表

    Raises:
        HTTPException 500: 服务异常时抛出
    """
    try:
        return story_service.get_deleted_stories()
    except Exception as e:
        # 服务层异常统一转为 HTTPException 500
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{story_id}", response_model=StoryResponse)
async def get_story(story_id: str):
    """
    获取指定故事的详细信息。

    Args:
        story_id: 故事 ID（路径参数）

    Returns:
        StoryResponse: 故事详细信息，包括配置、统计等

    Raises:
        HTTPException 404: 故事不存在或被软删除
    """
    try:
        return story_service.get_story(story_id)
    except Exception as e:
        # 服务层异常统一转为 HTTPException 404
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/", response_model=StoryResponse)
async def create_story(data: StoryCreate):
    """
    创建新故事。

    创建故事时后台自动执行：
    1. 在主数据库（main.db）中创建故事记录
    2. 创建独立的故事数据库（stories/{story_id}/story.db）
    3. 初始化向量索引目录（stories/{story_id}/vectors/）

    Args:
        data: 故事创建数据（Pydantic 模型自动验证），
              包含 name（故事名称）和 description（故事简介）

    Returns:
        StoryResponse: 创建成功的故事信息
    """
    # 委托 StoryService 处理多数据源创建逻辑
    return story_service.create_story(data)


@router.put("/{story_id}", response_model=StoryResponse)
async def update_story(story_id: str, data: StoryUpdate):
    """
    更新故事信息。

    支持更新故事的名称、描述等基本信息。

    Args:
        story_id: 故事 ID（路径参数）
        data: 更新数据（Pydantic 模型）

    Returns:
        StoryResponse: 更新后的故事信息

    Raises:
        HTTPException 404: 故事不存在
    """
    try:
        return story_service.update_story(story_id, data)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{story_id}")
async def delete_story(story_id: str):
    """
    软删除故事。

    将故事状态标记为 "deleted"，但保留所有数据文件。
    用户可以在回收站中查看和恢复软删除的故事。

    Args:
        story_id: 故事 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Story deleted"}

    Raises:
        HTTPException 404: 故事不存在
    """
    try:
        story_service.delete_story(story_id)
        return {"success": True, "message": "Story deleted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{story_id}/physical")
async def physical_delete_story(story_id: str):
    """
    物理删除故事（不可恢复）。

    彻底删除故事的所有数据：
    1. 删除 story.db 数据库文件
    2. 删除 vectors/ 向量索引目录
    3. 从 main.db 中移除记录

    注意：此操作不可逆，数据将永久丢失。

    Args:
        story_id: 故事 ID（路径参数）

    Returns:
        dict: 删除确认信息

    Raises:
        HTTPException 404: 故事不存在
    """
    try:
        story_service.physical_delete_story(story_id)
        return {"success": True, "message": "Story physically deleted"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{story_id}/export")
async def export_story(story_id: str):
    """
    导出故事的完整数据。

    将故事的所有数据（章节、角色、场景、物品、伏笔、任务等）
    导出为 JSON 格式，用于备份或迁移。

    Args:
        story_id: 故事 ID（路径参数）

    Returns:
        dict: 故事的完整数据（JSON 格式）

    Raises:
        HTTPException 404: 故事不存在
    """
    try:
        return story_service.export_story(story_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/import", response_model=StoryResponse)
async def import_story(data: StoryImportData):
    """
    从 JSON 数据导入完整故事。

    包含章节、角色、场景、物品等所有数据。
    数据格式与 export 导出的格式兼容。

    Args:
        data: 故事导入数据（Pydantic 模型）

    Returns:
        StoryResponse: 导入成功的故事信息

    Raises:
        HTTPException 400: 导入数据格式错误或内容冲突
    """
    try:
        # data.dict() 将 Pydantic 模型转为普通字典
        return story_service.import_story(data.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
