"""
故事管理模块 - Pydantic 数据模型 (Schemas)

本模块定义故事的请求/响应数据模型（DTO，Data Transfer Object），
用于 API 层的数据校验和序列化。

包含以下模型：
- StoryCreate:      创建故事时的请求体
- StoryUpdate:      更新故事时的请求体
- StoryResponse:     故事详情响应体
- StoryListResponse: 故事列表响应体
- StoryImportData:   导入故事时的请求体
- StoryExportResponse: 导出故事时的响应体
"""

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class StoryCreate(BaseModel):
    """
    创建故事请求的数据模型。

    Attributes:
        name: 故事名称（必填）
        description: 故事简介或背景说明（可选）
    """
    name: str
    description: Optional[str] = None


class StoryUpdate(BaseModel):
    """
    更新故事请求的数据模型。

    所有字段均为可选，只更新显式提供的字段（部分更新/PATCH 语义）。

    Attributes:
        name: 新的故事名称
        description: 新的故事简介
        status: 新的故事状态（如 active / deleted）
    """
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class StoryResponse(BaseModel):
    """
    故事详情的响应数据模型。

    包含故事元信息和实时统计信息（章节数、角色数、场景数）。

    Attributes:
        id: 故事唯一标识
        name: 故事名称
        description: 故事简介
        status: 故事状态（active / deleted）
        created_at: 创建时间
        updated_at: 最后更新时间
        chapter_count: 已撰写的章节数（默认 0）
        character_count: 已创建的角色数（默认 0）
        location_count: 已创建的场景数（默认 0）
    """
    id: str
    name: str
    description: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    chapter_count: Optional[int] = 0
    character_count: Optional[int] = 0
    location_count: Optional[int] = 0


class StoryListResponse(BaseModel):
    """
    故事列表的响应数据模型。

    Attributes:
        items: 故事响应对象列表
        total: 故事总数
    """
    items: List[StoryResponse]
    total: int


class StoryImportData(BaseModel):
    """
    故事导入请求的数据模型。

    包含故事基本信息以及所有关联实体数据的导入结构。

    Attributes:
        story: 故事基本信息
        feature_definitions: 特征定义列表
        relation_types: 关系类型列表
        characters: 角色数据列表
        locations: 场景数据列表
        items: 物品数据列表
        writing_rules: 写作规则列表
    """
    story: StoryCreate
    feature_definitions: Optional[List[dict]] = []
    relation_types: Optional[List[str]] = []
    characters: Optional[List[dict]] = []
    locations: Optional[List[dict]] = []
    items: Optional[List[dict]] = []
    writing_rules: Optional[List[dict]] = []


class StoryExportResponse(BaseModel):
    """
    故事导出响应的数据模型。

    包含故事及所有关联实体的完整数据快照。

    Attributes:
        story: 故事响应对象
        feature_definitions: 特征定义列表（dict 格式）
        characters: 角色列表（dict 格式）
        locations: 场景列表（dict 格式）
        items: 物品列表（dict 格式）
        writing_rules: 写作规则列表（dict 格式）
    """
    story: StoryResponse
    feature_definitions: List[dict]
    characters: List[dict]
    locations: List[dict]
    items: List[dict]
    writing_rules: List[dict]
