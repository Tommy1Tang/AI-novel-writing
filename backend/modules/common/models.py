"""
数据模型定义模块

本模块定义了 AI 故事编写引擎的所有 SQLAlchemy 数据模型，对应 SQLite 数据库中的表结构。

模型清单：
- Story              故事表（主实体）
- Chapter            章节表
- Character          角色表
- Location           场景表（支持层级结构）
- Item               物品表（支持角色/场景持有）
- FeatureDefinition  特征定义表（动态属性配置）
- EntityFeature      实体特征值表（动态属性值）
- CharacterRelationship 角色关系表
- CharacterMemory    角色记忆表
- WritingRule        写作规则表
- Foreshadow         伏笔表
- Quest              任务表
- Event              事件表
- LocationConnection 场景连通性表

数据库架构说明：
- 每个故事拥有独立的 SQLite 数据库（data/stories/{story_id}/story.db）
- 通用字段：id（UUID 主键）、story_id（故事归属）、created_at/updated_at（时间戳）
- JSON 字段：使用 Text 类型存储 JSON 字符串，应用层负责序列化/反序列化
"""

from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.sql import func
from modules.common.database import Base


class Story(Base):
    """
    故事表

    存储故事的基本信息，是整个系统的核心实体。
    故事的详细数据（章节、角色等）存放在独立的故事数据库中。

    对应路径：data/stories/{id}/story.db
    """
    __tablename__ = "stories"

    id = Column(String, primary_key=True)           # 故事唯一标识（UUID）
    name = Column(String, nullable=False)            # 故事名称
    description = Column(Text)                       # 故事简介
    status = Column(String, default="active")        # 状态：active=活跃, archived=归档, deleted=已删除
    created_at = Column(DateTime, server_default=func.now())   # 创建时间
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())  # 更新时间


class Chapter(Base):
    """
    章节表

    存储故事的章节内容，包括正文、摘要、大纲等。
    章节状态流转：draft → saved → published

    与向量存储配合：章节保存后会自动索引到 ChromaDB 用于语义检索。
    """
    __tablename__ = "chapters"

    id = Column(String, primary_key=True)           # 章节唯一标识（UUID）
    story_id = Column(String, nullable=False)        # 所属故事 ID
    chapter_number = Column(Integer, nullable=False) # 章节序号（从 1 开始）
    title = Column(String)                           # 章节标题
    content = Column(Text)                           # 章节正文内容
    summary = Column(Text)                           # 章节摘要（由 LLM 自动生成）
    outline = Column(Text)                           # 章节大纲
    status = Column(String, default="draft")         # 状态：draft=草稿, saved=已保存, published=已发布
    word_count = Column(Integer, default=0)          # 字数统计
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Character(Base):
    """
    角色表

    存储故事中的角色信息。角色类型分为：
    - protagonist: 主角（每个故事最多一个，用于构建上下文）
    - npc: 非玩家角色

    角色的动态属性通过 EntityFeature 表存储（如年龄、能力值等）。
    角色状态流转：active → inactive / departed / dead
    """
    __tablename__ = "characters"

    id = Column(String, primary_key=True)           # 角色唯一标识（UUID）
    story_id = Column(String, nullable=False)        # 所属故事 ID
    name = Column(String, nullable=False)            # 角色名称
    type = Column(String, nullable=False)            # 类型：protagonist=主角, npc=NPC
    description = Column(Text)                       # 角色描述
    system_prompt = Column(Text)                     # 角色专属的系统提示词（用于 LLM 角色扮演）
    status = Column(String, default="active")        # 状态：active=活跃, inactive=不活跃, departed=离开, dead=死亡
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Location(Base):
    """
    场景表

    存储故事中的场景信息，支持层级结构（父子场景）。
    例如：王国 → 王城 → 王宫 → 王座大厅

    场景的动态属性通过 EntityFeature 表存储。
    """
    __tablename__ = "locations"

    id = Column(String, primary_key=True)            # 场景唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 场景名称
    parent_id = Column(String)                        # 父场景 ID（None 表示顶级场景）
    description = Column(Text)                        # 场景描述
    type = Column(String)                             # 场景类型（如 city, dungeon, forest 等）
    open_hours = Column(Text)                         # 开放时间（JSON 格式）
    open_periods = Column(Text)                       # 开放时段（JSON 数组，如 ["晚上","深夜"]）
    unlock_condition = Column(Text)                   # 解锁条件（人类可读描述）
    is_unlocked = Column(Boolean, default=True)       # 是否已解锁（初始场景默认解锁）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Item(Base):
    """
    物品表

    存储故事中的物品信息。物品可以被角色或场景持有。
    通过 holder_id 和 holder_type 字段记录当前持有者。

    物品的动态属性通过 EntityFeature 表存储。
    """
    __tablename__ = "items"

    id = Column(String, primary_key=True)            # 物品唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 物品名称
    description = Column(Text)                        # 物品描述
    type = Column(String)                             # 物品类型（如 weapon, armor, potion 等）
    holder_id = Column(String)                        # 持有者 ID
    holder_type = Column(String)                      # 持有者类型：character=角色, location=场景
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class FeatureDefinition(Base):
    """
    特征定义表

    定义角色、场景、物品的动态属性结构。采用 EAV（Entity-Attribute-Value）模式，
    允许用户自定义任意属性而无需修改数据库表结构。

    定义类型：
    - group: 特征分组（如「基础信息」、「外貌」、「能力」）
    - feature: 具体特征（如「姓名」、「年龄」、「武功境界」）

    数据类型：
    - text: 文本
    - number: 数字
    - boolean: 布尔值
    - enum: 枚举（需在 config 中定义选项）
    - list: 列表
    """
    __tablename__ = "feature_definitions"

    id = Column(String, primary_key=True)            # 特征定义唯一标识
    story_id = Column(String, nullable=False)         # 所属故事 ID
    definition_type = Column(String, nullable=False)  # 类型：group=分组, feature=特征
    parent_id = Column(String)                        # 父级 ID（用于构建分组层级）
    name = Column(String, nullable=False)             # 特征名称
    description = Column(Text)                        # 特征描述
    applies_to = Column(Text)                         # 适用实体类型（JSON 数组：["character", "item", "location", "all"]）
    data_type = Column(String)                        # 数据类型：text, number, boolean, enum, list
    config = Column(Text)                             # 额外配置（JSON，如 enum 的选项列表）
    sort_order = Column(Integer, default=0)           # 排序序号
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class EntityFeature(Base):
    """
    实体特征值表

    存储实体（角色/场景/物品）的动态属性值。与 FeatureDefinition 配合使用，
    实现 EAV 模式的数据存储。

    示例：角色「林远」的「年龄」特征值为 18
    - entity_type: "character"
    - entity_id: "林远的 UUID"
    - feature_path: "feature_age"
    - feature_value: "18"（JSON 格式存储）

    性能优化：
    - 在 (entity_type, entity_id) 上建立复合索引，加速实体特征查询
    - 在 feature_path 上建立索引，加速特征值统计查询
    """
    __tablename__ = "entity_features"
    __table_args__ = (
        Index('idx_entity_lookup', 'entity_type', 'entity_id'),
        Index('idx_feature_lookup', 'feature_path'),
    )

    id = Column(String, primary_key=True)            # 特征值唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    entity_type = Column(String, nullable=False)      # 实体类型：character, item, location
    entity_id = Column(String, nullable=False)        # 实体 ID
    feature_path = Column(String, nullable=False)     # 特征路径（对应 FeatureDefinition.id）
    feature_value = Column(Text)                      # 特征值（JSON 格式存储）
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class CharacterRelationship(Base):
    """
    角色关系表

    存储两个角色之间的关系。关系是有向的（character_id_1 → character_id_2），
    但通常双向查询。

    关系类型示例：父子、师徒、恋人、敌对、朋友、同事等。
    """
    __tablename__ = "character_relationships"

    id = Column(String, primary_key=True)            # 关系唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    character_id_1 = Column(String, nullable=False)   # 角色 1 ID
    character_id_2 = Column(String, nullable=False)   # 角色 2 ID
    relationship_type = Column(String, nullable=False) # 关系类型（如 father, master, lover, enemy）
    description = Column(Text)                        # 关系描述
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class CharacterMemory(Base):
    """
    角色记忆表

    存储角色的重要记忆片段，用于构建角色的「记忆」上下文。
    记忆会通过向量化存储支持语义检索，帮助 LLM 生成符合角色记忆的内容。

    记忆状态流转：active → faded → forgotten
    - active: 活跃记忆，优先检索
    - faded: 淡忘记忆，低优先级
    - forgotten: 已遗忘，不再参与上下文构建
    """
    __tablename__ = "character_memories"

    id = Column(String, primary_key=True)            # 记忆唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    character_id = Column(String, nullable=False)     # 所属角色 ID
    content = Column(Text, nullable=False)            # 记忆内容
    tags = Column(Text)                               # 标签（JSON 数组，用于分类和检索）
    importance = Column(Integer, default=5)           # 重要性（1-10，越高越优先）
    status = Column(String, default="active")         # 状态：active=活跃, faded=淡忘, forgotten=遗忘
    created_chapter = Column(Integer)                 # 记忆产生的章节号
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class WritingRule(Base):
    """
    写作规则表

    存储故事的写作规则和约束条件，会在生成章节内容时注入到 LLM 的上下文中。
    规则按分类组织，支持启用/禁用。

    规则分类示例：
    - style: 文风规则（如「使用第三人称叙述」）
    - world: 世界观规则（如「修仙体系分为九个境界」）
    - character: 角色规则（如「主角性格坚毅，不轻易放弃」）
    - plot: 剧情规则（如「每三章设置一个高潮」）
    """
    __tablename__ = "writing_rules"

    id = Column(String, primary_key=True)            # 规则唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    category = Column(String, nullable=False)         # 规则分类
    name = Column(String, nullable=False)             # 规则名称
    description = Column(Text)                        # 规则描述
    content = Column(Text, nullable=False)            # 规则内容（Markdown 格式）
    is_active = Column(Boolean, default=True)         # 是否启用
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Foreshadow(Base):
    """
    伏笔表

    存储故事中的伏笔（未解之谜、悬念线索等），帮助 LLM 在后续章节中适时回收伏笔。

    伏笔状态流转：pending → ready → activated
    - pending: 已埋设，等待条件成熟
    - ready: 条件已满足，可以回收
    - activated: 已回收/揭示
    """
    __tablename__ = "foreshadows"

    id = Column(String, primary_key=True)            # 伏笔唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    chapter_created = Column(Integer)                 # 伏笔埋设的章节号
    content = Column(Text, nullable=False)            # 伏笔内容描述
    status = Column(String, default="pending")        # 状态：pending, ready, activated
    activation_conditions = Column(Text)              # 激活条件（JSON 格式）
    activation_chapter = Column(Integer)              # 伏笔回收的章节号
    related_characters = Column(Text)                 # 关联角色 ID 列表（JSON 数组）
    related_locations = Column(Text)                  # 关联场景 ID 列表（JSON 数组）
    result_quest_id = Column(String)                  # 回收后触发的任务 ID
    result_event_id = Column(String)                  # 回收后触发的事件 ID
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Quest(Base):
    """
    任务表

    存储故事中的任务系统，支持前置条件、截止时间、奖励等游戏化元素。

    任务状态流转：locked → ready → active → completed / failed
    - locked: 锁定，前置条件未满足
    - ready: 就绪，可以接受
    - active: 进行中
    - completed: 已完成
    - failed: 已失败
    """
    __tablename__ = "quests"

    id = Column(String, primary_key=True)            # 任务唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 任务名称
    description = Column(Text)                        # 任务描述
    type = Column(String)                             # 任务类型
    status = Column(String, default="locked")         # 状态：locked, ready, active, completed, failed
    prerequisite_quests = Column(Text)                # 前置任务 ID 列表（JSON 数组）
    prerequisite_events = Column(Text)                # 前置事件 ID 列表（JSON 数组）
    start_time = Column(Text)                         # 开始时间（故事内时间，自由文本描述）
    start_total_days = Column(Integer)                 # 开始总天数（与 StoryCalendar.total_days 对齐，到达后自动 locked→ready）
    deadline = Column(Text)                           # 截止时间（故事内时间，自由文本描述）
    related_location_id = Column(String)              # 关联场景 ID
    related_characters = Column(Text)                 # 关联角色 ID 列表（JSON 数组）
    rewards = Column(Text)                            # 奖励列表（JSON 数组）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Event(Base):
    """
    事件表

    存储故事中的事件，可以是定时触发或条件触发的剧情事件。
    事件可以影响任务状态、角色状态等。

    事件状态流转：pending → active → resolved / abandoned
    - pending: 待触发
    - active: 进行中
    - resolved: 已解决
    - abandoned: 已放弃
    """
    __tablename__ = "events"

    id = Column(String, primary_key=True)            # 事件唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    name = Column(String, nullable=False)             # 事件名称
    description = Column(Text)                        # 事件描述
    type = Column(String)                             # 事件类型
    status = Column(String, default="pending")        # 状态：pending, active, resolved, abandoned
    trigger_time = Column(Text)                       # 触发时间（故事内时间，自由文本描述）
    trigger_total_days = Column(Integer)               # 触发总天数（与 StoryCalendar.total_days 对齐的精确触发点）
    trigger_location_id = Column(String)              # 触发场景 ID
    trigger_conditions = Column(Text)                 # 触发条件（JSON 格式）
    visibility = Column(String, default="public")     # 可见性：public=公开, restricted=受限
    related_characters = Column(Text)                 # 关联角色 ID 列表（JSON 数组）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class LocationConnection(Base):
    """
    场景连通性表

    定义场景之间的连通关系，用于构建场景图和计算路径。
    支持单向和双向连通。

    示例：从「青石村」到「青云宗」需要 1 天路程
    - from_location_id: 青石村
    - to_location_id: 青云宗
    - travel_time: 1（天）
    - bidirectional: true（双向连通）
    """
    __tablename__ = "location_connections"

    id = Column(String, primary_key=True)            # 连接唯一标识（UUID）
    story_id = Column(String, nullable=False)         # 所属故事 ID
    from_location_id = Column(String, nullable=False) # 起始场景 ID
    to_location_id = Column(String, nullable=False)   # 目标场景 ID
    travel_time = Column(Integer, default=1)          # 旅行时间（默认单位：天）
    conditions = Column(Text)                         # 通行条件（JSON 格式，如需要特定物品或任务完成）
    bidirectional = Column(Boolean, default=True)     # 是否双向连通
    created_at = Column(DateTime, server_default=func.now())


class FeatureGroupFeature(Base):
    """
    特征组-特征关联表

    存储特征组和特征之间的多对多关系。
    一个特征可以同时属于多个特征组。

    使用场景：
    - 特征组「基础信息」包含特征：姓名、年龄、性别
    - 特征组「外貌」包含特征：姓名、身高、发色
    - 特征「姓名」同时属于「基础信息」和「外貌」两个组

    性能优化：
    - 在 group_id 上建立索引，加速查询特征组下的所有特征
    - 在 feature_id 上建立索引，加速查询特征所属的所有特征组
    - 在 (group_id, feature_id) 上建立唯一索引，防止重复绑定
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


# ═══════════════════════════════════════════════════════════════
#  时间管理模块模型（2026-06-24 新增）
# ═══════════════════════════════════════════════════════════════

class TimeUnit(Base):
    """时间单位定义表 — 用户可自定义时间单位（纪元/年/季/月/日/时段）"""
    __tablename__ = "time_units"

    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)           # era/year/season/month/day/period
    description = Column(Text)
    parent_id = Column(String)                      # 父单位 ID（NULL=顶级）
    order_index = Column(Integer, default=0)
    conversion_factor = Column(Integer)             # 转换因子（如 1年=12月）
    values = Column(Text)                           # 枚举值 JSON
    is_required = Column(Boolean, default=False)
    default_value = Column(String)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class StoryCalendar(Base):
    """故事日历表 — 记录故事当前时间状态（每故事唯一）"""
    __tablename__ = "story_calendar"

    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False, unique=True)
    era = Column(String)                            # 纪元/年号
    year = Column(Integer, default=1)
    season = Column(String)                         # 季节
    month = Column(Integer)
    day = Column(Integer, default=1)
    period = Column(String, default="morning")      # 时段
    total_days = Column(Integer, default=1)         # 总天数（唯一时间运算基准）
    time_description = Column(Text)                 # 自由时间描述
    current_chapter = Column(Integer, default=0)
    special_periods = Column(Text)                    # 特殊时段定义（JSON 数组）
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class ChapterTimeline(Base):
    """章节时间线表 — 记录每个章节的时间范围"""
    __tablename__ = "chapter_timelines"

    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    chapter_id = Column(String, nullable=False)
    chapter_number = Column(Integer, nullable=False)

    # 开始时间
    start_era = Column(String)
    start_year = Column(Integer)
    start_season = Column(String)
    start_month = Column(Integer)
    start_day = Column(Integer)
    start_period = Column(String)
    start_total_days = Column(Integer)

    # 结束时间
    end_era = Column(String)
    end_year = Column(Integer)
    end_season = Column(String)
    end_month = Column(Integer)
    end_day = Column(Integer)
    end_period = Column(String)
    end_total_days = Column(Integer)

    # 时间跨度
    days_span = Column(Integer, default=0)
    time_summary = Column(Text)
    status = Column(String, default="provisional")  # provisional=临时, confirmed=已确认

    created_at = Column(DateTime, server_default=func.now())


class CharacterTimeState(Base):
    """角色时间状态表 — 记录角色在特定时间的年龄/位置/状态"""
    __tablename__ = "character_time_states"

    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    character_id = Column(String, nullable=False)
    chapter_number = Column(Integer)
    total_days = Column(Integer)

    # 时间点
    era = Column(String)
    year = Column(Integer)
    season = Column(String)
    month = Column(Integer)
    day = Column(Integer)
    period = Column(String)

    # 角色状态
    location_id = Column(String)
    age = Column(Integer)
    status = Column(String)
    description = Column(Text)

    created_at = Column(DateTime, server_default=func.now())


class SeasonConfig(Base):
    """季节配置表 — 存储季节的天气/节日/描写参考"""
    __tablename__ = "season_configs"

    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    season = Column(String, nullable=False)
    order_index = Column(Integer, default=0)
    weather = Column(Text)      # JSON 数组
    festivals = Column(Text)     # JSON 数组
    descriptions = Column(Text)  # JSON 数组
    created_at = Column(DateTime, server_default=func.now())


class NPCSchedule(Base):
    """NPC 日程表 — 定义 NPC 在特定时段的行为和位置"""
    __tablename__ = "npc_schedules"

    id = Column(String, primary_key=True)             # 日程唯一标识（UUID）
    story_id = Column(String, nullable=False)          # 所属故事 ID
    character_id = Column(String, nullable=False)      # NPC 角色 ID
    location_id = Column(String)                       # 所在场景 ID
    time_period = Column(String, nullable=False)       # 时段：早上/中午/下午/晚上/深夜
    activity = Column(String)                          # 活动描述
    unlock_condition = Column(Text)                    # 解锁条件（满足后此日程条目激活）
    day_type = Column(String, default="daily")         # 日期类型：daily=每日, weekend=周末, specific=特定日
    created_at = Column(DateTime, server_default=func.now())


class TimeCheckpoint(Base):
    """时间检查点表 — 闪回/时间跳跃后恢复时间用"""
    __tablename__ = "time_checkpoints"

    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    label = Column(String, nullable=False)          # 检查点标签（如"闪回前"）
    era = Column(String)
    year = Column(Integer)
    season = Column(String)
    month = Column(Integer)
    day = Column(Integer)
    period = Column(String)
    total_days = Column(Integer)
    chapter_number = Column(Integer)                # 创建时的章节号
    created_at = Column(DateTime, server_default=func.now())
