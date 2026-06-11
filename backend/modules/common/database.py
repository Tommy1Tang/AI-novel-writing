"""
数据库连接管理模块

本模块负责管理 SQLite 数据库的连接和会话。采用「每个故事独立数据库」的架构，
每个故事拥有自己的 SQLite 数据库文件，存放在 data/stories/{story_id}/story.db。

核心功能：
- 获取故事数据库文件路径
- 创建 SQLAlchemy 引擎和会话
- 初始化故事数据库（自动创建所有表）

使用示例：
    session = get_session("story-123")
    try:
        chapters = session.query(Chapter).all()
    finally:
        session.close()
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from config import settings

# SQLAlchemy 声明式基类，所有数据模型都继承此类
Base = declarative_base()


def get_db_path(story_id: str) -> str:
    """
    获取故事数据库文件的绝对路径

    数据库文件存放在 data/stories/{story_id}/story.db，
    如果目录不存在会自动创建。

    Args:
        story_id: 故事的唯一标识符

    Returns:
        数据库文件的绝对路径字符串
    """
    db_dir = os.path.join(settings.DATA_DIR, "stories", story_id)
    os.makedirs(db_dir, exist_ok=True)  # 确保目录存在
    return os.path.join(db_dir, "story.db")


def get_engine(story_id: str):
    """
    获取故事数据库的 SQLAlchemy 引擎

    每个故事对应一个独立的 SQLite 引擎。DEBUG 模式下会输出 SQL 语句日志。

    Args:
        story_id: 故事的唯一标识符

    Returns:
        SQLAlchemy Engine 实例
    """
    db_path = get_db_path(story_id)
    return create_engine(f"sqlite:///{db_path}", echo=settings.DEBUG)


def get_session(story_id: str):
    """
    获取故事数据库的 SQLAlchemy 会话

    创建一个新的数据库会话用于执行查询和事务操作。
    调用方需要在使用完毕后调用 session.close() 关闭会话。

    Args:
        story_id: 故事的唯一标识符

    Returns:
        SQLAlchemy Session 实例
    """
    engine = get_engine(story_id)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def init_story_db(story_id: str):
    """
    初始化故事数据库

    根据所有继承自 Base 的数据模型自动创建对应的数据库表。
    如果表已存在则跳过，不会重复创建。

    Args:
        story_id: 故事的唯一标识符

    Returns:
        创建的 SQLAlchemy Engine 实例
    """
    engine = get_engine(story_id)
    Base.metadata.create_all(bind=engine)
    return engine
