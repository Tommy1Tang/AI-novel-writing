"""
故事管理模块 - 数据访问层 (Repository Layer)

本模块负责故事数据的持久化操作，包括：
1. 主数据库管理（main.db：存储故事列表）
2. 故事 CRUD 操作
3. 故事统计信息查询
4. 故事导入导出（含特征定义、角色、场景、物品、写作规则）
5. 故事数据库的初始化

注意：主数据库和故事数据库是分离的。
- main.db：存放故事列表概要（名称、描述、状态）
- story_${id}.db：存放每个故事的具体内容数据
"""

import os
import json
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from modules.common.models import Story, Character, Location, Item, FeatureDefinition, WritingRule
from modules.common.database import get_session, init_story_db
from modules.common.utils import generate_id
from config import settings


class StoryRepository:
    """
    故事数据访问仓库类。

    封装所有故事数据持久化操作，通过两级数据库架构管理：
    - 主数据库（main.db）：存储所有故事的摘要列表
    - 故事独立数据库（story_{id}.db）：存储每个故事的详细内容

    使用示例：
        repo = StoryRepository()
        story = repo.create("修仙传", "一个山村少年的修仙之路")
        stats = repo.get_stats(story.id)
    """
    
    def __init__(self):
        """初始化 Repository，确定主数据库路径并确保目录存在"""
        # 主数据库（存储故事列表）路径
        self.main_db_path = os.path.join(settings.DATA_DIR, "main.db")
        os.makedirs(os.path.dirname(self.main_db_path), exist_ok=True)
    
    def _get_main_session(self) -> Session:
        """
        获取主数据库的 SQLAlchemy 会话。

        Returns:
            Session: 主数据库的 ORM 会话实例
        """
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        engine = create_engine(f"sqlite:///{self.main_db_path}")
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        return SessionLocal()
    
    def _init_main_db(self):
        """
        初始化主数据库表结构。

        如果 Story 表尚未创建，则自动创建。
        此方法在每次操作前调用，确保数据库表已存在。
        """
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        engine = create_engine(f"sqlite:///{self.main_db_path}")
        # 只创建 Story 表（主数据库只存储故事列表）
        Story.__table__.create(bind=engine, checkfirst=True)
    
    def get_all(self) -> List[Story]:
        """
        获取所有未删除的故事记录。

        Returns:
            List[Story]: 状态不为 "deleted" 的故事对象列表
        """
        self._init_main_db()
        session = self._get_main_session()
        try:
            # 筛选出未被软删除的故事
            return session.query(Story).filter(Story.status != "deleted").all()
        finally:
            session.close()
    
    def get_by_id(self, story_id: str) -> Optional[Story]:
        """
        根据故事 ID 获取故事记录。

        Args:
            story_id: 故事的唯一标识

        Returns:
            Optional[Story]: 找到则返回故事对象，未找到返回 None
        """
        self._init_main_db()
        session = self._get_main_session()
        try:
            return session.query(Story).filter(Story.id == story_id).first()
        finally:
            session.close()
    
    def create(self, name: str, description: str = None) -> Story:
        """
        创建一个新故事并初始化对应的故事数据库。

        步骤：
        1. 在主数据库中创建 Story 记录
        2. 调用 init_story_db() 创建该故事的独立 SQLite 数据库
        3. 返回创建完成的故事对象

        Args:
            name: 故事名称
            description: 故事简介（可选）

        Returns:
            Story: 创建成功的故事对象（已持久化并刷新）
        """
        self._init_main_db()
        session = self._get_main_session()
        try:
            # 创建故事记录，初始状态为 "active"
            story = Story(
                id=generate_id(),
                name=name,
                description=description,
                status="active"
            )
            session.add(story)
            session.commit()
            session.refresh(story)
            
            # 初始化该故事专用的 SQLite 数据库（创建所有数据表）
            init_story_db(story.id)
            
            return story
        finally:
            session.close()
    
    def update(self, story_id: str, **kwargs) -> Optional[Story]:
        """
        更新故事的信息字段（通用更新接口）。

        通过关键字参数动态更新，只更新值不为 None 且模型拥有的属性。
        支持更新 name、description、status 等字段。

        Args:
            story_id: 目标故事的 ID
            **kwargs: 要更新的字段键值对

        Returns:
            Optional[Story]: 更新成功返回 Story 对象，不存在返回 None
        """
        self._init_main_db()
        session = self._get_main_session()
        try:
            story = session.query(Story).filter(Story.id == story_id).first()
            if not story:
                return None
            
            # 动态设置属性：只设置值不为 None 且模型拥有的属性
            for key, value in kwargs.items():
                if value is not None and hasattr(story, key):
                    setattr(story, key, value)
            
            session.commit()
            session.refresh(story)
            return story
        finally:
            session.close()
    
    def delete(self, story_id: str) -> bool:
        """
        软删除故事（将状态标记为 "deleted"，保留数据文件）。

        Args:
            story_id: 目标故事的 ID

        Returns:
            bool: 删除成功返回 True，故事不存在返回 False
        """
        self._init_main_db()
        session = self._get_main_session()
        try:
            story = session.query(Story).filter(Story.id == story_id).first()
            if not story:
                return False
            
            # 软删除：仅标记状态，保留数据
            story.status = "deleted"
            session.commit()
            return True
        finally:
            session.close()
    
    def get_deleted_stories(self) -> List[Story]:
        """
        获取所有已软删除的故事列表。

        Returns:
            List[Story]: 状态为 "deleted" 的故事对象列表
        """
        self._init_main_db()
        session = self._get_main_session()
        try:
            return session.query(Story).filter(Story.status == "deleted").all()
        finally:
            session.close()
    
    def physical_delete(self, story_id: str) -> bool:
        """
        物理删除故事（删除数据库记录和数据文件）。

        Args:
            story_id: 目标故事的 ID

        Returns:
            bool: 删除成功返回 True，故事不存在返回 False
        """
        import shutil
        
        self._init_main_db()
        session = self._get_main_session()
        try:
            story = session.query(Story).filter(Story.id == story_id).first()
            if not story:
                return False
            
            # 删除数据库记录
            session.delete(story)
            session.commit()
            
            # 物理删除数据文件
            story_dir = os.path.join(settings.DATA_DIR, "stories", story_id)
            if os.path.exists(story_dir):
                shutil.rmtree(story_dir)
            
            return True
        finally:
            session.close()
    
    def get_stats(self, story_id: str) -> dict:
        """
        获取故事的统计数据（章节数、角色数、场景数、物品数）。

        通过查询故事专属数据库中的各表记录数来统计。

        Args:
            story_id: 目标故事的 ID

        Returns:
            dict: 包含 chapter_count, character_count,
                  location_count, item_count 的字典
        """
        session = get_session(story_id)
        try:
            # 统计各实体表的总记录数
            chapter_count = session.query(func.count(Chapter.id)).scalar()
            character_count = session.query(func.count(Character.id)).scalar()
            location_count = session.query(func.count(Location.id)).scalar()
            item_count = session.query(func.count(Item.id)).scalar()
            
            return {
                "chapter_count": chapter_count,
                "character_count": character_count,
                "location_count": location_count,
                "item_count": item_count
            }
        finally:
            session.close()
    
    def export_story(self, story_id: str) -> dict:
        """
        导出故事的完整数据（含特征定义、角色、场景、物品、写作规则）。

        导出的数据为结构化字典，可用于在其他实例中导入恢复。
        返回格式与 import_story 的输入格式一致。

        Args:
            story_id: 目标故事的 ID

        Returns:
            dict: 包含所有实体数据的完整故事字典，故事不存在返回 None
        """
        story = self.get_by_id(story_id)
        if not story:
            return None
        
        session = get_session(story_id)
        try:
            # 获取所有实体数据
            feature_definitions = session.query(FeatureDefinition).all()
            characters = session.query(Character).all()
            locations = session.query(Location).all()
            items = session.query(Item).all()
            writing_rules = session.query(WritingRule).all()
            
            # 组装导出数据：将 ORM 对象序列化为 dict
            return {
                "story": {
                    "id": story.id,
                    "name": story.name,
                    "description": story.description
                },
                "feature_definitions": [
                    {
                        "id": fd.id,
                        "name": fd.name,
                        "definition_type": fd.definition_type,
                        "parent_id": fd.parent_id,
                        "description": fd.description,
                        # JSON 字段反序列化
                        "applies_to": json.loads(fd.applies_to) if fd.applies_to else [],
                        "data_type": fd.data_type,
                        "config": json.loads(fd.config) if fd.config else None
                    }
                    for fd in feature_definitions
                ],
                "characters": [
                    {
                        "id": c.id,
                        "name": c.name,
                        "type": c.type,
                        "description": c.description
                    }
                    for c in characters
                ],
                "locations": [
                    {
                        "id": l.id,
                        "name": l.name,
                        "parent_id": l.parent_id,
                        "description": l.description,
                        "type": l.type
                    }
                    for l in locations
                ],
                "items": [
                    {
                        "id": i.id,
                        "name": i.name,
                        "description": i.description,
                        "type": i.type
                    }
                    for i in items
                ],
                "writing_rules": [
                    {
                        "id": wr.id,
                        "category": wr.category,
                        "name": wr.name,
                        "content": wr.content
                    }
                    for wr in writing_rules
                ]
            }
        finally:
            session.close()
    
    def import_story(self, data: dict) -> Story:
        """
        从导出的数据字典中导入完整故事。

        导入流程：
        1. 先调用 create() 创建故事基本信息
        2. 再逐类导入特征定义、角色、场景、物品、写作规则

        Args:
            data: 符合导出格式的完整故事数据字典

        Returns:
            Story: 导入完成后创建的故事对象

        Raises:
            Exception: 导入过程中任何异常会触发事务回滚
        """
        # 第一步：创建故事基础记录
        story_data = data.get("story", {})
        story = self.create(
            name=story_data.get("name", "导入的故事"),
            description=story_data.get("description")
        )
        
        # 第二步：导入实体数据
        session = get_session(story.id)
        try:
            # 导入特征定义
            for fd_data in data.get("feature_definitions", []):
                fd = FeatureDefinition(
                    id=fd_data.get("id", generate_id()),
                    story_id=story.id,
                    name=fd_data.get("name"),
                    definition_type=fd_data.get("definition_type", "feature"),
                    parent_id=fd_data.get("parent_id"),
                    description=fd_data.get("description"),
                    applies_to=json.dumps(fd_data.get("applies_to", []), ensure_ascii=False),
                    data_type=fd_data.get("data_type"),
                    config=json.dumps(fd_data.get("config"), ensure_ascii=False) if fd_data.get("config") else None
                )
                session.add(fd)
            
            # 导入角色
            for char_data in data.get("characters", []):
                char = Character(
                    id=char_data.get("id", generate_id()),
                    story_id=story.id,
                    name=char_data.get("name"),
                    type=char_data.get("type", "npc"),
                    description=char_data.get("description")
                )
                session.add(char)
            
            # 导入场景
            for loc_data in data.get("locations", []):
                loc = Location(
                    id=loc_data.get("id", generate_id()),
                    story_id=story.id,
                    name=loc_data.get("name"),
                    parent_id=loc_data.get("parent_id"),
                    description=loc_data.get("description"),
                    type=loc_data.get("type")
                )
                session.add(loc)
            
            # 导入物品
            for item_data in data.get("items", []):
                item = Item(
                    id=item_data.get("id", generate_id()),
                    story_id=story.id,
                    name=item_data.get("name"),
                    description=item_data.get("description"),
                    type=item_data.get("type")
                )
                session.add(item)
            
            # 导入写作规则
            for rule_data in data.get("writing_rules", []):
                rule = WritingRule(
                    id=rule_data.get("id", generate_id()),
                    story_id=story.id,
                    category=rule_data.get("category", "general"),
                    name=rule_data.get("name"),
                    content=rule_data.get("content", "")
                )
                session.add(rule)
            
            # 提交事务
            session.commit()
            return story
        except Exception as e:
            # 任何异常回滚全部导入操作
            session.rollback()
            raise e
        finally:
            session.close()


# 底部导入 Chapter 模型（避免顶部的循环引用问题）
# StoryRepository.get_stats() 需要引用 Chapter 模型，
# 但 Chapter 可能又引用本模块中的其他内容，故延迟导入。
from modules.common.models import Chapter
