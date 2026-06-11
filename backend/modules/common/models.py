# 公共模块 - 数据模型
from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from modules.common.database import Base


class Story(Base):
    """故事表"""
    __tablename__ = "stories"
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    status = Column(String, default="active")  # active, archived, deleted
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Chapter(Base):
    """章节表"""
    __tablename__ = "chapters"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    chapter_number = Column(Integer, nullable=False)
    title = Column(String)
    content = Column(Text)
    summary = Column(Text)
    outline = Column(Text)
    status = Column(String, default="draft")  # draft, saved, published
    word_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Character(Base):
    """角色表"""
    __tablename__ = "characters"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)  # protagonist, npc
    description = Column(Text)
    system_prompt = Column(Text)
    status = Column(String, default="active")  # active, inactive, departed, dead
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Location(Base):
    """场景表"""
    __tablename__ = "locations"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    parent_id = Column(String)
    description = Column(Text)
    type = Column(String)
    open_hours = Column(Text)  # JSON
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Item(Base):
    """物品表"""
    __tablename__ = "items"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    type = Column(String)
    holder_id = Column(String)
    holder_type = Column(String)  # character, location
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class FeatureDefinition(Base):
    """特征定义表"""
    __tablename__ = "feature_definitions"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    definition_type = Column(String, nullable=False)  # group, feature
    parent_id = Column(String)
    name = Column(String, nullable=False)
    description = Column(Text)
    applies_to = Column(Text)  # JSON: ["character", "item", "location", "all"]
    data_type = Column(String)  # text, number, boolean, enum, list
    config = Column(Text)  # JSON
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class EntityFeature(Base):
    """实体特征值表"""
    __tablename__ = "entity_features"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    entity_type = Column(String, nullable=False)  # character, item, location
    entity_id = Column(String, nullable=False)
    feature_path = Column(String, nullable=False)
    feature_value = Column(Text)  # JSON
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class CharacterRelationship(Base):
    """角色关系表"""
    __tablename__ = "character_relationships"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    character_id_1 = Column(String, nullable=False)
    character_id_2 = Column(String, nullable=False)
    relationship_type = Column(String, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class CharacterMemory(Base):
    """角色记忆表"""
    __tablename__ = "character_memories"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    character_id = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(Text)  # JSON
    importance = Column(Integer, default=5)
    status = Column(String, default="active")  # active, faded, forgotten
    created_chapter = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class WritingRule(Base):
    """写作规则表"""
    __tablename__ = "writing_rules"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    category = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    content = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Foreshadow(Base):
    """伏笔表"""
    __tablename__ = "foreshadows"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    chapter_created = Column(Integer)
    content = Column(Text, nullable=False)
    status = Column(String, default="pending")  # pending, ready, activated
    activation_conditions = Column(Text)  # JSON
    activation_chapter = Column(Integer)
    related_characters = Column(Text)  # JSON
    related_locations = Column(Text)  # JSON
    result_quest_id = Column(String)
    result_event_id = Column(String)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Quest(Base):
    """任务表"""
    __tablename__ = "quests"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    type = Column(String)
    status = Column(String, default="locked")  # locked, ready, active, completed, failed
    prerequisite_quests = Column(Text)  # JSON
    prerequisite_events = Column(Text)  # JSON
    start_time = Column(Text)
    deadline = Column(Text)
    related_location_id = Column(String)
    related_characters = Column(Text)  # JSON
    rewards = Column(Text)  # JSON
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Event(Base):
    """事件表"""
    __tablename__ = "events"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    type = Column(String)
    status = Column(String, default="pending")  # pending, active, resolved, abandoned
    trigger_time = Column(Text)
    trigger_location_id = Column(String)
    trigger_conditions = Column(Text)  # JSON
    visibility = Column(String, default="public")  # public, restricted
    related_characters = Column(Text)  # JSON
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class LocationConnection(Base):
    """场景连通性表"""
    __tablename__ = "location_connections"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    from_location_id = Column(String, nullable=False)
    to_location_id = Column(String, nullable=False)
    travel_time = Column(Integer, default=1)
    conditions = Column(Text)  # JSON
    bidirectional = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
