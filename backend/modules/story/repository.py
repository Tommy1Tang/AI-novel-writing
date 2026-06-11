# 故事管理模块 - 数据访问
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
    """故事数据访问"""
    
    def __init__(self):
        # 主数据库（存储故事列表）
        self.main_db_path = os.path.join(settings.DATA_DIR, "main.db")
        os.makedirs(os.path.dirname(self.main_db_path), exist_ok=True)
    
    def _get_main_session(self) -> Session:
        """获取主数据库会话"""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        engine = create_engine(f"sqlite:///{self.main_db_path}")
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        return SessionLocal()
    
    def _init_main_db(self):
        """初始化主数据库"""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        engine = create_engine(f"sqlite:///{self.main_db_path}")
        # 只创建 Story 表
        Story.__table__.create(bind=engine, checkfirst=True)
    
    def get_all(self) -> List[Story]:
        """获取所有故事"""
        self._init_main_db()
        session = self._get_main_session()
        try:
            return session.query(Story).filter(Story.status != "deleted").all()
        finally:
            session.close()
    
    def get_by_id(self, story_id: str) -> Optional[Story]:
        """根据 ID 获取故事"""
        self._init_main_db()
        session = self._get_main_session()
        try:
            return session.query(Story).filter(Story.id == story_id).first()
        finally:
            session.close()
    
    def create(self, name: str, description: str = None) -> Story:
        """创建故事"""
        self._init_main_db()
        session = self._get_main_session()
        try:
            story = Story(
                id=generate_id(),
                name=name,
                description=description,
                status="active"
            )
            session.add(story)
            session.commit()
            session.refresh(story)
            
            # 初始化故事数据库
            init_story_db(story.id)
            
            return story
        finally:
            session.close()
    
    def update(self, story_id: str, **kwargs) -> Optional[Story]:
        """更新故事"""
        self._init_main_db()
        session = self._get_main_session()
        try:
            story = session.query(Story).filter(Story.id == story_id).first()
            if not story:
                return None
            
            for key, value in kwargs.items():
                if value is not None and hasattr(story, key):
                    setattr(story, key, value)
            
            session.commit()
            session.refresh(story)
            return story
        finally:
            session.close()
    
    def delete(self, story_id: str) -> bool:
        """删除故事（软删除）"""
        self._init_main_db()
        session = self._get_main_session()
        try:
            story = session.query(Story).filter(Story.id == story_id).first()
            if not story:
                return False
            
            story.status = "deleted"
            session.commit()
            return True
        finally:
            session.close()
    
    def get_stats(self, story_id: str) -> dict:
        """获取故事统计信息"""
        session = get_session(story_id)
        try:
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
        """导出故事数据"""
        story = self.get_by_id(story_id)
        if not story:
            return None
        
        session = get_session(story_id)
        try:
            # 获取所有数据
            feature_definitions = session.query(FeatureDefinition).all()
            characters = session.query(Character).all()
            locations = session.query(Location).all()
            items = session.query(Item).all()
            writing_rules = session.query(WritingRule).all()
            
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
        """导入故事数据"""
        # 创建故事
        story_data = data.get("story", {})
        story = self.create(
            name=story_data.get("name", "导入的故事"),
            description=story_data.get("description")
        )
        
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
            
            session.commit()
            return story
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()


# 导入 Chapter 模型（避免循环引用）
from modules.common.models import Chapter
