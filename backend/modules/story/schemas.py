# 故事管理模块 - 数据模型
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class StoryCreate(BaseModel):
    """创建故事请求"""
    name: str
    description: Optional[str] = None


class StoryUpdate(BaseModel):
    """更新故事请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class StoryResponse(BaseModel):
    """故事响应"""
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
    """故事列表响应"""
    items: List[StoryResponse]
    total: int


class StoryImportData(BaseModel):
    """故事导入数据"""
    story: StoryCreate
    feature_definitions: Optional[List[dict]] = []
    relation_types: Optional[List[str]] = []
    characters: Optional[List[dict]] = []
    locations: Optional[List[dict]] = []
    items: Optional[List[dict]] = []
    writing_rules: Optional[List[dict]] = []


class StoryExportResponse(BaseModel):
    """故事导出响应"""
    story: StoryResponse
    feature_definitions: List[dict]
    characters: List[dict]
    locations: List[dict]
    items: List[dict]
    writing_rules: List[dict]
