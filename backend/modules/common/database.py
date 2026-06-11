# 公共模块 - 数据库连接
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from config import settings

Base = declarative_base()


def get_db_path(story_id: str) -> str:
    """获取故事数据库路径"""
    db_dir = os.path.join(settings.DATA_DIR, "stories", story_id)
    os.makedirs(db_dir, exist_ok=True)
    return os.path.join(db_dir, "story.db")


def get_engine(story_id: str):
    """获取故事数据库引擎"""
    db_path = get_db_path(story_id)
    return create_engine(f"sqlite:///{db_path}", echo=settings.DEBUG)


def get_session(story_id: str):
    """获取故事数据库会话"""
    engine = get_engine(story_id)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def init_story_db(story_id: str):
    """初始化故事数据库"""
    engine = get_engine(story_id)
    Base.metadata.create_all(bind=engine)
    return engine
