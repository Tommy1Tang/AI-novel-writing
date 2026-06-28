"""
数据库连接管理模块
==================

本模块负责管理 SQLite 数据库的连接和会话。

核心架构决策：每个故事独立数据库
================================
为什么要为每个故事单独建一个 SQLite 文件，而不是把所有故事放在同一张表里？
- 数据隔离：删除一个故事只需删除对应的 .db 文件，不会影响其他故事
- 备份粒度：可以单独备份/迁移某一个故事
- 并发安全：SQLite 的写锁是文件级别的，故事之间不会互相阻塞
- 简单性：每个故事的表结构完全一致，查询逻辑统一
- 扩展便利：未来可以透明地将某个故事迁移到 PostgreSQL（只需改引擎连接）

缺点也很明显：跨故事查询（如全局搜索）需要遍历所有 .db 文件。
权衡之下，对于"先选故事再操作"的场景，独立 DB 的优势远大于劣势。

目录结构：
    data/stories/{story_id}/story.db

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
# -----------------------------------------------------------
# declarative_base() 创建了一个 Base 类，它维护了所有子类的元数据。
# 当调用 Base.metadata.create_all() 时，SQLAlchemy 会扫描所有
# 继承 Base 的模型类，为它们自动创建对应的数据库表。
# 这就是 ORM 的"声明式映射"模式——你定义类，框架帮你建表。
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

    为什么需要这个函数？
    -------------------
    将路径计算逻辑集中在此处，而不是散落在各模块中。
    如果将来要修改存储路径规则（比如按日期分目录），只需改这一个地方。

    数据流：story_id -> 路径拼接 -> 目录创建 -> 返回完整路径
    """
    # os.path.join 自动处理路径分隔符（Windows 用 \\，Linux/macOS 用 /）
    db_dir = os.path.join(settings.DATA_DIR, "stories", story_id)
    # exist_ok=True 避免并发 create 时的 TOCTOU 竞态
    os.makedirs(db_dir, exist_ok=True)
    return os.path.join(db_dir, "story.db")


# 引擎缓存：避免为同一故事重复创建 SQLAlchemy 引擎
_engines = {}


def get_engine(story_id: str):
    """
    获取故事数据库的 SQLAlchemy 引擎

    SQLAlchemy Engine 是数据库连接的核心抽象：
    - 内部维护了一个连接池（Connection Pool），避免每次查询都新建连接
    - SQLite 的连接池通常只需要 1 个连接（因为文件锁限制）
    - Engine 是线程安全的，可以在多线程间共享

    每个故事对应一个独立的 SQLite 引擎。这意味着：
    - 每个引擎连接到不同的 .db 文件
    - 引擎之间完全隔离，一个故事的操作不会影响另一个
    - 通过 _engines 缓存复用已创建的引擎实例

    DEBUG 模式下 echo=True 会输出所有 SQL 语句到控制台，
    这对调试非常有用，但生产环境要关闭。

    Args:
        story_id: 故事的唯一标识符

    Returns:
        SQLAlchemy Engine 实例
    """
    if story_id not in _engines:
        db_path = get_db_path(story_id)
        # SQLite 连接 URL 格式：sqlite:///绝对路径
        # 三个斜杠：sqlite:// 协议前缀 + / 表示绝对路径
        _engines[story_id] = create_engine(f"sqlite:///{db_path}", echo=settings.DEBUG)
    return _engines[story_id]


def clear_engine_cache():
    """清空引擎缓存，释放所有数据库连接"""
    _engines.clear()


def get_session(story_id: str):
    """
    获取故事数据库的 SQLAlchemy 会话

    Session 是 ORM 的工作单元（Unit of Work）：
    - 跟踪所有加载和修改的对象
    - 在 commit() 时将脏数据（Dirty Objects）同步到数据库
    - 在 rollback() 时放弃所有未提交的修改

    Session 生命周期：
    1. 创建：get_session() 创建新 Session
    2. 使用：调用方执行查询/修改操作
    3. 提交/回滚：调用方决定事务结果
    4. 关闭：调用方必须调用 session.close()

    重要：Session 不是线程安全的。每个线程/协程应该使用独立的 Session。
    在 FastAPI 的依赖注入系统中，每个请求应该创建自己的 Session。

    Args:
        story_id: 故事的唯一标识符

    Returns:
        SQLAlchemy Session 实例
    """
    # sessionmaker 是一个工厂函数，每次调用返回一个新的 Session 对象
    # autocommit=False：需要显式调用 commit() 才会提交事务
    # autoflush=False：不会在查询前自动 flush 未保存的变更
    #   设为 False 是为了更可控的事务行为
    engine = get_engine(story_id)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def init_story_db(story_id: str):
    """
    初始化故事数据库

    这是数据库初始化的关键入口。当创建一个新故事时，
    需要调用此函数来建立该故事的所有数据库表。

    工作原理：
    ---------
    Base.metadata.create_all() 做的事情：
    1. 扫描所有继承自 Base 的 ORM 模型类
    2. 为每个模型类生成 CREATE TABLE SQL 语句
    3. 在目标数据库中执行这些语句
    4. 如果表已存在（checkfirst=True 默认行为），跳过不报错

    这意味着你只需要在 models.py 中定义好模型类，
    不需要手动编写建表脚本。SQLAlchemy 自动帮你完成。

    什么时候调用？
    -------------
    StoryRepository.create() 方法创建故事时会调用此函数。
    也就是说，每个故事在首次创建时自动初始化数据库。

    Args:
        story_id: 故事的唯一标识符

    Returns:
        创建的 SQLAlchemy Engine 实例
    """
    engine = get_engine(story_id)
    # create_all 是幂等的——多次调用不会导致重复建表
    # 这是在第一次导入 models 模块时自动完成的吗？
    # 不是，必须显式调用。所以我们在创建故事时手动触发。
    Base.metadata.create_all(bind=engine)
    return engine
