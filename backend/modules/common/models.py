"""
AI 故事编写引擎 — 数据模型定义模块
======================================

本模块定义 AI 故事编写引擎的所有 SQLAlchemy ORM 数据模型。
每个类对应 SQLite 数据库中的一张表，是系统数据存储层的核心骨架。

阅读指引
--------
如果你是第一次接触这个代码库，建议按以下顺序阅读本文件：
  1. 先看「设计理念」理解整体架构思路
  2. 再看「设计模式速查」了解关键模式的应用位置
  3. 然后从 Story 开始逐个看实体模型
  4. 重点看 FeatureDefinition + EntityFeature 理解 EAV 模式
  5. 最后看时间管理模块（TimeUnit → NPCSchedule）

====================================== 设计理念 ======================================

1. 按故事隔离数据库
   每个故事拥有独立的 SQLite 数据库文件（data/stories/{story_id}/story.db），
   互不干扰。主数据库（main.db）只存故事列表（Story 表），所有详细数据
   都在各自的 story.db 中。这种设计的好处是：备份/迁移单个故事非常方便，
   且一个故事的数据库损坏不影响其他故事。

2. EAV 动态属性模式（核心设计）
   角色、场景、物品的动态属性不固定为数据库字段，而是通过两张表配合实现：
   - FeatureDefinition（定义层）：描述"有什么属性"，如名称、数据类型、适用范围
   - EntityFeature（值层）：存储"某个实体的某个属性的值"
   这样用户可以在界面上自由定义新的属性（如给角色增加"宠物"字段），
   而无需修改数据库表结构或执行迁移脚本。这是整个系统灵活性的基础。

3. 多态持有者模式
   Item 表通过 holder_type 字段区分"由角色持有"还是"放置在场景中"，
   避免为每种持有者类型创建单独的外键字段。这是一种轻量级的多态关联。

4. 通用字段约定
   每个表都包含以下三个基础字段（除少数纯关联表外）：
   - id: UUID 字符串主键（避免数字自增ID暴露信息量）
   - story_id: 故事归属（所有 story.db 内的表都带此字段，便于按故事筛选）
   - created_at / updated_at: 时间戳（SQLite 层自动填充）

5. JSON 字段策略
   列表、字典等结构化数据使用 Text 类型存储 JSON 字符串，
   应用层负责序列化/反序列化。这样做的原因是：
   - SQLite 对 JSON 函数支持有限
   - 保持模型简洁，不引入复杂的嵌套类型
   - 查询时 Python 层反序列化后使用

6. 复合索引策略
   常见查询路径（如 entity_type + entity_id、group_id + feature_id）预先建立
   复合索引，避免全表扫描。索引是查询性能的关键，尤其在 EAV 模式中。

====================================== 模型清单 ======================================

核心实体（5张）：
  Story                 故事表 — 主数据库中的核心入口
  Chapter               章节表 — 故事正文内容存储
  Character             角色表 — 人物信息（主角/NPC）
  Location              场景表 — 空间位置（支持层级结构）
  Item                  物品表 — 可被角色或场景持有

动态属性系统 — EAV 模式（3张）：
  FeatureDefinition     特征定义表 — 定义属性名称、类型、适用范围
  EntityFeature         实体特征值表 — 存储实体的具体属性值
  FeatureGroupFeature   特征组-特征关联表 — 多对多关联表

关系与记忆（2张）：
  CharacterRelationship 角色关系表 — 有向关系，双向查询
  CharacterMemory       角色记忆表 — 带重要性评分的记忆片段

写作系统（5张）：
  WritingRule           写作规则表 — 注入 LLM 的约束条件
  Foreshadow            伏笔表 — 悬念/线索管理
  Quest                 任务表 — 带前置条件的时间触发任务
  Event                 事件表 — 定时/条件触发剧情事件
  LocationConnection    场景连通性表 — 路径图数据（用于寻路）

时间管理系统（7张）：（2026-06-24 新增）
  TimeUnit              时间单位定义表 — 可自定义的时间层级
  StoryCalendar         故事日历表 — 当前时间 + 天数基准
  ChapterTimeline       章节时间线表 — 每章的时间范围
  CharacterTimeState    角色时间状态表 — 角色快照
  SeasonConfig          季节配置表 — 天气/节日/描写参考
  NPCSchedule           NPC 日程表 — 连接时间+角色+场景
  TimeCheckpoint        时间检查点表 — 闪回恢复

====================================== 设计模式速查 ======================================

┌──────────────────────┬─────────────────────────────────────────────────┐
│ 模式                  │ 应用位置                                         │
├──────────────────────┼─────────────────────────────────────────────────┤
│ EAV（实体-属性-值）    │ FeatureDefinition（定义） + EntityFeature（值）   │
│ 多态关联              │ Item.holder_type（character / location）          │
│ 自引用层级结构         │ Location.parent_id、FeatureDefinition.parent_id │
│ 有向关系双向查询       │ CharacterRelationship（character_id_1/2 对称存储）│
│ 多对多关联            │ FeatureGroupFeature（group_id ↔ feature_id）      │
│ 复合索引              │ EntityFeature(entity_type+entity_id) 等          │
│ 唯一约束              │ FeatureGroupFeature(group_id+feature_id)         │
│ 状态机流转            │ Chapter/Character/Memory/Foreshadow/Quest/Event  │
│ 全局时间锚点          │ StoryCalendar.total_days（唯一运算基准）           │
│ 时间-角色-场景连接    │ NPCSchedule                                     │
│ 角色时间快照          │ CharacterTimeState、TimeCheckpoint               │
│ 泛化时间层级          │ TimeUnit（parent_id + conversion_factor）         │
│ 按故事分库            │ 每个故事独立 story.db                             │
│ JSON 文本存储         │ 所有 Text 类型的"配置"字段                         │
│ 章节时间范围          │ ChapterTimeline（start_* + end_* 双时间点）        │
└──────────────────────┴─────────────────────────────────────────────────┘

====================================== 数据规范说明 ======================================

通用字段约定：
  - id: VARCHAR 类型的主键，使用 UUID 字符串
  - story_id: VARCHAR 类型，指向所属故事
  - created_at: DATETIME，由 SQLite server_default=func.now() 自动填充
  - updated_at: DATETIME，由 onupdate=func.now() 在更新时自动刷新

JSON 字段约定：
  - 所有 JSON 字段实际存储为 Text 类型
  - 应用层通过 json.dumps/json.loads 进行序列化/反序列化
  - 存储格式为 UTF-8 编码的 JSON 字符串

枚举字段约定：
  - 所有状态字段使用字符串枚举，在应用层通过常量或 Enum 类定义
  - 数据库层不做外键约束校验，以保持灵活性

====================================== 状态流转总览 ======================================

以下状态机在应用层通过 service 方法控制流转，数据库只记录当前状态。

Chapter（章节）:       draft(草稿) → saved(已保存) → published(已发布)
Character（角色）:     active(活跃) → inactive(不活跃) / departed(离开) / dead(死亡)
Memory（记忆）:       active(活跃) → faded(淡忘) → forgotten(遗忘)
Foreshadow（伏笔）:   pending(待激活) → ready(已就绪) → activated(已激活)
Quest（任务）:        locked(锁定) → ready(就绪) → active(进行中) → completed(完成) / failed(失败)
Event（事件）:        pending(待触发) → active(进行中) → resolved(已解决) / abandoned(已放弃)
"""

from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.sql import func
from modules.common.database import Base


class Story(Base):
    """
    故事表 — 系统入口，主数据库的核心实体

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储故事的基本元信息（名称、简介、状态）。它是系统的顶层入口，      │
    │ 在主数据库（main.db）中创建，其他所有数据都在每个故事独立的        │
    │ story.db 中。你可以把它看作"故事目录"。                           │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 分库设计 ────────────────────────────────────────────────────────┐
    │ 每个故事拥有独立的 SQLite 数据库：                                 │
    │   data/stories/{story.id}/story.db                               │
    │ Story 表本身存在主数据库 main.db 中，仅作索引和列表展示。          │
    │ 这种设计的好处：                                                  │
    │   1. 故事之间完全隔离，一个故事的损坏不影响其他                     │
    │   2. 备份/迁移单个故事只需要复制对应目录                           │
    │   3. 删除故事只需删除目录，不会产生残余数据                        │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 数据流向 ────────────────────────────────────────────────────────┐
    │ 用户创建故事 → 写入 Story 表（main.db）→ 创建 story.db →          │
    │ 后续所有操作（章节/角色/场景等）写入 story.db                       │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "stories"

    id = Column(String, primary_key=True)           # 故事唯一标识（UUID 字符串，如 "550e8400-e29b-..."）
    name = Column(String, nullable=False)            # 故事名称（用户在创建时输入，如 "修仙传"）
    description = Column(Text)                       # 故事简介（可选，用于在列表页展示概要）
    status = Column(String, default="active")        # 状态枚举：active=活跃（正常）, archived=归档（不显示在列表但可恢复）, deleted=已删除（软删除标记）
    created_at = Column(DateTime, server_default=func.now())   # 记录创建时间（自动填充，业务上用于列表排序）
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())  # 最后更新时间（自动刷新，用于判断"多久未编辑"）


class Chapter(Base):
    """
    章节表 — 故事正文存储

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储故事每一章的完整内容。它是 AI 生成的核心输出目标，              │
    │ LLM 每轮对话生成一章内容，存入此表。                               │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 状态流转 ────────────────────────────────────────────────────────┐
    │ draft(草稿) → saved(已保存) → published(已发布)                   │
    │ - draft: LLM 刚生成，未确认                                      │
    │ - saved: 用户确认保存                                            │
    │ - published: 最终发布（当前 unused，预留字段）                     │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 向量存储集成 ────────────────────────────────────────────────────┐
    │ 章节保存后会自动：                                                │
    │ 1. 使用 sentence-transformers 编码为向量                          │
    │ 2. 存入 ChromaDB 向量数据库                                       │
    │ 3. 后续可通过语义搜索（如"找一下主角受伤的那段"）召回              │
    │ 这个搜索能力是 LLM Agent Loop 中 search_chapters 工具的基础        │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 主要用途 ────────────────────────────────────────────────────────┐
    │ - 内容生成：LLM 流式输出写入 content                              │
    │ - 大纲规划：用户在编写前可先写 outline                            │
    │ - 自动摘要：生成后由 LLM 自动生成 summary                         │
    │ - 字数统计：word_count 用于进度跟踪                               │
    │ - 时间线关联：通过 ChapterTimeline 表关联时间信息                  │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "chapters"

    id = Column(String, primary_key=True)           # 章节唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)        # 所属故事 ID（外键逻辑关联，关联到 Story.id）
    chapter_number = Column(Integer, nullable=False) # 章节序号（从 1 开始递增，用于排序和显示）
    title = Column(String)                           # 章节标题（如"第一章 青石村的黎明"，可由 LLM 自动生成）
    content = Column(Text)                           # 章节正文内容（Markdown 格式，LLM 流式生成的主输出）
    summary = Column(Text)                           # 章节摘要（LLM 自动生成的简短总结，用于上下文构建时的快速回顾）
    outline = Column(Text)                           # 章节大纲（用户或 LLM 预写的写作计划，指导内容生成方向）
    status = Column(String, default="draft")         # 状态：draft=草稿（未确认）, saved=已保存（确认入库）, published=已发布（预留）
    word_count = Column(Integer, default=0)          # 字数统计（中文字数，用于展示进度和估算 token 消耗）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Character(Base):
    """
    角色表 — 人物信息存储

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储故事中所有角色（主角和 NPC）的基本信息。                        │
    │ 角色的扩展属性（年龄、外貌、能力等）通过 EAV 模式存在              │
    │ EntityFeature 表中，这里只存"角色本身"的固定字段。                 │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 角色类型 ────────────────────────────────────────────────────────┐
    │ protagonist（主角）：每个故事推荐一个，用于构建 LLM 上下文的核心参照 │
    │ npc（非玩家角色）：任意数量，由 LLM 或用户创建                     │
    │ 类型区分影响上下文的构建策略（主角的信息总是优先加载）              │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 状态流转 ────────────────────────────────────────────────────────┐
    │ active(活跃) → inactive(不活跃) / departed(离开) / dead(死亡)     │
    │ 角色死亡后，LLM 在写作时不会再主动调用该角色的信息                 │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 数据关联 ────────────────────────────────────────────────────────┐
    │ 角色的完整信息需要联合查询以下表：                                 │
    │ - EntityFeature：动态属性值（年龄/境界/外貌等）                    │
    │ - CharacterRelationship：与其他角色的关系                         │
    │ - CharacterMemory：该角色的记忆片段                                │
    │ - CharacterTimeState：在不同时间点的状态快照                       │
    │ - NPCSchedule：NPC 的日常行为安排                                  │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "characters"

    id = Column(String, primary_key=True)           # 角色唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)        # 所属故事 ID
    name = Column(String, nullable=False)            # 角色名称（显示用，如"林远""清虚道人"）
    type = Column(String, nullable=False)            # 角色类型：protagonist=主角, npc=非玩家角色（影响上下文构建策略）
    description = Column(Text)                       # 角色描述（自由文本，概括角色的性格、背景等）
    system_prompt = Column(Text)                     # 角色专属的系统提示词（用于 LLM 角色扮演时注入，让 LLM 模拟该角色的语气和思维）
    status = Column(String, default="active")        # 状态：active=活跃, inactive=不活跃, departed=离开, dead=死亡
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Location(Base):
    """
    场景表 — 空间位置存储

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储故事中的所有空间位置，从宏观的"王国"到微观的"王座大厅"。       │
    │ 场景是故事事件的容器，角色在场景中活动和互动。                      │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 层级结构（自引用）───────────────────────────────────────────────┐
    │ parent_id 引用同一表的 id，实现无限层级嵌套：                      │
    │   东域大陆 → 青云国 → 青云城 → 青云宗 → 练武场                   │
    │ 应用层构造树形结构时，通过 parent_id 递归查询。                    │
    │ 顶级场景的 parent_id = None。                                      │
    │ 这种模式叫"自引用外键"或"邻接表"，适合层级不深的场景。             │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 场景可达性（2026-06-24 新增字段）────────────────────────────────│
    │ is_unlocked、unlock_condition、open_periods 三个字段配合使用，     │
    │ 实现「场景解锁 + 时段开放」的双重限制。                             │
    │ 例如："王宫"需要"完成前面任务"才解锁，且只在"白天"开放。          │
    │ 这些信息在上下文构建时被 lightweight_builder 读取，                │
    │ 过滤后注入 System Prompt，LLM 据此知道"现在哪些场景可用"。         │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 场景连通性 ──────────────────────────────────────────────────────┐
    │ 场景之间的"路径"关系不存于此表，而是由 LocationConnection 表管理。  │
    │ 这样可以区分"父子关系"（层级归属）和"连通关系"（移动路径）。        │
    │ 例如：青云城包含王宫（父子），青石村和青云城之间有路（连通）。      │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "locations"

    id = Column(String, primary_key=True)            # 场景唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 场景名称（如"青石村""青云宗"）
    parent_id = Column(String)                        # 父场景 ID（自引用外键，None=顶级场景。如"王城"的父场景是"王国"）
    description = Column(Text)                        # 场景描述（自由文本，包含环境描写、氛围等）
    type = Column(String)                             # 场景类型标签（如 city=城市, dungeon=地下城, forest=森林, temple=庙宇, village=村庄）
    open_hours = Column(Text)                         # 开放时间（JSON 格式的详细时间规则，如 {"weekday": [8, 20], "holiday": [10, 22]}）
    open_periods = Column(Text)                       # 开放时段（JSON 数组，取值来自 TimeUnit.type=period 的定义，如 ["早上","下午","晚上"]）
    unlock_condition = Column(Text)                   # 解锁条件（人类可读描述，如"需要完成'拜入师门'任务"，用于前端展示）
    is_unlocked = Column(Boolean, default=True)       # 是否已解锁（默认 True，初始场景总是解锁；False 时角色无法进入）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Item(Base):
    """
    物品表 — 可持有物品

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储故事中的物品，小到一枚铜钱、大到一艘飞船。                      │
    │ 物品可以被角色携带，也可以放置在场景中。                            │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 多态持有者模式 ──────────────────────────────────────────────────┐
    │ 通过 holder_type 字段区分"谁拿着这个物品"：                        │
    │ - character：被角色携带（holder_id → Character.id）                │
    │ - location：放置在场景中（holder_id → Location.id）                │
    │ 这是一种轻量级的多态关联（Polymorphic Association），               │
    │ 避免为每种持有者类型创建单独的外键字段。                            │
    │ 如果 holder_id = None，表示物品"无主"（自由状态）。                │
    │ 如果 holder_type = None 且 holder_id 有值，默认按 character 处理。  │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 数据关联 ────────────────────────────────────────────────────────┐
    │ 物品的扩展属性通过 EntityFeature 表存储（如"剑的锋利度""药的疗效"）。│
    │ LLM 写作时可调用 get_item 工具获取物品详情。                        │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "items"

    id = Column(String, primary_key=True)            # 物品唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 物品名称（如"青云剑""回春丹"）
    description = Column(Text)                        # 物品描述（外观、功能、来历等）
    type = Column(String)                             # 物品类型（如 weapon=武器, armor=防具, potion=药水, key=钥匙, document=文书, treasure=宝物）
    holder_id = Column(String)                        # 持有者 ID（指向 Character.id 或 Location.id，取决于 holder_type）
    holder_type = Column(String)                      # 持有者类型：character=角色持有, location=场景存放（多态关联的鉴别器）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class FeatureDefinition(Base):
    """
    特征定义表 — EAV 模式的"属性定义"层

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 定义角色/场景/物品可以有哪些动态属性。这是 EAV 模式的核心。          │
    │ 可以把这张表理解为"元数据的数据"——它描述的不是数据本身，             │
    │ 而是"数据应该长什么样"。                                           │
    └───────────────────────────────────────────────────────────────────┘

    ╔══════════════════════════════════════════════════════════════════╗
    ║                     ★ EAV 模式详解 ★                            ║
    ║                                                                  ║
    ║ 为什么需要 EAV？                                                 ║
    ║   传统关系型数据库设计会把"年龄""性别""境界"都做成固定字段。       ║
    ║   但故事创作中，不同题材需要的属性完全不同：                       ║
    ║   - 修仙题材需要"境界""灵根""法力值"                              ║
    ║   - 科幻题材需要"基因等级""机械改造度""精神力"                    ║
    ║   - 推理题材需要"推理能力""观察力""伪装技巧"                      ║
    ║   如果用固定字段，每次加属性都要改数据库表结构，这不可行。         ║
    ║                                                                  ║
    ║ EAV 如何工作？                                                   ║
    ║   ┌──────────────────────────────────────────────────────┐       ║
    ║   │ FeatureDefinition（定义）         EntityFeature（值）  │       ║
    ║   │ 这里定义"有什么属性"             这里存"值是多少"     │       ║
    ║   │ ─────────────────────             ────────────────    │       ║
    ║   │ 特征名: "年龄"                    entity: 角色"林远"  │       ║
    ║   │ 类型: number                      值: 18              │       ║
    ║   │ 适用范围: character               ────────────────    │       ║
    ║   │ ─────────────────────             entity: 角色"王老"  │       ║
    ║   │ 特征名: "境界"                    值: 200             │       ║
    ║   │ 类型: enum                        ────────────────    │       ║
    ║   │ 选项: ["练气","筑基","金丹"]      entity: 角色"林远"  │       ║
    ║   │                                    值: "练气"         │       ║
    ║   └──────────────────────────────────────────────────────┘       ║
    ║                                                                  ║
    ║ 优缺点：                                                         ║
    ║   ✅ 优点：灵活，新增属性无需改表结构                               ║
    ║   ❌ 缺点：查询复杂（需要 JOIN 两张表），不适合海量数据              ║
    ║   本系统的故事数据量级（每个故事几千条特征值），EAV 完全够用。     ║
    ╚══════════════════════════════════════════════════════════════════╝

    ┌─ 定义类型 ────────────────────────────────────────────────────────┐
    │ definition_type 区分两种角色：                                    │
    │ - group：特征分组（容器）。如"基础信息""外貌""能力"。               │
    │   分组用于前端 UI 的分类展示，不存值。                              │
    │ - feature：具体特征（叶子节点）。如"年龄""武功境界"。               │
    │   只有 feature 类型才有 data_type，才会在 EntityFeature 中存值。    │
    │ 分组和特征通过 parent_id 关联：                                    │
    │   feature.parent_id = group.id                                    │
    │ 一个分组下可以有多个特征，一个特征只能属于一个分组。                │
    │ 但如果需要多对多（一个特征属于多个分组），使用 FeatureGroupFeature 表。 │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 数据类型说明 ────────────────────────────────────────────────────┐
    │ data_type 字段决定了 EntityFeature.feature_value 的存储和解析方式：│
    │ - text：纯文本字符串                                               │
    │ - number：数字（存储为 JSON 数字，如 18 或 "18"）                  │
    │ - boolean：布尔值（存储为 JSON 的 true/false）                     │
    │ - enum：枚举值（只能取 config 中定义的值之一）                      │
    │ - list：数组（存储为 JSON 数组）                                   │
    │ data_type 对 feature 类型有效，group 类型的 data_type 为 None。     │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "feature_definitions"

    id = Column(String, primary_key=True)            # 特征定义唯一标识（UUID。feature 类型和 group 类型共用此 ID 空间）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    definition_type = Column(String, nullable=False)  # 类型：group=特征分组（容器）, feature=具体特征（叶子节点，存值）
    parent_id = Column(String)                        # 父级 ID（feature.parent_id → group.id，用于构建分组-特征树形结构）
    name = Column(String, nullable=False)             # 特征名称（显示用，如"年龄""武功境界""外貌"）
    description = Column(Text)                        # 特征描述（解释这个特征的含义，生成时供 LLM 参考）
    applies_to = Column(Text)                         # 适用实体类型（JSON 数组：["character"]或["character","item"]或["all"]，限定哪些实体可以使用此特征）
    data_type = Column(String)                        # 数据类型（仅 feature 类型使用）：text=文本, number=数字, boolean=布尔, enum=枚举, list=列表
    config = Column(Text)                             # 额外配置（JSON 对象。enum 类型时包含 options 列表；其他类型可定义 min/max 等约束）
    sort_order = Column(Integer, default=0)           # 排序序号（控制前端展示顺序，数字越小越靠前）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class EntityFeature(Base):
    """
    实体特征值表 — EAV 模式的"值存储"层

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储每个实体（角色/场景/物品）的每个特征的具体值。                  │
    │ 与 FeatureDefinition 配合，实现完整的 EAV 三元组：                 │
    │   实体（Entity）→ 属性（Attribute）→ 值（Value）                   │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ EAV 三元组示例 ──────────────────────────────────────────────────┐
    │ 假设 FeatureDefinition 中定义了一个特征："年龄"（data_type=number）│
    │ 那么 EntityFeature 中会有一条记录：                                │
    │   entity_type = "character"    ← 实体是谁                         │
    │   entity_id   = "林远的 UUID"  ← 具体哪个实体                     │
    │   feature_path = "年龄的 UUID"  ← 哪个属性（关联 FeatureDef）      │
    │   feature_value = "18"         ← 值是什么（JSON 格式）            │
    │                                                                  │
    │ 查询"林远的年龄"的 SQL 逻辑：                                     │
    │   SELECT feature_value FROM entity_features                       │
    │   WHERE entity_type='character' AND entity_id='林远UUID'          │
    │     AND feature_path='年龄FeatureDef的UUID'                       │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 关于 created_at ─────────────────────────────────────────────────│
    │ 注意：这个表只有 updated_at，没有 created_at。                      │
    │ 因为特征值总是"覆盖写入"（用户修改属性值 = 更新已有行），            │
    │ 而不是"追加写入"（每次修改都创建新行）。                             │
    │ 每次更新特征值时，updated_at 刷新，但原始创建时间不可追溯。          │
    │ 这是刻意设计的——特征值的"当前值"才重要，"历史版本"不保留。           │
    │ 如果要跟踪特征值的修改历史，应该在应用层实现 audit_log。             │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "entity_features"
    __table_args__ = (
        Index('idx_entity_lookup', 'entity_type', 'entity_id'),    # 复合索引：按"实体类型+实体ID"查询时加速（最常见查询路径）
        Index('idx_feature_lookup', 'feature_path'),               # 单列索引：按特征路径统计所有实体的某个特征值时加速
    )

    id = Column(String, primary_key=True)            # 特征值唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    entity_type = Column(String, nullable=False)      # 实体类型：character=角色, item=物品, location=场景（与 FeatureDefinition.applies_to 对应）
    entity_id = Column(String, nullable=False)        # 实体 ID（指向 Character.id / Item.id / Location.id，由 entity_type 决定指向哪张表）
    feature_path = Column(String, nullable=False)     # 特征路径（FeatureDefinition.id，关联到特征定义。注意：只关联 feature 类型，不关联 group 类型）
    feature_value = Column(Text)                      # 特征值（JSON 格式存储。实际类型由 FeatureDefinition.data_type 决定，应用层负责序列化/反序列化）
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())  # 最后更新时间（每次修改特征值时刷新，无 created_at 因为特征值总是覆盖写入）


class CharacterRelationship(Base):
    """
    角色关系表 — 有向关系存储

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 记录两个角色之间的关系。关系是有向的（character_id_1 → char_id_2）， │
    │ 但应用层通常做双向查询（查 A 的所有关系 = 查 A 作为 1 或作为 2）。  │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 双向关系模式详解 ────────────────────────────────────────────────│
    │ 虽然存储时有方向（1→2），但查询时不关心方向：                      │
    │                                                                  │
    │ 示例：林远（id_1）→ 师父（id_2），关系类型 = "师徒"               │
    │                                                                  │
    │ 查林远的所有关系：                                                │
    │   SELECT * FROM character_relationships                          │
    │   WHERE character_id_1 = '林远UUID'                              │
    │      OR character_id_2 = '林远UUID'                              │
    │   这样既查到他作为"徒弟"的关系，也查到他将来作为"师父"的关系。      │
    │                                                                  │
    │ 为什么不存两条（正向+反向）？                                      │
    │ 因为大多数关系天然有方向（A是B的师父 ≠ B是A的师父），              │
    │ 存两条反而容易导致数据不一致。用 OR 查询即可。                     │
    │ 这种模式叫"有向存储，双向查询"。                                    │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 关系类型 ────────────────────────────────────────────────────────│
    │ relationship_type 使用字符串标识，常见值：                          │
    │ father/mother/son/daughter（家庭关系）                            │
    │ master/apprentice（师徒）                                         │
    │ lover/spouse（恋人/配偶）                                         │
    │ friend/rival/enemy（朋友/对手/敌人）                               │
    │ colleague/partner（同事/伙伴）                                     │
    │ 不对关系类型做硬编码，给用户最大的灵活性。                           │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "character_relationships"

    id = Column(String, primary_key=True)            # 关系唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    character_id_1 = Column(String, nullable=False)   # 角色 1 ID（关系的"主语"，指向 Character.id）
    character_id_2 = Column(String, nullable=False)   # 角色 2 ID（关系的"宾语"，指向 Character.id）
    relationship_type = Column(String, nullable=False) # 关系类型（如 father=父子, master=师徒, lover=恋人, enemy=敌对, friend=朋友, colleague=同事）
    description = Column(Text)                        # 关系描述（自由文本，解释这段关系的细节，如"林远是清虚道人的关门弟子"）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class CharacterMemory(Base):
    """
    角色记忆表 — 角色的经历片段

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储角色在故事中经历的重要事件。记忆是角色连贯性的关键              │
    │ ——如果 LLM 不知道角色"记得"什么，就会写出角色自相矛盾的行为。       │
    │ 记忆会被向量化存入 ChromaDB，支持语义检索。                        │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 记忆如何工作 ────────────────────────────────────────────────────│
    │ 1. 章节生成后，系统自动提取关键事件作为角色的"记忆"                │
    │ 2. 每条记忆被编码为向量存入 ChromaDB                              │
    │ 3. LLM 写作时，通过 search_memories 工具按语义检索                 │
    │ 4. 检索结果注入 LLM 上下文，让 LLM 知道角色"记得什么"              │
    │ 5. 例如用户说"林远想起了小时候的事"，LLM 会搜索相关记忆            │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 状态流转 ────────────────────────────────────────────────────────│
    │ active(活跃) → faded(淡忘) → forgotten(遗忘)                     │
    │ - active: 正常存储，语义检索时优先召回                              │
    │ - faded: 降低检索权重，但仍可能被召回                               │
    │ - forgotten: 不再参与检索，等同于"删除"（保留数据用于追溯）         │
    │ 状态变更由系统自动管理（基于记忆的重要性 + 时间衰减度）              │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 重要性评分 ──────────────────────────────────────────────────────│
    │ importance（1-10）：控制记忆在检索时的排序权重                      │
    │ - 1-3: 日常琐事（如"今天吃了什么"），容易被淡忘                    │
    │ - 4-7: 重要事件（如"打败了山贼"），正常保留                        │
    │ - 8-10: 关键转折（如"师父去世了"），长期保留                        │
    │ 分数可由 LLM 在生成记忆时自动评定，也可由用户手动调整。             │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "character_memories"

    id = Column(String, primary_key=True)            # 记忆唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    character_id = Column(String, nullable=False)     # 所属角色 ID（指向 Character.id）
    content = Column(Text, nullable=False)            # 记忆内容（文本描述，如"林远在青石村的山洞中发现了一柄古剑"）
    tags = Column(Text)                               # 标签（JSON 数组，如 ["战斗", "发现", "宝物"]，用于分类过滤和检索排序）
    importance = Column(Integer, default=5)           # 重要性评分（1-10，数值越大越优先保留和召回，默认 5 表示一般重要）
    status = Column(String, default="active")         # 状态：active=活跃（正常召回）, faded=淡忘（低权重）, forgotten=遗忘（不再召回）
    created_chapter = Column(Integer)                 # 记忆产生的章节号（记录这条记忆是故事进行到第几章时产生的，用于时间线追溯）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class WritingRule(Base):
    """
    写作规则表 — LLM 的写作约束

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储作者为故事设定的写作规则和约束条件。这些规则会被注入到           │
    │ LLM 的 System Prompt 中，指导 LLM 按作者的意图生成内容。           │
    │ 这是实现"人控制 AI 写作方向"的核心机制。                            │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 规则如何影响生成 ────────────────────────────────────────────────│
    │ 1. 用户创建写作规则（如"使用第三人称""主角不能说脏话"）            │
    │ 2. System Prompt 组装时，lightweight_builder 加载所有活跃规则      │
    │ 3. LLM 在生成章节内容时，必须遵守这些规则                          │
    │ 4. 规则可以随时启用/禁用（is_active），控制生效与否                 │
    │ 5. LLM 也可通过 get_writing_rule 工具按需查询具体规则内容           │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 规则分类 ────────────────────────────────────────────────────────│
    │ category 字段将规则分为四类，方便 LLM 理解和使用：                 │
    │ - style: 文风规则（语言风格、叙述视角、句式偏好）                   │
    │ - world: 世界观规则（地理、历史、社会结构、力量体系）               │
    │ - character: 角色规则（性格设定、行为准则、禁忌）                   │
    │ - plot: 剧情规则（故事结构、节奏控制、冲突密度）                    │
    │ 分类不是硬约束，但建议遵循，因为 System Prompt 会按分类组织展示。    │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 与 WritingRule Service 的关系 ───────────────────────────────────│
    │ 这是"存储层"，写入的数据通过 WritingRuleService 管理：              │
    │ - 创建/编辑规则 → 直接写入此表                                      │
    │ - 生成时获取活跃规则 → SELECT * FROM writing_rules WHERE is_active │
    │ - 规则模板/预设 → 属于前端/服务层逻辑，不入此表                     │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "writing_rules"

    id = Column(String, primary_key=True)            # 规则唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    category = Column(String, nullable=False)         # 规则分类：style=文风, world=世界观, character=角色, plot=剧情
    name = Column(String, nullable=False)             # 规则名称（如"第三人称叙事""修仙等级体系"）
    description = Column(Text)                        # 规则描述（简要说明规则的目的和适用场景）
    content = Column(Text, nullable=False)            # 规则具体内容（Markdown 格式，会直接注入到 LLM System Prompt 中）
    is_active = Column(Boolean, default=True)         # 是否启用（True=生效，False=禁用但保留数据，方便用户开关规则）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Foreshadow(Base):
    """
    伏笔表 — 悬念线索管理

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 管理故事中的伏笔（未解之谜、埋下的线索、暗示的走向）。              │
    │ 伏笔系统帮助 LLM 记住"哪些坑还没填"，在合适的时机"回收"。         │
    │ 这是长篇故事连贯性的重要保障。                                      │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 伏笔生命周期 ────────────────────────────────────────────────────│
    │ pending(待激活) → ready(已就绪) → activated(已回收)                │
    │                                                                  │
    │ 阶段 1 — pending（埋设）：                                       │
    │   作者或 LLM 在章节中埋下伏笔。例如"林远手上的胎记似乎有秘密"。     │
    │                                                                  │
    │ 阶段 2 — ready（就绪）：                                         │
    │   条件满足（如章节数达到预期、角色到达特定场景），等待回收。         │
    │   系统自动检查 activation_conditions 更新状态。                    │
    │                                                                  │
    │ 阶段 3 — activated（回收）：                                     │
    │   伏笔在故事中被揭示或解决。例如胎记是"上古血脉的标记"。            │
    │   activated 后不可逆转，但保留数据用于追溯。                        │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 激活条件机制 ────────────────────────────────────────────────────│
    │ activation_conditions 是一个 JSON 对象，描述在什么条件下可以回收：  │
    │   {"min_chapter": 5, "location_id": "xxx", "character_present": true}│
    │ 系统在每章生成后自动检查所有 pending 伏笔的条件是否满足。          │
    │ LLM 也可通过 get_foreshadows 工具主动查询"有哪些就绪的伏笔"。       │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 回收后联动 ──────────────────────────────────────────────────────│
    │ result_quest_id 和 result_event_id 实现"伏笔回收 → 触发新事件/任务" │
    │ 的联动效果。例如：                                                   │
    │ 伏笔"胎记的秘密"回收后 → 自动触发事件"血脉觉醒"                    │
    │ 伏笔"藏宝图"回收后 → 自动解锁任务"寻找宝藏"                        │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "foreshadows"

    id = Column(String, primary_key=True)            # 伏笔唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    chapter_created = Column(Integer)                 # 伏笔埋设的章节号（记录"这个坑是在哪一章挖的"）
    content = Column(Text, nullable=False)            # 伏笔内容描述（如"林远手臂上的胎记在月圆之夜会发出微光"）
    status = Column(String, default="pending")        # 状态：pending=待激活（刚埋下）, ready=已就绪（条件满足）, activated=已回收（已揭示或解决）
    activation_conditions = Column(Text)              # 激活条件（JSON 格式，如 {"min_chapter":5, "location_id":"xxx"}）
    activation_chapter = Column(Integer)              # 伏笔回收时的章节号（激活时自动记录，用于追溯"坑在哪一章填的"）
    related_characters = Column(Text)                 # 关联角色 ID 列表（JSON 数组，指向 Character.id，伏笔涉及的角色）
    related_locations = Column(Text)                  # 关联场景 ID 列表（JSON 数组，指向 Location.id，伏笔发生的场景）
    result_quest_id = Column(String)                  # 回收后触发的任务 ID（可选，实现"伏笔→任务"的联动链，指向 Quest.id）
    result_event_id = Column(String)                  # 回收后触发的事件 ID（可选，实现"伏笔→事件"的联动链，指向 Event.id）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Quest(Base):
    """
    任务表 — 任务/目标系统

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 管理故事中的任务和阶段性目标。任务可以驱动剧情前进，                │
    │ 给 LLM 一个明确的"接下来要做什么"的指引。                          │
    │ 类似游戏中的任务系统，但更灵活——任务可以是主线/支线/日常。         │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 状态流转 ────────────────────────────────────────────────────────│
    │ locked(锁定) → ready(就绪) → active(进行中) → completed(完成)    │
    │                                              ↘ failed(失败)      │
    │                                                                  │
    │ - locked:   前置条件未满足（任务不可见或不可接）                  │
    │ - ready:    前置条件已满足，等待开始                              │
    │ - active:   正在进行中，LLM 需要在写作中推进                      │
    │ - completed:成功完成（条件达成）                                  │
    │ - failed:   失败（超时或条件不可达成）                            │
    │                                                                  │
    │ locked → ready 可自动触发（当 start_total_days 到达时），          │
    │ 也可手动触发（用户/系统调用解锁）。                                │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 前置条件系统 ────────────────────────────────────────────────────│
    │ prerequisite_quests + prerequisite_events 实现任务链：             │
    │   任务 A（找钥匙）→ 任务 B（开门）→ 任务 C（取宝物）              │
    │ 只有当所有前置任务都 completed 时，当前任务才能从 locked→ready。   │
    │ 前置事件同理——需要某些事件被 resolved 后任务才解锁。              │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 时间触发机制 ────────────────────────────────────────────────────│
    │ start_total_days 连接任务系统和时间系统：                          │
    │ 当 StoryCalendar.total_days >= start_total_days 时，              │
    │ 任务自动从 locked 变为 ready。                                    │
    │ 这使得"三天后，一个神秘人会出现"这类时间触发任务成为可能。          │
    │ 系统在每次时间推进时自动检查所有等待中的任务。                      │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 奖励系统 ────────────────────────────────────────────────────────│
    │ rewards 字段存储完成任务的奖励（JSON 数组格式）：                  │
    │   [{"type": "item", "id": "xxx"}, {"type": "xp", "value": 100}]  │
    │ 任务完成后，系统会根据 rewards 自动执行奖励逻辑。                    │
    │ 奖励系统为未来扩展预留（当前版本主要跟踪进度，奖励由作者自行处理）。 │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "quests"

    id = Column(String, primary_key=True)            # 任务唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 任务名称（如"寻找灵药""拜入师门"）
    description = Column(Text)                        # 任务描述（详细说明任务目标和背景）
    type = Column(String)                             # 任务类型（如 main=主线, side=支线, daily=日常, hidden=隐藏）
    status = Column(String, default="locked")         # 状态：locked=锁定, ready=就绪, active=进行中, completed=已完成, failed=已失败
    prerequisite_quests = Column(Text)                # 前置任务 ID 列表（JSON 数组，所有前置任务必须 completed 后此任务才解锁）
    prerequisite_events = Column(Text)                # 前置事件 ID 列表（JSON 数组，所有前置事件必须 resolved 后此任务才解锁）
    start_time = Column(Text)                         # 开始时间（故事内时间的自由文本描述，如"第三章""三天后"，用于前端展示）
    start_total_days = Column(Integer)                 # 开始总天数（数字，与 StoryCalendar.total_days 对齐。到达后自动 locked→ready）
    deadline = Column(Text)                           # 截止时间（故事内时间的自由文本描述，如"五章之内"，用于前端展示和 LLM 感知）
    related_location_id = Column(String)              # 关联场景 ID（任务发生的主要场景，指向 Location.id）
    related_characters = Column(Text)                 # 关联角色 ID 列表（JSON 数组，指向 Character.id，任务涉及的角色）
    rewards = Column(Text)                            # 奖励列表（JSON 数组，如 [{"type":"item","id":"xxx"}, {"type":"xp","value":100}]）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Event(Base):
    """
    事件表 — 剧情事件系统

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 存储故事中发生的各种事件。事件是推动剧情的核心机制                   │
    │ ——不同于章节（用户主动写的），事件可以自动触发。                    │
    │ 事件可以改变角色状态、解锁场景、触发任务等。                        │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 事件 vs 任务 ────────────────────────────────────────────────────│
    │ 事件（Event）：被动发生的，自动触发的剧情节点                      │
    │  例："三年之约到了，神秘人出现在村口"                              │
    │ 任务（Quest）：主动完成的，需要角色去执行的目标                     │
    │  例："去村口见神秘人，接受试炼"                                    │
    │ 两者可以联动：事件触发→解锁任务；任务完成→触发新事件               │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 触发方式（三种） ────────────────────────────────────────────────│
    │ 1. 时间触发：trigger_total_days 到达时自动触发                     │
    │    （如"故事开始后的第 100 天，天降异象"）                         │
    │ 2. 位置触发：角色到达 trigger_location_id 时触发                    │
    │    （如"当主角踏入王宫，遇刺事件发生"）                            │
    │ 3. 条件触发：trigger_conditions 中的条件满足时触发                  │
    │    （如{"quest_completed":"xxx", "character_present":"yyy"}）      │
    │ 三种触发方式可以组合使用。                                          │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 状态流转 ────────────────────────────────────────────────────────│
    │ pending(待触发) → active(进行中) → resolved(已解决)                │
    │                                    ↘ abandoned(已放弃)            │
    │ - pending:   条件未满足，等待触发                                  │
    │ - active:    已触发，正在影响剧情                                   │
    │ - resolved:  事件影响结束，剧情已推进                               │
    │ - abandoned: 事件被忽略或跳过                                       │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 可见性 ──────────────────────────────────────────────────────────│
    │ visibility 控制事件在 LLM 上下文中的可见范围：                      │
    │ - public: 公开可见，LLM 可主动查询                                  │
    │ - restricted: 受限可见，仅特定条件下才告知 LLM                      │
    │ 用于实现"暗线"——LLM 不知情但系统知道的事件，符合条件时才揭示。       │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "events"

    id = Column(String, primary_key=True)            # 事件唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 事件名称（如"天降异象""城主遇刺"）
    description = Column(Text)                        # 事件描述（详细说明事件内容和影响）
    type = Column(String)                             # 事件类型（如 disaster=天灾, political=政治, battle=战斗, discovery=发现, ceremony=仪式）
    status = Column(String, default="pending")        # 状态：pending=待触发, active=进行中, resolved=已解决, abandoned=已放弃
    trigger_time = Column(Text)                       # 触发时间（故事内时间的自由文本描述，如"三年之约到期时"，用于前端展示）
    trigger_total_days = Column(Integer)               # 触发总天数（精确数值，与 StoryCalendar.total_days 对齐。到达此天数时自动 pending→active）
    trigger_location_id = Column(String)              # 触发场景 ID（角色到达此场景时触发事件，指向 Location.id）
    trigger_conditions = Column(Text)                 # 触发条件（JSON 格式，可组合多个条件，如 {"min_chapter":3, "quest_completed":"xxx"}）
    visibility = Column(String, default="public")     # 可见性：public=公开（LLM 可查）, restricted=受限（条件满足后才可见）
    related_characters = Column(Text)                 # 关联角色 ID 列表（JSON 数组，指向 Character.id，事件涉及的角色）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class LocationConnection(Base):
    """
    场景连通性表 — 路径图数据

    ┌─ 作用 ────────────────────────────────────────────────────────────│
    │ 定义场景之间的移动路径。有了这张表，系统就能知道"从 A 到 B         │
    │ 需要多久""有哪些路可以走"，支持 LLM 和用户进行寻路规划。           │
    │ 可以理解为游戏地图中的"道路连接"数据。                             │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 重要区分：父子关系 vs 连通关系 ──────────────────────────────────│
    │ 场景间有两种不同性质的关系，分别用不同表管理：                     │
    │                                                                  │
    │ Location.parent_id（父子关系）：                                  │
    │   表示"包含"关系，如"王宫"在"王城"内                               │
    │   用于层级展示和归属判断                                           │
    │                                                                  │
    │ LocationConnection（连通关系）：                                  │
    │   表示"可以走过去"的关系，如"青石村"到"青云宗"有路                 │
    │   用于路径计算和旅行时间估算                                       │
    │                                                                  │
    │ 两者没有冲突，一个场景既可以有父子关系，也可以有连通关系。          │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 寻路场景 ────────────────────────────────────────────────────────│
    │ 应用层可以通过这张表构建场景图（Graph），使用 BFS/Dijkstra 寻路：   │
    │ 1. 查询所有连接，构建邻接表                                         │
    │ 2. 从起点到终点进行寻路                                            │
    │ 3. 累计 travel_time 得到总路程                                      │
    │ 4. 检查 conditions 判断是否有通行权限                                │
    │ 例如："从青石村到青云宗" → 找到路径 → 需要 1 天 → 无通行限制      │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 通行条件 ────────────────────────────────────────────────────────│
    │ conditions 字段（JSON 格式）定义通行的额外要求：                    │
    │   {"required_item":"xxx", "required_quest":"yyy"}                 │
    │ 比如"需要钥匙才能打开密道"，或者"需要完成任务才能解锁传送阵"。      │
    │ 如果没有通行限制，conditions 为 None。                              │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "location_connections"

    id = Column(String, primary_key=True)            # 连接唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    from_location_id = Column(String, nullable=False) # 起始场景 ID（路径的起点，指向 Location.id）
    to_location_id = Column(String, nullable=False)   # 目标场景 ID（路径的终点，指向 Location.id）
    travel_time = Column(Integer, default=1)          # 通行耗时（默认单位：天。如 1=1天路程，0=同一场景内移动）
    conditions = Column(Text)                         # 通行条件（JSON 格式，如 {"required_item":"xxx"}，None 表示无条件通行）
    bidirectional = Column(Boolean, default=True)     # 是否双向连通（True=可从 from→to 也可从 to→from，False=单向，如"只能跳下悬崖不能爬回来"）
    created_at = Column(DateTime, server_default=func.now())


class FeatureGroupFeature(Base):
    """
    特征组-特征关联表 — 多对多关联

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 实现特征组（definition_type=group）和特征（definition_type=feature）│
    │ 之间的多对多关系。                                                  │
    │ 如果没有这张表，一个特征只能属于一个分组（通过 parent_id）。          │
    │ 有了这张表，一个特征可以同时出现在多个分组中。                       │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 为什么需要多对多？ ──────────────────────────────────────────────│
    │ 因为特征组本质上是"视图"或"标签"，而不是严格的树形分类。            │
    │ 例如"姓名"这个特征，既属于"基础信息"组，也属于"外貌"组              │
    │（因为介绍一个人时，两个场景都可能需要展示姓名）。                    │
    │ 对比：FeatureDefinition.parent_id 是严格的树形归属                  │
    │       FeatureGroupFeature 是灵活的标签关联                          │
    │ 两者共存，适配不同的业务场景。                                      │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 数据流 ──────────────────────────────────────────────────────────┐
    │ 用户在前端创建特征组 → 创建 feature_definitions (type=group)       │
    │ 用户创建特征 → 创建 feature_definitions (type=feature)             │
    │ 用户将特征拖入组 → 创建 feature_group_features 记录               │
    │ 前端展示时：先查组 → 再查 group_features → 得到特征列表             │
    │ 批量导入时：feature_groups 中的嵌套结构自动展开为此表               │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 索引策略 ────────────────────────────────────────────────────────┐
    │ - idx_group_lookup: 按 group_id 查，快速获取某个组下的所有特征      │
    │ - idx_feature_group_lookup: 按 feature_id 查，快速获取特征属于哪些组 │
    │ - idx_group_feature_unique: 唯一约束，防止同一个特征被重复加入同组  │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "feature_group_features"
    __table_args__ = (
        Index('idx_group_lookup', 'group_id'),
        Index('idx_feature_group_lookup', 'feature_id'),
        Index('idx_group_feature_unique', 'group_id', 'feature_id', unique=True),
    )

    id = Column(String, primary_key=True)            # 关联唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    group_id = Column(String, nullable=False)         # 特征组 ID（关联 FeatureDefinition.id）
    feature_id = Column(String, nullable=False)       # 特征 ID（关联 FeatureDefinition.id）
    sort_order = Column(Integer, default=0)           # 在组内的排序序号
    created_at = Column(DateTime, server_default=func.now())


# ═══════════════════════════════════════════════════════════════════════
#  时间管理模块模型（2026-06-24 新增）
# ═══════════════════════════════════════════════════════════════════════
#
# 时间管理系统让作者可以为故事自定义时间体系——修仙世界的"纪元/年/月/日/时辰"、
# 科幻世界的"银河历/星历年/标准月/标准日"，都可以通过以下 7 张表实现。
#
# 核心设计思路：
#   1. 时间单位（TimeUnit）定义"时间长什么样"——有几层？每层叫什么？怎么换算？
#   2. 故事日历（StoryCalendar）记录"现在是什么时间"——当前各层级的值
#   3. total_days 是唯一运算基准——所有时间计算都转成天数，避免跨单位换算的复杂性
#   4. 其他表（ChapterTimeline/CharacterTimeState/SeasonConfig/NPCSchedule/
#      TimeCheckpoint）从不同维度关联时间，构成完整的时间管理生态
#
# 数据流：
#   用户配置时间模板 → 生成 TimeUnit 定义 → 创建 StoryCalendar →
#   章节生成时写入 ChapterTimeline → 时间推进时更新 CharacterTimeState →
#   按时间过滤 NPCSchedule → 按时间触发 Quest/Event
#
# 预设模板（5种）：
#   - 简单：年/月/日（适合现当代）
#   - 标准：年/月/日/时段（适合通用）
#   - 历史：朝代/年号/年/月/日（适合历史）
#   - 修仙：纪元/年/月/日/时段（适合仙侠）
#   - 科幻：星系纪元/星历/月/日/时段（适合科幻）

class TimeUnit(Base):
    """
    时间单位定义表 — 自定义时间体系的"骨架"

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 定义故事世界的时间体系结构。不同的故事类型需要不同的时间体系：      │
    │ - 修仙故事：纪元→年→月→日→时辰                                      │
    │ - 科幻故事：银河纪→星历→月→标准日→轮班                           │
    │ - 历史故事：朝代→年号→年→月→日→更                                │
    │ 这张表让用户可以完全自定义这些层级，而不是硬编码在代码中。          │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 层级结构 ────────────────────────────────────────────────────────│
    │ 通过 parent_id 自引用形成树形层级（最多 6 级）：                    │
    │   纪元 (parent_id=NULL)                                            │
    │     └── 年 (parent_id=纪元的 ID)                                   │
    │           └── 月 (parent_id=年的 ID)                               │
    │                 └── 日 (parent_id=月的 ID)                         │
    │                       └── 时段 (parent_id=日的 ID)                 │
    │ order_index 控制同层级的排序。                                     │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 类型说明 ────────────────────────────────────────────────────────│
    │ type 字段使用预定义的 6 种系统类型（不是自由字符串）：              │
    │ - era:    纪元/年号（最顶层，如"洪武""银河纪 3期"）                │
    │ - year:   年                                                        │
    │ - season: 季节（如春/夏/秋/冬，或雨季/旱季）                       │
    │ - month:  月（可以是 1-12，也可以是自定义的"星月""血月"等）        │
    │ - day:    日（通常是 1-30 的数字）                                  │
    │ - period: 时段（一天内的细分，如"早上/中午/下午/晚上/深夜"）       │
    │ 这些类型对应 StoryCalendar 中的同名字段。                           │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 特殊字段 ────────────────────────────────────────────────────────│
    │ - conversion_factor: 与上一级单位的换算关系。如月→年换算为 12。     │
    │   用于在单位之间进行数学转换（虽然系统最终都用 total_days 运算）。   │
    │ - values: 枚举值的 JSON 数组。当单位的取值不是连续数字时使用。     │
    │   如 season 的 ["春","夏","秋","冬"]，或 period 的时段名称。       │
    │ - is_required: 此层级是否必须填写。如"日"通常是必需的，"时段"可选。 │
    │ - default_value: 此层级的默认值。如新建故事时默认"晨"时段。        │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "time_units"

    id = Column(String, primary_key=True)            # 时间单位唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 单位名称（显示用，如"年""月""时辰""星历"）
    type = Column(String, nullable=False)             # 系统类型（固定值）：era/season/year/month/day/period（对应 StoryCalendar 字段名）
    description = Column(Text)                        # 单位描述（解释这个时间单位的含义和用法）
    parent_id = Column(String)                        # 父单位 ID（自引用，NULL=顶级单位。如"月"的父单位是"年"）
    order_index = Column(Integer, default=0)          # 同层级排序序号（控制层级展示顺序）
    conversion_factor = Column(Integer)               # 换算因子（转换成上一级单位的倍数。如 12 表示 12 月=1 年）
    values = Column(Text)                             # 枚举值（JSON 数组，如 season 的 ["春","夏","秋","冬"]；数字范围型单位不需要）
    is_required = Column(Boolean, default=False)      # 是否必填（True=此层级必须指定，False=可选。如"日"必填，"时段"可选）
    default_value = Column(String)                    # 默认值（新建故事时的初始值，如 period 默认为 "morning"）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class StoryCalendar(Base):
    """
    故事日历表 — 当前时间状态

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 记录故事当前的"时间位置"。每张故事有且仅有一条日历记录。            │
    │ 这是所有时间相关操作的入口点——推进时间、设置时间、查询"现在几点"。  │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ ★ total_days：唯一时间运算基准 ★ ───────────────────────────────│
    │ 这是整个时间管理系统的核心设计。为什么需要 total_days？              │
    │                                                                  │
    │ 问题：如果使用"年/月/日"做运算，跨单位计算非常麻烦。                │
    │ 例如"第 3 年 5 月 20 日 + 30 天"需要处理不同月份天数不同的问题。    │
    │ 在自定义时间体系中（如修仙界的"一月=45天"），这个问题更复杂。        │
    │                                                                  │
    │ 解决方案：引入 total_days 作为统一运算基准。                        │
    │ - 所有时间推进操作都转化为 total_days 的加减                        │
    │ - 所有时间比较（如"事件是否触发"）都比较 total_days                 │
    │ - year/month/day/period 只在展示时从 total_days 换算得到            │
    │ - 这避免了跨单位换算的复杂性，也兼容了任意自定义时间体系            │
    │                                                                  │
    │ 其他表通过以下字段与 total_days 对齐：                              │
    │ - Quest.start_total_days：任务开始天数                             │
    │ - Event.trigger_total_days：事件触发天数                           │
    │ - ChapterTimeline.start_total_days/end_total_days：章节起止天数    │
    │ - CharacterTimeState.total_days：角色快照时间点                    │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 时间字段说明 ────────────────────────────────────────────────────│
    │ era/year/season/month/day/period 这些字段是"显示层"的值，          │
    │ 用于格式化展示（如"洪武三年春三月十五日清晨"）。                    │
    │ 它们的单位和取值范围由 TimeUnit 表定义。                            │
    │ 设置值时，应用层会同时更新对应的 total_days。                       │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 特殊时段 ────────────────────────────────────────────────────────│
    │ special_periods 定义非常规时段，如"月圆之夜""血月降临"。            │
    │ 这些时段不在 TimeUnit 的标准 period 中，但会影响场景开放和 NPC 行为。│
    │ 系统会检查当前 total_days 是否落在特殊时段中。                      │
    │ 格式：[{"name":"月圆之夜","start_days":100,"end_days":101}]        │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "story_calendar"

    id = Column(String, primary_key=True)            # 日历记录唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False, unique=True)  # 所属故事 ID（unique=True 保证每个故事只有一条日历记录）
    era = Column(String)                            # 纪元/年号（如"洪武""银河纪 3 期"，由 TimeUnit.type=era 定义）
    year = Column(Integer, default=1)                # 年份（数字，由 TimeUnit.type=year 定义范围和格式）
    season = Column(String)                         # 季节（字符串，取值来自 TimeUnit.type=season 的 values 枚举，如"春""夏"）
    month = Column(Integer)                         # 月份（数字，由 TimeUnit.type=month 定义范围，如 1-12 或 1-30）
    day = Column(Integer, default=1)                 # 日期（数字，由 TimeUnit.type=day 定义范围）
    period = Column(String, default="morning")       # 时段（字符串，取值来自 TimeUnit.type=period 的 values，如"早上""中午"）
    total_days = Column(Integer, default=1)          # ★ 总天数（唯一时间运算基准。所有时间计算都基于此字段）★
    time_description = Column(Text)                  # 自由时间描述（如"一个秋天的黄昏，天边泛着血色"，供 LLM 直接使用）
    current_chapter = Column(Integer, default=0)     # 当前章节号（记录故事进行到第几章，用于上下文构建时快速定位）
    special_periods = Column(Text)                    # 特殊时段定义（JSON 数组，如 [{"name":"月圆之夜","start_days":100,"end_days":101}]）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class ChapterTimeline(Base):
    """
    章节时间线表 — 每章的时间范围

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 记录每个章节的起止时间。有了这张表，就能知道"第一章讲了哪几天的事"、  │
    │ "第二章和第三章之间跳过了多少天"等时间线信息。                       │
    │ 这是时间线视图页面和时间一致性检查的核心数据来源。                   │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 双时间点设计 ────────────────────────────────────────────────────│
    │ 使用 start_* + end_* 两组字段表示时间范围而非单个时间点：           │
    │ - start_total_days：章节开始时的总天数                              │
    │ - end_total_days：章节结束时的总天数                                │
    │ - days_span = end_total_days - start_total_days（时间跨度）         │
    │                                                                  │
    │ 这样设计的好处：                                                   │
    │ - 支持时间跳跃（如"三年后"：start=100, end=1195, span=1095）       │
    │ - 支持闪回（如"回忆十年前"：flashback 标记）                        │
    │ - 支持多天章节（如"为期三天的比武大会"：span=3）                    │
    │ - 直观统计故事的时间跨度总计                                        │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 状态说明 ────────────────────────────────────────────────────────│
    │ status 字段：                                                     │
    │ - provisional: 临时时间（AI 初步推断的时间范围，可能不精确）         │
    │ - confirmed: 已确认时间（用户或系统确认的精确时间范围）              │
    │ 章节刚生成时通常为 provisional，用户可在时间线视图中手动确认。       │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 与其他表的关联 ──────────────────────────────────────────────────│
    │ - chapter_id → Chapter.id（关联具体章节）                          │
    │ - chapter_number：冗余字段，方便查询时不需要 JOIN chapters 表      │
    │ - time_summary：自由文本摘要（如"从春天到夏天，共 90 天"）         │
    │   供 LLM 在上下文中快速了解时间跨度                                 │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "chapter_timelines"

    id = Column(String, primary_key=True)            # 时间线记录唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    chapter_id = Column(String, nullable=False)       # 关联章节 ID（指向 Chapter.id）
    chapter_number = Column(Integer, nullable=False)  # 章节号（冗余字段，避免查询时 JOIN）

    # ── 开始时间 ──
    start_era = Column(String)                        # 开始纪元/年号
    start_year = Column(Integer)                      # 开始年份
    start_season = Column(String)                     # 开始季节
    start_month = Column(Integer)                     # 开始月份
    start_day = Column(Integer)                       # 开始日期
    start_period = Column(String)                     # 开始时段的时段
    start_total_days = Column(Integer)                # 开始总天数（故事开始后的第 N 天）

    # ── 结束时间 ──
    end_era = Column(String)                          # 结束纪元/年号
    end_year = Column(Integer)                        # 结束年份
    end_season = Column(String)                       # 结束季节
    end_month = Column(Integer)                       # 结束月份
    end_day = Column(Integer)                         # 结束日期
    end_period = Column(String)                       # 结束时段
    end_total_days = Column(Integer)                  # 结束总天数

    # ── 时间跨度 ──
    days_span = Column(Integer, default=0)            # 时间跨度（天，= end_total_days - start_total_days。0 表示发生在同一天）
    time_summary = Column(Text)                       # 时间摘要（自然语言描述，如"从春天到秋天，共 180 天"）
    status = Column(String, default="provisional")    # 状态：provisional=临时的（AI 推断）, confirmed=已确认（用户审核）

    created_at = Column(DateTime, server_default=func.now())  # 注意：此表没有 updated_at，因为时间线记录创建后不修改


class CharacterTimeState(Base):
    """
    角色时间状态表 — 角色在不同时间点的快照

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 记录角色在特定时间点的状态快照：在哪里、多少岁、状态如何。          │
    │ 有了这些历史快照，系统可以回答"三年前林远在哪里"这类时间问题。     │
    │ 这是实现角色年龄自动追踪和时间一致性检查的基础。                    │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 快照机制 ────────────────────────────────────────────────────────│
    │ 每次章节生成后，系统自动为该章节涉及的角色创建一条时间状态记录。    │
    │ 这相当于"角色在这一刻的照片"：                                    │
    │ - 角色当前在哪个场景                                               │
    │ - 角色现在多少岁                                                   │
    │ - 角色的状态（受伤/中毒/正常等）                                   │
    │ - 自由文本描述（如"林远刚结束修炼，精神饱满"）                     │
    │                                                                  │
    │ 这样在后续章节中查询时，可以快速获取角色的完整轨迹。                │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 时间关联 ────────────────────────────────────────────────────────│
    │ - chapter_number：角色状态是在第几章记录的                          │
    │ - total_days：对应第几天（与 StoryCalendar.total_days 对齐）        │
    │ - era/year/season/month/day/period：完整的可读时间                  │
    │ 通过 total_days 可以与其他时间表（如 ChapterTimeline、Event）       │
    │ 进行关联查询。                                                     │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 典型查询场景 ────────────────────────────────────────────────────│
    │ LLM 工具 get_character_age ：查角色在指定时间点的年龄              │
    │   SELECT age FROM character_time_states                           │
    │   WHERE character_id=? AND total_days <= ?                        │
    │   ORDER BY total_days DESC LIMIT 1                                │
    │                                                                  │
    │ 时间线页面："展示林远在整个故事中的位置变化"                       │
    │   SELECT location_id, total_days FROM character_time_states       │
    │   WHERE character_id=? ORDER BY total_days                        │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "character_time_states"

    id = Column(String, primary_key=True)            # 状态快照唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    character_id = Column(String, nullable=False)     # 角色 ID（指向 Character.id）
    chapter_number = Column(Integer)                  # 记录时的章节号（方便按章节范围查询）
    total_days = Column(Integer)                      # 记录时的总天数（与 StoryCalendar.total_days 对齐）

    # ── 时间点（冗余存储，避免每次换算） ──
    era = Column(String)                              # 纪元/年号
    year = Column(Integer)                            # 年份
    season = Column(String)                           # 季节
    month = Column(Integer)                           # 月份
    day = Column(Integer)                             # 日期
    period = Column(String)                           # 时段

    # ── 角色状态 ──
    location_id = Column(String)                      # 角色所在场景 ID（指向 Location.id）
    age = Column(Integer)                             # 角色当时的年龄（自动计算，基于角色初始年龄 + 时间推移）
    status = Column(String)                           # 角色状态（如 normal=正常, injured=受伤, poisoned=中毒, cultivating=修炼中）
    description = Column(Text)                        # 状态描述（自由文本，描述角色的状态细节，如"刚经历了一场恶战，衣衫褴褛"）

    created_at = Column(DateTime, server_default=func.now())  # 注意：此表没有 updated_at，快照创建后不修改


class SeasonConfig(Base):
    """
    季节配置表 — 每个季节的天气/节日/描写参考

    ┌─ 作用 ────────────────────────────────────────────────────────────┐
    │ 为每个季节配置天气模式、节日事件和环境描写参考。                    │
    │ 这些配置让 LLM 在生成内容时能写出符合季节特征的文字。              │
    │ 例如春季多雨、夏季炎热、秋季萧瑟、冬季飘雪。                       │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 如何工作 ────────────────────────────────────────────────────────│
    │ 1. 用户（或预设模板）配置每个季节的数据                            │
    │ 2. 系统根据 StoryCalendar 的当前时间确定是什么季节                  │
    │ 3. lightweight_builder 把季节信息注入 System Prompt                │
    │ 4. LLM 在写作时参考这些数据生成符合季节的内容                      │
    │ 5. LLM 也可通过 get_season_info 工具主动查询当前季节详情            │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 字段说明 ────────────────────────────────────────────────────────│
    │ weather: JSON 数组，描述这个季节的典型天气                          │
    │   如 ["晴","多云","细雨","雷阵雨","台风"] — LLM 可随机选取         │
    │                                                                  │
    │ festivals: JSON 数组，定义这个季节中的节日                          │
    │   如 [{"name":"春祭","day":15,"description":"全城祭祀"}，"desc":...]│
    │   节日可以在时间配置页中自动生成系统提示                            │
    │                                                                  │
    │ descriptions: JSON 数组，环境描写的参考文本片段                    │
    │   如 ["桃花盛开，满山遍野的粉色","春风拂面，带着泥土的芬芳"]       │
    │   LLM 可直接使用或参考这些描写                                     │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 与 TimeUnit 的关系 ─────────────────────────────────────────────│
    │ season 字段的值必须对应 TimeUnit 中 type=season 的 units。         │
    │ 如果故事的时间体系中没有"季节"层级，此表可以不使用。                │
    │ order_index 控制季节在列表中的显示顺序（春=1，夏=2，秋=3，冬=4）。  │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "season_configs"

    id = Column(String, primary_key=True)            # 季节配置唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    season = Column(String, nullable=False)           # 季节名称（与 TimeUnit.type=season 的 values 对应，如 "春""夏""秋""冬"）
    order_index = Column(Integer, default=0)          # 排序序号（控制春夏秋冬的显示顺序）
    weather = Column(Text)                            # 典型天气列表（JSON 数组，如 ["晴","多云","细雨"]，LLM 用于天气描述生成）
    festivals = Column(Text)                          # 节日事件列表（JSON 数组，如 [{"name":"春祭","day":15,"desc":"..."}]）
    descriptions = Column(Text)                       # 环境描写参考（JSON 数组，如 ["桃花盛开"]，LLM 直接参考的描写素材）
    created_at = Column(DateTime, server_default=func.now())  # 注意：此表没有 updated_at


class NPCSchedule(Base):
    """
    NPC 日程表 — 连接时间 + 角色 + 场景

    ╔══════════════════════════════════════════════════════════════════╗
    ║            ★ 核心设计模式：时间-角色-场景 三角连接 ★              ║
    ║                                                                  ║
    ║   这张表是时间管理模块和角色/场景模块的"交汇点"。                  ║
    ║   它回答一个简单但关键的问题：                                    ║
    ║   "现在是早上，在青石村，哪些 NPC 在这里？他们在做什么？"         ║
    ║                                                                  ║
    ║   三个核心字段构成三角关系：                                      ║
    ║   ┌────────────┐                                                 ║
    ║   │   character_id  ───→ 谁？                                    ║
    ║   │   location_id    ───→ 在哪？                                 ║
    ║   │   time_period    ───→ 什么时候？                             ║
    ║   └────────────┘                                                 ║
    ║                                                                  ║
    ║   示例：                                                         ║
    ║   "林远"  "练武场"  "早上"  "练习剑法"                          ║
    ║   "林远"  "食堂"    "中午"  "吃午饭"                              ║
    ║   "林远"  "宿舍"    "晚上"  "休息"                                ║
    ╚══════════════════════════════════════════════════════════════════╝

    ┌─ 在上下文构建中的作用 ────────────────────────────────────────────│
    │ NPCSchedule 是上下文按需加载架构中的关键过滤层：                    │
    │                                                                  │
    │ System Prompt 中的"当前可用角色"段 =                               │
    │   NPCSchedule × StoryCalendar（当前时段）× Location（当前场景）     │
    │                                                                  │
    │ 具体流程：                                                         │
    │ 1. lightweight_builder 获取 StoryCalendar 的当前时段               │
    │ 2. 获取当前场景及其子场景的所有 location_id                        │
    │ 3. 查询 NPCSchedule：WHERE time_period=当前时段                   │
    │    AND location_id IN (当前场景及其子场景)                          │
    │ 4. 结果注入 System Prompt 的"当前可用角色"段                       │
    │ 5. LLM 无需调用工具就知道"谁在这里"                                  │
    │                                                                  │
    │ 这样 LLM 写出来的内容天然符合角色的日常行为规律。                    │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 字段说明 ────────────────────────────────────────────────────────│
    │ - unlock_condition：条件解锁（如"需要完成某个任务后，NPC 才会出现"）│
    │ - day_type：区分工作日/周末/特定日，适应不同日子的不同安排          │
    │ - activity：自由文本描述 NPC 正在做什么，直接供 LLM 使用            │
    │ 一条记录 = 一个 NPC 在一个时段在一个地点的活动                      │
    │ 一个 NPC 通常有 3-5 条记录覆盖一天的不同时段                       │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "npc_schedules"

    id = Column(String, primary_key=True)             # 日程条目唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)          # 所属故事 ID
    character_id = Column(String, nullable=False)      # NPC 角色 ID（指向 Character.id）
    location_id = Column(String)                       # 所在场景 ID（指向 Location.id。None 表示"不在任何已知场景"）
    time_period = Column(String, nullable=False)       # 时段（取值来自 TimeUnit.type=period 的 values，如"早上""中午""下午""晚上""深夜"）
    activity = Column(String)                          # 活动描述（自由文本，如"练习剑法""在茶馆喝茶""巡逻城墙"）
    unlock_condition = Column(Text)                    # 解锁条件（JSON 格式，条件满足后此日程条目才生效。None=始终可用）
    day_type = Column(String, default="daily")         # 日期类型：daily=每日（默认）, weekend=周末, specific=特定日（需配合日期条件）
    created_at = Column(DateTime, server_default=func.now())  # 注意：此表没有 updated_at，日程变更通常通过新建/删除实现


class TimeCheckpoint(Base):
    """
    时间检查点表 — 闪回/时间跳跃后恢复用

    ┌─ 作用 ────────────────────────────────────────────────────────────│
    │ 在时间跳跃或闪回叙事前保存当前时间状态，供后续恢复。                │
    │ 就像游戏中的"存档点"——在尝试不同时间线之前保存，随时可以回来。      │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 使用场景 ────────────────────────────────────────────────────────│
    │ 场景 1 — 闪回叙事：                                               │
    │   当前是"第 50 章，total_days=1000"                               │
    │   创建检查点"闪回前" → 设置时间到"第 10 章，total_days=200"       │
    │   写闪回章节 → 恢复检查点"闪回前" → 回到 total_days=1000          │
    │                                                                  │
    │ 场景 2 — 时间线分支探索：                                         │
    │   保存检查点"选择前" → 测试"选择 A"的剧情                          │
    │   恢复检查点 → 重新选择 B                                         │
    │                                                                  │
    │ 场景 3 — 手动时间操作保护：                                       │
    │   在手动推进时间前自动保存检查点，用户可以"撤销"操作               │
    └───────────────────────────────────────────────────────────────────┘

    ┌─ 数据存储 ────────────────────────────────────────────────────────│
    │ 一条检查点记录 = 一个完整的时间快照：                              │
    │ - label：可读标签（如"闪回前""选择分支A前"）                      │
    │ - total_days：总天数（恢复时的核心运算值）                         │
    │ - era/year/season/month/day/period：各层级的具体值                │
    │   冗余存储，恢复时直接设置，无需换算                              │
    │ - chapter_number：创建时的章节号，帮助定位上下文                   │
    └───────────────────────────────────────────────────────────────────┘
    """
    __tablename__ = "time_checkpoints"

    id = Column(String, primary_key=True)            # 检查点唯一标识（UUID 字符串）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    label = Column(String, nullable=False)            # 检查点标签（如"闪回前""时间跳跃前""选择分支 A 前"——用户可识别的名称）
    era = Column(String)                              # 保存时的纪元/年号
    year = Column(Integer)                            # 保存时的年份
    season = Column(String)                           # 保存时的季节
    month = Column(Integer)                           # 保存时的月份
    day = Column(Integer)                             # 保存时的日期
    period = Column(String)                           # 保存时的时段
    total_days = Column(Integer)                      # 保存时的总天数（恢复时的核心运算基准）
    chapter_number = Column(Integer)                  # 创建时的章节号（用于在时间线视图中标注检查点位置）
    created_at = Column(DateTime, server_default=func.now())  # 注意：此表没有 updated_at
