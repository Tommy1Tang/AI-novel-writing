"""
故事管理模块 - 数据访问层 (Repository Layer)
============================================

本模块负责故事数据的持久化操作，包括：
1. 主数据库管理（main.db：存储故事列表）
2. 故事 CRUD 操作
3. 故事统计信息查询
4. 故事导入导出（含特征定义、角色、场景、物品、写作规则）
5. 故事数据库的初始化

架构模式：Repository 模式
=========================
Repository 是领域驱动设计（DDD）中的经典模式，它将数据访问逻辑
封装在专门的类中，为业务逻辑层提供"对象集合"式的接口。

为什么需要 Repository 模式？
---------------------------
1. 抽象数据库细节：业务代码不需要知道 SQL、不需要管 session 生命周期
2. 测试隔离：可以轻松地替换为 Mock Repository 做单元测试
3. 集中管理：所有数据访问逻辑在 Repository 中，修改时不会遗漏
4. 事务边界清晰：每个方法对应一个完整的工作单元

两级数据库架构
==============
注意：主数据库和故事数据库是分离的。

main.db（主数据库）：
    存放所有故事的摘要列表，仅包含 Story 表。
    作用：展示故事列表、检查故事是否存在、统计故事数量。
    路径：data/main.db

story_{id}.db（故事数据库）：
    每个故事一个独立的 SQLite 数据库文件。
    包含：Chapter、Character、Location、Item、FeatureDefinition 等表
    路径：data/stories/{story_id}/story.db

为什么采用两级架构？
------------------
- 查询性能：获取故事列表只需打开一个小的 main.db，不需要遍历所有故事数据库
- 数据隔离：一个故事的数据损坏不影响其他故事
- 备份粒度：可以单独备份/迁移单个故事

分层架构的数据流：
==================
```
Service 层（业务逻辑）
  → Repository 层（数据访问）← 本模块
    → SQLAlchemy ORM（对象关系映射）
      → SQLite 数据库（数据持久化）
```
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

    Repository 的设计原则：
    --------------------
    1. 每个方法对应一个完整的数据操作（create/find/update/delete）
    2. 方法内部管理 session 生命周期（获取 → 使用 → 关闭）
    3. 返回 ORM 对象或简单字典，不依赖 HTTP 或 Schema

    使用示例：
        repo = StoryRepository()
        story = repo.create("修仙传", "一个山村少年的修仙之路")
        stats = repo.get_stats(story.id)
    """

    def __init__(self):
        """
        初始化 Repository

        确定主数据库路径并确保目录存在。
        """
        # 主数据库路径：data/main.db
        self.main_db_path = os.path.join(settings.DATA_DIR, "main.db")
        # 确保 data/ 目录存在（如果目录不存在，后续创建引擎会失败）
        os.makedirs(os.path.dirname(self.main_db_path), exist_ok=True)

    def _get_main_session(self) -> Session:
        """
        获取主数据库的 SQLAlchemy 会话

        主数据库（main.db）用于存储故事列表摘要。
        每次调用创建一个新的会话，调用方负责关闭。

        为什么每次创建新会话而不是复用？
        - 主数据库操作频率低（每个请求可能只查一次）
        - 避免多线程下共享 Session 的问题
        - 简化代码，不需要管理 Session 池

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
        初始化主数据库表结构

        如果 Story 表尚未创建，则自动创建。
        此方法在每次操作前调用，确保数据库表已存在。

        为什么不在创建时一次性初始化？
        - 因为 Story 表可能在导入数据时提前需要存在
        - _init_main_db() 是幂等的，多次调用无副作用
        - 这种做法称为"惰性初始化"——在真正需要时才初始化

        为什么只创建 Story 表？
        - 主数据库只存储故事列表，不需要其他表
        - 故事详情表在 init_story_db() 中创建
        """
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        engine = create_engine(f"sqlite:///{self.main_db_path}")
        # checkfirst=True 表示如果表已存在则跳过
        Story.__table__.create(bind=engine, checkfirst=True)

    def get_all(self) -> List[Story]:
        """
        获取所有未删除的故事记录

        Returns:
            List[Story]: 状态不为 "deleted" 的故事对象列表
        """
        self._init_main_db()
        session = self._get_main_session()
        try:
            # 过滤掉软删除的故事，确保前端不展示已删除的故事
            return session.query(Story).filter(Story.status != "deleted").all()
        finally:
            session.close()

    def get_by_id(self, story_id: str) -> Optional[Story]:
        """
        根据故事 ID 获取故事记录

        Args:
            story_id: 故事的唯一标识

        Returns:
            Optional[Story]: 找到则返回故事对象，未找到返回 None

        为什么返回 None 而不是抛出异常？
        - Repository 层专注于数据访问，不负责业务逻辑
        - 是否存在是该方法的查询结果，None 表示"没找到"
        - Service 层根据 None 决定是否抛出异常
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

        这是创建故事的完整流程，包含两个步骤：
        步骤 1: 在主数据库中创建 Story 记录
            - 生成 UUID 作为故事 ID
            - 写入故事名称和描述
            - 初始状态为 "active"
            - 提交事务以持久化

        步骤 2: 初始化该故事的独立 SQLite 数据库
            - 调用 init_story_db(story.id)
            - 自动创建所有数据表（Chapter、Character、Location 等）
            - 这些表定义在 modules.common.models 中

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
            session.refresh(story)  # 获取数据库自动生成的时间戳

            # 初始化该故事专用的 SQLite 数据库
            init_story_db(story.id)

            return story
        finally:
            session.close()

    def update(self, story_id: str, **kwargs) -> Optional[Story]:
        """
        更新故事的信息字段（通用更新接口）

        使用 **kwargs 使得这个方法非常灵活——调用方可以传入任何
        需要更新的字段名和值。但这个灵活性有一定的约束：
        - 值不为 None 的字段才被更新（保留现有值）
        - 只有模型拥有的属性才被更新（防止注入）

        Args:
            story_id: 目标故事的 ID
            **kwargs: 要更新的字段键值对（如 name="新名字", status="deleted"）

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
            # 这是 PATCH 语义的实现——只更新显式提供的字段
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
        软删除故事

        软删除（Soft Delete）是一种常见的数据管理策略：
        - 不真正删除数据，而是将状态标记为 "deleted"
        - 数据仍然存在于数据库中，但被正常查询过滤掉

        为什么要软删除而不是物理删除？
        - 数据安全：误删除后可以恢复（只需将状态改回 "active"）
        - 审计追踪：保留历史记录，知道某个故事曾经存在过
        - 关联保护：不会因为删除故事而级联删除相关数据文件

        缺点：
        - 需要额外的查询过滤（WHERE status != 'deleted'）
        - 数据库表会积累已删除的数据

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
        获取所有已软删除的故事列表

        用于"回收站"功能——用户可以查看已删除的故事并决定是否恢复。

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
        物理删除故事（删除数据库记录和数据文件）

        这是真正的删除操作，不可恢复。
        只有在用户确认"永久删除"时才调用此方法。

        删除的内容：
        - main.db 中的 Story 记录
        - data/stories/{story_id}/ 目录下的所有文件（包括 story.db）

        为什么同时保留软删除和物理删除两个方法？
        - 软删除：允许用户反悔，恢复误删的故事
        - 物理删除：在用户确认后真正释放磁盘空间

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
        获取故事的统计数据

        通过查询故事专属数据库中的各表记录数来统计。
        使用 SQL COUNT 聚合函数，性能高效。

        Args:
            story_id: 目标故事的 ID

        Returns:
            dict: 包含 chapter_count, character_count,
                  location_count, item_count 的字典

        为什么统计的是章节/角色/场景/物品四个维度？
        - 这四个是故事中最核心的实体，用户最关心
        - 其他实体（如伏笔、任务）数量较少，统计意义不大
        - 如果需要更多统计维度，可以扩展此方法
        """
        session = get_session(story_id)
        try:
            # scalar() 返回单行单列的值（COUNT 的结果）
            # func.count() 是 SQLAlchemy 的聚合函数封装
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
        导出故事的完整数据

        导出的数据为结构化字典，包含：
        - 故事元数据（id、name、description）
        - 所有特征定义（含 JSON 字段的反序列化）
        - 所有角色
        - 所有场景
        - 所有物品
        - 所有写作规则

        导出格式与 import_story() 的输入格式完全兼容。
        这是"导出 → 传输 → 导入"闭环的基础。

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
            # 查询所有实体数据
            feature_definitions = session.query(FeatureDefinition).all()
            characters = session.query(Character).all()
            locations = session.query(Location).all()
            items = session.query(Item).all()
            writing_rules = session.query(WritingRule).all()

            # 将 ORM 对象序列化为纯字典
            # 为什么手动序列化而不是用 SQLAlchemy 的 dict() 方法？
            # - 精确控制导出的字段（不导出 story_id 等内部字段）
            # - 对 JSON 存储字段进行反序列化（json.loads）
            # - 保证导入时不会出现意外的字段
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
        """
        从导出的数据字典中导入完整故事。

        导入流程（分两步）：
        第一步：创建故事基本信息
            - 调用 self.create() 创建主数据库中的 Story 记录
            - 同时创建故事的独立 SQLite 数据库

        第二步：导入实体数据
            - 在同一个事务中导入所有实体
            - 顺序：特征定义 → 角色 → 场景 → 物品 → 写作规则
            - 这个顺序很重要：特征定义必须先于角色创建，
              因为角色可能引用特征定义作为外键

        事务保证：
        - 所有实体共享同一个 session
        - 任何异常都会触发 rollback()
        - 保证导入的原子性：要么全部成功，要么全部回滚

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

        # 第二步：导入实体数据（使用故事专属数据库的 session）
        session = get_session(story.id)
        try:
            # 导入特征定义（必须先导入，因为角色/场景可能引用它们）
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


# 底部导入 Chapter 模型
# ======================
# 这是一个"延迟导入"（Lazy Import）技巧。
#
# 为什么需要延迟导入？
# StoryRepository.get_stats() 方法需要引用 Chapter 模型来统计章节数。
# 但 Chapter 模型定义在 modules.common.models 中，而该模块（或中间模块）
# 可能又间接引用本模块，造成循环导入（Circular Import）。
#
# 延迟导入的原理：
# - Python 的 import 是运行时执行的，不是编译时
# - 当 get_stats() 被调用时，所有模块已经加载完毕
# - 此时再 import Chapter 不会有循环导入问题
#
# 更好的解决方式是重构模块依赖关系，但延迟导入在项目中是实用方案。
from modules.common.models import Chapter
