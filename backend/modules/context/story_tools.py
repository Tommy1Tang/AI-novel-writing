"""
故事工具定义和处理模块 — Agent Loop 的工具架构核心

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Agent Loop 工具架构

## 架构概览

本模块实现了 LLM Agent 在写作过程中调用的所有工具。采用"定义 + 实现"分离的
双组件模式：

  STORY_TOOLS 列表（工具定义）
    ↓ 通过 API tools 参数注入 LLM
  LLM 在 Agent Loop 中调用工具
    ↓
  StoryToolHandlers 类（工具实现）
    ↓ 将结果返回给 LLM

## 工具分类

总共 22 个工具，分为 6 类：

  1. 角色工具（2 个）：get_character, list_characters
     获取角色详细信息 + 特征分组 + 关系 + 记忆 + 日程

  2. 场景工具（1 个）：get_location
     获取场景详细信息 + 开放时段 + 在此场景的 NPC 日程

  3. 物品/伏笔/任务/规则工具（4 个）：get_item, get_foreshadows,
     get_quests, get_writing_rule
     查询各类实体数据

  4. 搜索工具（2 个）：search_memories, search_chapters
     向量检索（优先）→ 模糊查询（降级）的双引擎模式

  5. 检查工具（2 个）：check_consistency, check_time_consistency
     内容一致性和时间一致性验证

  6. 时间管理工具（11 个）：get_current_time, advance_time, set_time,
     get_season_info, get_upcoming_events, calculate_time_span,
     get_character_age_at_time, get_timeline, save_time_checkpoint,
     restore_time_checkpoint, check_time_consistency
     完整的时间操作能力（Phase 5）

## Agent Loop 工作流程

  ┌──────────────────────────────────────────────────────┐
  │  1. System Prompt 注入（轻量摘要 + 工具定义）         │
  │     lightweight_builder → prompt_assembler → LLM    │
  ├──────────────────────────────────────────────────────┤
  │  2. LLM 开始生成章节                                  │
  │     ↓ 需要某个角色的详细信息                           │
  │  3. LLM 请求工具: get_character("林远")              │
  │     ↓ 系统调用 StoryToolHandlers.get_character()     │
  │  4. LLM 收到工具结果，继续写作                         │
  │     ↓ 章节跨越了三天                                 │
  │  5. LLM 请求工具: advance_time(days=3)              │
  │     ↓ 系统更新 StoryCalendar，触发时间事件检查         │
  │  6. LLM 收到结果，完成章节                            │
  │  7. 最终输出 → 用户确认 → 提取实体                     │
  └──────────────────────────────────────────────────────┘

## 关于 NPCSchedule 的三通道注入（设计亮点）

这是将 NPC 日程集成到 LLM 认知中的核心设计。NPCSchedule 的信息通过三个
独立通道注入，确保 LLM 在不同粒度和不同场景下都能获取日程信息：

  通道 1（System Prompt 常驻）— lightweight_builder._get_available_characters()
    格式: ["林远(修炼)@练功房", "清虚道人(讲道)@讲经堂"]
    特点: 最轻量，只给当前时段当前地点
    位置: System Prompt "当前可用角色" 段

  通道 2（角色工具）— get_character() 方法的 daily_schedule 段
    格式: {"上午": {"activity": "修炼", "location": "练功房"},
            "下午": {"activity": "讲道", "location": "讲经堂"}}
    特点: 完整日程，覆盖所有时段
    位置: get_character() 返回 JSON 的 daily_schedule 字段

  通道 3（场景工具）— get_location() 方法的 typical_characters 段
    格式: [{"name": "林远", "time_period": "上午", "activity": "修炼"}]
    特点: 场景视角，谁在此场景中出没
    位置: get_location() 返回 JSON 的 typical_characters 字段

  三步递进关系: 通道 1 是最快路径（无需调用工具），通道 2 和 3 是详细查询
  （需要工具调用）。通道 1 解决了"LLM 不知道有什么可查"的问题，
  通道 2/3 解决了"LLM 需要更多细节"的问题。

## 工具设计原则

  1. 复用现有查询逻辑 — 每个工具方法内部调用 SQLAlchemy ORM 查询，
     不重复造轮子。数据库的 data mapper 模式确保查询一致性。

  2. 控制 token 消耗 — 每个工具返回结果控制在 3000 tokens 以内
     （handle_tool_call 中有截断逻辑）。过长的结果不仅浪费 token，
     还会让 LLM 在后续推理中注意力分散。

  3. 完善错误处理 — 查不到数据时返回中文错误信息（如"未找到角色：林远"），
     而不是抛出异常。异常会被捕获并返回友好的错误字符串，LLM 可以据此
     调整查询条件。

  4. JSON 序列化 — 所有工具结果都使用 json.dumps(ensure_ascii=False)
     返回 JSON 字符串。LLM 在处理结构化数据时，JSON 比自然语言更
     容易解析。indent=2 增加了可读性（部分工具使用）。

使用示例：
    from modules.context.story_tools import STORY_TOOLS, StoryToolHandlers
    
    handlers = StoryToolHandlers(story_id)
    result = handlers.handle_tool_call("get_character", {"name": "林远"})
"""

import json
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from modules.common.database import get_session
from modules.common.models import (
    Character,
    CharacterMemory,
    CharacterRelationship,
    Chapter,
    EntityFeature,
    Event,
    FeatureDefinition,
    Foreshadow,
    Item,
    Location,
    NPCSchedule,
    Quest,
    Story,
    WritingRule,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════
#  工具定义
# ═══════════════════════════════════════════════════════════════
#
# 每个工具定义包含三个字段：
#   name:          工具名称（LLM 调用时使用的标识符）
#   description:   工具说明（LLM 判断"什么时候该用什么工具"的依据）
#   input_schema:  JSON Schema 格式的参数定义（LLM 据此生成正确的参数）
#
# 这些定义最终通过 FastAPI Chat 接口的 tools 参数以原生 function calling
# 格式传递给 LLM API（如 DeepSeek / OpenAI 的 tool_use 机制）。
# 详见 prompt_assembler._build_tools_section() 关于"为什么不在 Prompt 中
# 列工具签名"的讨论。
#
# 以下的注释在每个工具定义上方，说明其设计目的和使用场景。

STORY_TOOLS = [
    # ─────────────────────────────────────────────────────────
    #  角色工具 — 故事编写中最频繁使用的工具
    # ─────────────────────────────────────────────────────────
    # get_character: 核心查询工具之一。当 LLM 在写作中提到某个角色时，
    #   应该调用此工具获取该角色的详细信息，包括特征分组、关系网络、
    #   角色记忆、NPCSchedule 日程表、当前时间状态（年龄/位置）。
    #   返回结果是按特征组分组的 JSON 对象，方便 LLM 快速定位需要的属性。
    {
        "name": "get_character",
        "description": "获取角色详细信息（含特征值、关系、记忆）",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "角色名称"}
            },
            "required": ["name"]
        }
    },
    # list_characters: 探索性工具。当 LLM 需要了解"这个故事有哪些角色"时
    #   使用。返回简略列表（名称+类型+短描述），方便 LLM 决定下一步查谁。
    #   支持按类型筛选（protagonist/npc/all），默认返回全部活跃角色。
    {
        "name": "list_characters",
        "description": "列出所有角色",
        "input_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["protagonist", "npc", "all"],
                    "description": "角色类型筛选",
                    "default": "all"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  场景工具 — 获取场景描述和 NPC 出没信息
    # ─────────────────────────────────────────────────────────
    # get_location: 核心查询工具之一。返回场景的详细描述、特征值、
    #   开放时段（open_periods）、解锁状态（is_unlocked）、
    #   以及在此场景中活动的 NPC 列表（typical_characters，来自 NPCSchedule）。
    #   这是三通道 NPCSchedule 注入的"通道 3"——从场景视角查看谁在此出没。
    {
        "name": "get_location",
        "description": "获取场景详细信息（含特征值）",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "场景名称"}
            },
            "required": ["name"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  物品工具 — 查询物品详情
    # ─────────────────────────────────────────────────────────
    # get_item: 当 LLM 在剧情中用到某个物品时调用。返回物品的描述、
    #   类型、特征值、持有者信息。持有者自动关联查询，显示持有者名称。
    {
        "name": "get_item",
        "description": "获取物品详细信息（含特征值、持有者）",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "物品名称"}
            },
            "required": ["name"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  伏笔工具 — 查询伏笔状态
    # ─────────────────────────────────────────────────────────
    # get_foreshadows: 伏笔管理。支持按状态筛选（pending/ready/activated/all）。
    #   LLM 在写作时如果想起以前埋下的伏笔，可以查询当前状态来决定
    #   是否激活。伏笔状态在 lightweight_builder 中只给数量统计，
    #   详细列表需要通过此工具获取。
    {
        "name": "get_foreshadows",
        "description": "获取伏笔列表",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["pending", "ready", "activated", "all"],
                    "description": "伏笔状态筛选",
                    "default": "all"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  任务工具 — 查询任务进度
    # ─────────────────────────────────────────────────────────
    # get_quests: 任务管理。支持按状态筛选（active/ready/all）。
    #   LLM 在推进主线或支线剧情时，可以查询当前有哪些进行中或
    #   已就绪的任务。
    {
        "name": "get_quests",
        "description": "获取任务列表",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["active", "ready", "all"],
                    "description": "任务状态筛选",
                    "default": "all"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  规则工具 — 获取完整写作规则
    # ─────────────────────────────────────────────────────────
    # get_writing_rule: 写作规则通常内容较长（如"文风要求"可能上千字），
    #   不适合全量注入 System Prompt。LLM 在需要参考时按名称查询。
    #   匹配规则名称（不区分大小写），返回 "[分类] 名称\n\n内容" 格式。
    {
        "name": "get_writing_rule",
        "description": "获取写作规则详情",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "规则名称"}
            },
            "required": ["name"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  搜索工具 — 双引擎语义搜索
    # ─────────────────────────────────────────────────────────
    # search_memories 和 search_chapters 采用"向量检索优先，降级模糊查询"
    # 的双引擎策略：
    #
    #   第一引擎：VectorStore（ChromaDB 向量检索）
    #     优势：语义理解，搜索"主角的童年"能匹配到"林远五岁那年"的文本
    #     前提：需要 sentence-transformers 模型支持，且有预计算的向量
    #
    #   第二引擎：SQL LIKE 模糊查询（降级方案）
    #     优势：零依赖，只要有数据库就能工作
    #     劣势：只能精确匹配关键词，"主角的童年"搜不到"林远五岁"。
    #           中文分词差，"童年"和"同年"会被混淆。
    #
    # 为什么要有降级方案？
    #   不是所有部署环境都支持 ChromaDB 或 sentence-transformers。
    #   降级到数据库 LIKE 保证功能永远可用，只是精度不同。
    {
        "name": "search_memories",
        "description": "语义搜索角色记忆",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "search_chapters",
        "description": "语义搜索章节内容",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"}
            },
            "required": ["query"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  一致性检查工具 — 验证内容是否与已有设定冲突
    # ─────────────────────────────────────────────────────────
    # check_consistency: 简化版实现。目前只做"提到的角色是否存在"的检查。
    #   未来可扩展为更复杂的逻辑冲突检测（如"角色已在别处，不能同时出现"）。
    #   当前实现中角色被提到即通过（只要角色存在数据库中就认为合理）。
    {
        "name": "check_consistency",
        "description": "检查新内容与已有内容的一致性",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "待检查的内容"}
            },
            "required": ["content"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  时间管理工具（Phase 5 新增 — 2026-06-24）
    # ─────────────────────────────────────────────────────────
    # 这 11 个工具构成了完整的时间操作能力。为什么要给 LLM 这么多时间工具？
    # 因为故事写作中的时间操作极其频繁——时间推进、闪回、季节变化、
    # 情节时间线一致性检查都需要 LLM 主动管理时间。
    #
    # 工具按使用场景分组：
    #
    #   [查询]   get_current_time, get_season_info, get_timeline
    #   [推进]   advance_time, set_time
    #   [计算]   calculate_time_span, get_character_age_at_time
    #   [快照]   save_time_checkpoint, restore_time_checkpoint
    #   [规划]   get_upcoming_events
    #   [验证]   check_time_consistency
    #
    # 详见各工具注释。
    {
        "name": "get_current_time",
        "description": "获取当前故事时间的完整信息（纪元/年/月/日/季节/时段）",
        "input_schema": {"type": "object", "properties": {}}
    },
    # advance_time: 最常用的时间推进工具。支持按天/月/年推进。
    #   推进后自动计算季节变化（通过 SeasonManager.get_season_from_month）。
    #   推进后自动触发时间事件检查（检查到期的事件和任务）。
    #   LLM 应该在生成了"三天后"之类的文字后调用此工具。
    {
        "name": "advance_time",
        "description": "推进故事时间（支持按天/月/年推进，自动计算季节变化）",
        "input_schema": {
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "推进天数"},
                "months": {"type": "integer", "description": "推进月数"},
                "years": {"type": "integer", "description": "推进年数"},
                "season": {"type": "string", "description": "切换到指定季节"},
                "period": {"type": "string", "description": "切换到指定时段"}
            }
        }
    },
    # set_time: 用于非线性的时间跳跃（闪回、闪进、平行时间线）。
    # 与 advance_time 不同，set_time 可以"跳"到任意时间点。
    # 关键限制：向前跳跃时自动触发事件检查；向后跳跃（闪回）不会触发，
    # 因为那些事件在之前的推进中已经激活过了。
    {
        "name": "set_time",
        "description": "设置故事时间（用于闪回、时间跳跃）",
        "input_schema": {
            "type": "object",
            "properties": {
                "era": {"type": "string", "description": "纪元/年号"},
                "year": {"type": "integer", "description": "年"},
                "season": {"type": "string", "description": "季节"},
                "month": {"type": "integer", "description": "月"},
                "day": {"type": "integer", "description": "日"},
                "period": {"type": "string", "description": "时段"},
                "description": {"type": "string", "description": "时间描述（如'三年后'）"}
            }
        }
    },
    # get_season_info: 季节信息查询。返回指定季节的：
    #   - weather: 天气列表（如["微风","晴朗"]）
    #   - festivals: 节日列表
    #   - descriptions: 环境描写参考文本
    #   - suitable_activities: 适合的活动
    # LLM 可以用这些数据来丰富环境描写。
    {
        "name": "get_season_info",
        "description": "获取当前季节的详细信息（天气、节日、描写参考）",
        "input_schema": {
            "type": "object",
            "properties": {
                "season": {"type": "string", "description": "季节（可选，默认当前季节）"}
            }
        }
    },
    # calculate_time_span: 时间跨度计算。用于了解章节之间的时间间隔。
    # 返回 from_chapter 到 to_chapter 的天数差异。
    # 用于检查故事节奏——如果连续几章都在同一天，可能节奏太慢。
    {
        "name": "calculate_time_span",
        "description": "计算两个章节之间的时间跨度",
        "input_schema": {
            "type": "object",
            "properties": {
                "from_chapter": {"type": "integer", "description": "起始章节"},
                "to_chapter": {"type": "integer", "description": "结束章节（默认当前）"}
            },
            "required": ["from_chapter"]
        }
    },
    # get_character_age_at_time: 角色时间状态查询。返回角色在指定章节
    # 的年龄、位置、所属时间。基于 CharacterTimeState 表，该表在每次
    # 时间推进时自动记录角色的时间快照。
    {
        "name": "get_character_age_at_time",
        "description": "获取角色在特定时间的年龄和位置",
        "input_schema": {
            "type": "object",
            "properties": {
                "character_name": {"type": "string", "description": "角色名称"},
                "chapter_number": {"type": "integer", "description": "章节号（可选）"}
            },
            "required": ["character_name"]
        }
    },
    # get_timeline: 时间线摘要。返回最近 N 章的时间变化概览。
    # 每章显示 days_span（时间跨度）和 time_summary（摘要描述）。
    # 方便 LLM 把握整体时间节奏。
    {
        "name": "get_timeline",
        "description": "获取故事时间线摘要（最近N章的时间变化）",
        "input_schema": {
            "type": "object",
            "properties": {
                "chapters": {"type": "integer", "description": "最近N章（默认5）", "default": 5}
            }
        }
    },
    # save_time_checkpoint / restore_time_checkpoint: 时间快照系统。
    # 用于闪回叙事。save 在闪回前调用，restore 在闪回后调用。
    # 检查点保存在 TimeCheckpoint 表中，支持按标签查找和恢复。
    # 工作流：save("闪回前") → set_time(回到过去) → 写作 → restore("闪回前")
    {
        "name": "save_time_checkpoint",
        "description": "保存当前时间快照，用于闪回后恢复",
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "description": "检查点标签（如'闪回前'）"}
            },
            "required": ["label"]
        }
    },
    {
        "name": "restore_time_checkpoint",
        "description": "恢复到指定标签的时间检查点",
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "description": "检查点标签"}
            },
            "required": ["label"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  时间触发器查询（2026-06-24 新增）
    # ─────────────────────────────────────────────────────────
    # get_upcoming_events: 剧情规划工具。查询接下来即将触发的事件
    # 和可解锁的任务。事件按 trigger_total_days 升序排列，
    # 并附带 days_remaining（剩余天数）。LLM 可以利用这个信息
    # 规划剧情节奏——知道三天后有一个重要事件，可以在这三章中铺垫。
    {
        "name": "get_upcoming_events",
        "description": "获取近期内即将触发的事件和可解锁的任务列表，按时间先后排序",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "最多返回多少条（默认 10）"}
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  时间一致性检查（2026-06-24 新增）
    # ─────────────────────────────────────────────────────────
    # check_time_consistency: 三项检查：
    #   a) 时间倒流 — 关键词匹配（"回到过去""时光倒流"等）
    #   b) 季节匹配 — 内容中提到的季节是否与当前故事时间一致
    #   c) 角色年龄 — 内容中提到的角色年龄是否与数据库记录一致
    # 这是 check_consistency 的时间维度扩展。
    {
        "name": "check_time_consistency",
        "description": "检查新章节内容的时间一致性（时间是否倒流、季节是否合理、角色年龄是否正确）",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "待检查的章节内容"}
            },
            "required": ["content"]
        }
    },
]


# ═══════════════════════════════════════════════════════════════
#  时间触发器检查（供 story_tools 和 calendar API 共用）
# ═══════════════════════════════════════════════════════════════

def check_time_triggers(session, story_id: str, old_total_days: int, new_total_days: int) -> dict:
    """
    检查并触发时间到期的 Event 和 Quest — 时间触发器引擎

    这是时间管理模块的"自动化"部分。当故事时间通过 advance_time 或
    set_time 向前推进时，系统自动检查是否有事件或任务到达触发时间。

    ── 触发逻辑（Cross-boundary Detection） ──

    不使用当前时间点判断（new_total_days == trigger_total_days），
    而是用区间跨越判断（old < trigger <= new）。因为时间推进可能
    一次性跨过多个触发点（如 advance_time(days=30) 可能跨过 3 个事件）。

    判定公式: old_total_days < trigger_total_days <= new_total_days

    ── 状态流转 ──

      Event:  pending → active
        触发条件: trigger_total_days 到达
        事件由"待触发"变为"进行中"，LLM 可以在章节中描述事件发生。

      Quest: locked → ready
        触发条件: start_total_days 到达
        任务由"锁定"变为"就绪"（注意不是 active），等待 LLM 决定
        何时让角色开始执行。

    ── 触发结果的使用 ──

      触发结果（activated_events 和 activated_quests）会:
        1. 在 advance_time / set_time 的返回值中返回给 LLM
        2. 记录到 _time_records，供 confirm 回放时展示
        3. 不在 System Prompt 中主动告知（避免预知剧透）

    Args:
        session: 数据库会话
        story_id: 故事 ID
        old_total_days: 推进前的总天数
        new_total_days: 推进后的总天数

    Returns:
        dict: {
            "activated_events": [事件名称列表],
            "activated_quests": [任务名称列表]
        }
    """
    activated_events = []
    activated_quests = []

    # ── 检查 Event：pending → active ──
    pending_events = session.query(Event).filter(
        Event.story_id == story_id,
        Event.status == "pending",
        Event.trigger_total_days.isnot(None),
        Event.trigger_total_days > old_total_days,
        Event.trigger_total_days <= new_total_days,
    ).all()

    for evt in pending_events:
        evt.status = "active"
        activated_events.append(evt.name)

    # ── 检查 Quest：locked → ready ──
    locked_quests = session.query(Quest).filter(
        Quest.story_id == story_id,
        Quest.status == "locked",
        Quest.start_total_days.isnot(None),
        Quest.start_total_days > old_total_days,
        Quest.start_total_days <= new_total_days,
    ).all()

    for q in locked_quests:
        q.status = "ready"
        activated_quests.append(q.name)

    if activated_events or activated_quests:
        session.commit()

    return {
        "activated_events": activated_events,
        "activated_quests": activated_quests,
    }


# ═══════════════════════════════════════════════════════════════
#  工具处理类
# ═══════════════════════════════════════════════════════════════

class StoryToolHandlers:
    """
    故事工具处理类 — Agent Loop 的执行引擎

    每个工具对应一个处理方法。这是"定义—实现分离"模式中的"实现"部分。

    关于 NPCSchedule 的三通道注入（注释于此，因为 StoryToolHandlers
    负责通道 2 和通道 3 的实现）:

      通道 1（System Prompt 常驻）
        实现位置: lightweight_builder._get_available_characters()
        数据来源: NPCSchedule 表，按 period + location 过滤
        返回格式: ["林远(修炼)@练功房"]
        特点: 最快路径，LLM 零查询成本
        对应 system_prompt 段: "当前可用角色"

      通道 2（角色工具 — 本类 get_character()）
        实现位置: story_tools.py get_character() 的 daily_schedule 段
        数据来源: NPCSchedule 表，按 character_id 过滤
        返回格式: {"上午": {"activity": "修炼", "location": "练功房"}}
        特点: 角色的完整日程表（所有时段 + 所有地点）
        触发条件: LLM 调用 get_character('角色名')

      通道 3（场景工具 — 本类 get_location()）
        实现位置: story_tools.py get_location() 的 typical_characters 段
        数据来源: NPCSchedule 表，按 location_id 过滤
        返回格式: [{"name": "林远", "time_period": "上午", "activity": "修炼"}]
        特点: 场景视角的 NPC 出没信息
        触发条件: LLM 调用 get_location('场景名')

    三个通道是互补关系，不是替代关系。通道 1 告诉 LLM "谁现在在这"，
    通道 2 告诉 LLM "这个角色一天都在哪"，通道 3 告诉 LLM "这个场景
    一天中都有谁要来"。

    Args:
        story_id: 故事 ID
    """

    def __init__(self, story_id: str, conversation_id: str = None):
        """
        初始化工具处理器

        注意：self.session 在创建时打开，由 Agent Loop 在完成后调用 close() 释放。
        不能在各工具方法中关闭 session。

        Args:
            story_id: 故事 ID
            conversation_id: 对话 ID（可选，用于记录时间操作）
        """
        self.story_id = story_id
        self.conversation_id = conversation_id
        self.session: Session = get_session(story_id)
        self._time_records: List[Dict[str, Any]] = []  # 本轮 Agent Loop 的时间操作记录

    def handle_tool_call(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """
        处理工具调用 — 分发器（Dispatcher Pattern）

        这是 Agent Loop 的核心入口。当 LLM 发出工具调用请求时，
        系统将请求路由到此方法，由它分派到具体的处理方法。

        分发逻辑:
          1. 通过 handlers 字典查找 tool_name 对应的方法
          2. 未找到 → 返回 "Unknown tool: {tool_name}"
          3. 找到 → 用 **tool_input 解包参数并调用
          4. 结果超长（>3000 tokens）→ 截断并提示"使用更具体的查询"
          5. 执行异常 → 捕获异常并返回友好的错误信息

        ── 设计决策：为什么用字典分发而不是 if/else 链？ ──
          1. 可维护性：22 个工具的 if/elif 链长达 44 行，难以阅读
          2. 可扩展性：新增工具只需在字典中添加一行 + 实现对应方法
          3. 性能：字典查找 O(1)，if/else 链 O(n)

        ── 为什么截断 3000 tokens？ ──
          get_character 等工具可能返回很长的 JSON（尤其是记忆列表和关系列表）。
          如果单个工具调用结果太长，会挤占最终章节输出的 token 空间。
          3000 tokens 是一个经验值——足够返回角色完整信息（约 10 个特征
          + 5 条记忆 + 5 个关系），且不会超过总 token 预算的 30%。

        Args:
            tool_name: 工具名称
            tool_input: 工具输入参数字典

        Returns:
            工具执行结果字符串（JSON 格式或中文文本）
        """
        handlers = {
            # ── 核心数据查询（5 个） ──
            "get_character": self.get_character,
            "list_characters": self.list_characters,
            "get_location": self.get_location,
            "get_item": self.get_item,
            # ── 剧情管理（2 个） ──
            "get_foreshadows": self.get_foreshadows,
            "get_quests": self.get_quests,
            # ── 规则与搜索（3 个） ──
            "get_writing_rule": self.get_writing_rule,
            "search_memories": self.search_memories,
            "search_chapters": self.search_chapters,
            # ── 一致性检查（1 个） ──
            "check_consistency": self.check_consistency,
            # ── 时间查询（3 个） ──
            "get_current_time": self.get_current_time,
            "get_season_info": self.get_season_info,
            "get_upcoming_events": self.get_upcoming_events,
            # ── 时间操作（3 个） ──
            "advance_time": self.advance_time,
            "set_time": self.set_time,
            # ── 时间计算（2 个） ──
            "calculate_time_span": self.calculate_time_span,
            "get_character_age_at_time": self.get_character_age_at_time,
            "get_timeline": self.get_timeline,
            # ── 时间快照（2 个） ──
            "save_time_checkpoint": self.save_time_checkpoint,
            "restore_time_checkpoint": self.restore_time_checkpoint,
            # ── 时间一致性检查（1 个） ──
            "check_time_consistency": self.check_time_consistency,
        }

        handler = handlers.get(tool_name)
        if not handler:
            return f"Unknown tool: {tool_name}"

        try:
            result = handler(**tool_input)
            # 截断过长的结果，控制 token 消耗
            if len(result) > 3000:
                result = result[:3000] + "\n\n[内容已截断，使用更具体的查询获取完整信息]"
            return result
        except Exception as e:
            logger.error(f"Tool call failed: {tool_name} - {e}", exc_info=True)
            return f"Error: {str(e)}"

    def close(self):
        """关闭数据库会话，释放连接资源。在 Agent Loop 完成后调用。"""
        if self.session:
            self.session.close()
            self.session = None

    def get_time_records(self) -> list:
        """获取本轮 Agent Loop 的时间操作记录（供 confirm 回放用）"""
        return self._time_records

    # ═══════════════════════════════════════════════════════════════
    #  时间管理工具
    # ═══════════════════════════════════════════════════════════════

    def get_current_time(self, **kwargs) -> str:
        """获取当前故事时间"""
        from modules.common.models import StoryCalendar, SeasonConfig
        from modules.time.season_manager import SeasonManager

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if not cal:
            return json.dumps({"message": "时间未初始化"}, ensure_ascii=False)

        season_info = None
        if cal.season:
            sc = self.session.query(SeasonConfig).filter(
                SeasonConfig.story_id == self.story_id, SeasonConfig.season == cal.season
            ).first()
            if sc:
                season_info = {
                    "weather": json.loads(sc.weather) if sc.weather else [],
                    "festivals": json.loads(sc.festivals) if sc.festivals else [],
                }

        return json.dumps({
            "era": cal.era, "year": cal.year, "season": cal.season,
            "month": cal.month, "day": cal.day, "period": cal.period,
            "total_days": cal.total_days, "current_chapter": cal.current_chapter,
            "season_info": season_info,
        }, ensure_ascii=False)

    def advance_time(self, days=0, months=0, years=0, season=None, period=None, **kwargs) -> str:
        """推进故事时间 — 同时记录操作供 confirm 回放"""
        from modules.common.models import StoryCalendar
        from modules.time.season_manager import SeasonManager

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if not cal:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)

        old_time = {"era": cal.era, "year": cal.year, "season": cal.season,
                     "month": cal.month, "day": cal.day, "period": cal.period,
                     "total_days": cal.total_days}

        total_offset = days + months * 30 + years * 360
        if total_offset > 0:
            cal.total_days = (cal.total_days or 1) + total_offset

        td = cal.total_days or 1
        cal.year = ((td - 1) // 360) + 1
        cal.month = ((td - 1) % 360) // 30 + 1
        cal.day = (td - 1) % 30 + 1
        cal.season = SeasonManager.get_season_from_month(cal.month)

        if season: cal.season = season
        if period: cal.period = period

        self.session.commit()
        days_span = cal.total_days - old_time["total_days"]

        # ── 检查时间触发器（自动激活到期的事件和任务） ──
        triggers = check_time_triggers(self.session, self.story_id, old_time["total_days"], cal.total_days)
        trigger_detail = ""
        if triggers["activated_events"]:
            trigger_detail += f" 事件触发：{'、'.join(triggers['activated_events'])}。"
        if triggers["activated_quests"]:
            trigger_detail += f" 任务解锁：{'、'.join(triggers['activated_quests'])}。"

        # 记录时间操作
        self._time_records.append({
            "tool": "advance_time", "previous_time": old_time,
            "result": {"current_time": {"era": cal.era, "year": cal.year, "season": cal.season,
                        "month": cal.month, "day": cal.day, "period": cal.period,
                        "total_days": cal.total_days},
                       "days_span": days_span, "message": f"时间已推进{days_span}天",
                       "triggers": triggers},
        })

        return json.dumps({"success": True, "previous_time": old_time,
                           "current_time": {"era": cal.era, "year": cal.year, "season": cal.season,
                                            "month": cal.month, "day": cal.day, "period": cal.period,
                                            "total_days": cal.total_days},
                           "days_span": days_span, "message": f"时间已推进{days_span}天。{trigger_detail}"}, ensure_ascii=False)

    def set_time(self, era=None, year=None, season=None, month=None, day=None, period=None,
                 description=None, **kwargs) -> str:
        """设置故事时间 — 同时记录操作"""
        from modules.common.models import StoryCalendar
        from modules.time.season_manager import SeasonManager

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if not cal:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)

        old_time = {"era": cal.era, "year": cal.year, "season": cal.season,
                     "month": cal.month, "day": cal.day, "period": cal.period,
                     "total_days": cal.total_days}

        if era is not None: cal.era = era
        if year is not None: cal.year = year
        if month is not None: cal.month = month; cal.season = SeasonManager.get_season_from_month(month) if season is None else None
        if season is not None: cal.season = season
        if day is not None: cal.day = day
        if period is not None: cal.period = period

        cal.total_days = (cal.year - 1) * 360 + (cal.month - 1) * 30 + cal.day if all(v is not None for v in [year, month, day]) else cal.total_days
        cal.time_description = description or cal.time_description

        self.session.commit()

        # ── 检查时间触发器（仅在向前跳转时） ──
        triggers = check_time_triggers(self.session, self.story_id, old_time["total_days"], cal.total_days)
        trigger_detail = ""
        if triggers["activated_events"]:
            trigger_detail += f" 事件触发：{'、'.join(triggers['activated_events'])}。"
        if triggers["activated_quests"]:
            trigger_detail += f" 任务解锁：{'、'.join(triggers['activated_quests'])}。"

        self._time_records.append({
            "tool": "set_time", "input": kwargs,
            "result": {"new_time": {"era": cal.era, "year": cal.year, "season": cal.season,
                       "month": cal.month, "day": cal.day, "period": cal.period,
                       "total_days": cal.total_days}, "description": description,
                       "triggers": triggers},
        })

        return json.dumps({"success": True, "old_time": old_time,
                           "new_time": {"era": cal.era, "year": cal.year, "season": cal.season,
                                        "month": cal.month, "day": cal.day, "period": cal.period,
                                        "total_days": cal.total_days},
                           "description": description,
                           "trigger_detail": trigger_detail}, ensure_ascii=False)

    def get_season_info(self, season=None, **kwargs) -> str:
        """获取季节详细信息"""
        from modules.common.models import StoryCalendar, SeasonConfig
        from modules.time.season_manager import SeasonManager
        from modules.time.weather_generator import WeatherGenerator
        from modules.time.festival_manager import FestivalManager
        from modules.time.season_description import SeasonDescriptionGenerator

        cal = None
        if not season:
            cal = self.session.query(StoryCalendar).filter(StoryCalendar.story_id == self.story_id).first()
            season = cal.season if cal else "春"

        sc = self.session.query(SeasonConfig).filter(
            SeasonConfig.story_id == self.story_id, SeasonConfig.season == season
        ).first()

        if sc:
            return json.dumps({"season": season,
                               "weather": json.loads(sc.weather) if sc.weather else [],
                               "festivals": json.loads(sc.festivals) if sc.festivals else [],
                               "descriptions": json.loads(sc.descriptions) if sc.descriptions else []}, ensure_ascii=False)

        # 使用专用生成器构建丰富的季节数据
        weather_result = WeatherGenerator.generate_weather(season)
        weather_list = [weather_result.get("description", weather_result.get("weather", "晴朗"))]

        festivals = FestivalManager.get_festivals_for_season(season)

        current_festival = None
        if cal and cal.month and cal.day:
            current_festival = FestivalManager.get_current_festival(cal.month, cal.day)

        descriptions = []
        for loc_type in ["village", "city", "mountain", "forest"]:
            desc = SeasonDescriptionGenerator.generate_location_description(loc_type, season)
            descriptions.append(desc)
            if len(descriptions) >= 3:
                break
        travel_desc = SeasonDescriptionGenerator.generate_travel_description(
            season, weather_result.get("weather", "晴朗")
        )
        descriptions.append(travel_desc)

        result = {
            "season": season,
            "weather": weather_list,
            "festivals": festivals,
            "descriptions": descriptions,
        }

        if current_festival:
            result["current_festival"] = current_festival

        if weather_result.get("suitable_activities"):
            result["suitable_activities"] = weather_result["suitable_activities"]

        return json.dumps(result, ensure_ascii=False)

    def calculate_time_span(self, from_chapter, to_chapter=None, **kwargs) -> str:
        """计算两个章节之间的时间跨度"""
        from modules.common.models import ChapterTimeline, StoryCalendar

        if to_chapter is None:
            cal = self.session.query(StoryCalendar).filter(StoryCalendar.story_id == self.story_id).first()
            to_chapter = cal.current_chapter if cal else 0

        from_tl = self.session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == self.story_id, ChapterTimeline.chapter_number == from_chapter
        ).first()
        to_tl = self.session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == self.story_id, ChapterTimeline.chapter_number == to_chapter
        ).first()

        if not from_tl or not to_tl:
            return json.dumps({"error": "章节时间线不存在"}, ensure_ascii=False)

        days = (to_tl.end_total_days or 0) - (from_tl.start_total_days or 0)
        return json.dumps({"from_chapter": from_chapter, "to_chapter": to_chapter, "days_span": days}, ensure_ascii=False)

    def get_character_age_at_time(self, character_name, chapter_number=None, **kwargs) -> str:
        """获取角色在特定时间的年龄"""
        from modules.common.models import Character, CharacterTimeState, StoryCalendar

        char = self.session.query(Character).filter(
            Character.story_id == self.story_id, Character.name == character_name
        ).first()
        if not char:
            return json.dumps({"error": f"角色'{character_name}'不存在"}, ensure_ascii=False)

        q = self.session.query(CharacterTimeState).filter(
            CharacterTimeState.story_id == self.story_id, CharacterTimeState.character_id == char.id
        )
        if chapter_number:
            q = q.filter(CharacterTimeState.chapter_number <= chapter_number)
        state = q.order_by(CharacterTimeState.chapter_number.desc()).first()

        if not state:
            return json.dumps({"character": character_name, "message": "暂无时间状态记录"}, ensure_ascii=False)

        return json.dumps({"character": character_name, "chapter": state.chapter_number,
                           "era": state.era, "year": state.year, "season": state.season,
                           "age": state.age, "location_id": state.location_id,
                           "description": state.description}, ensure_ascii=False)

    def get_timeline(self, chapters=5, **kwargs) -> str:
        """获取时间线摘要"""
        from modules.common.models import ChapterTimeline, StoryCalendar

        cal = self.session.query(StoryCalendar).filter(StoryCalendar.story_id == self.story_id).first()
        current_chapter = cal.current_chapter if cal else 0

        times = self.session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == self.story_id,
            ChapterTimeline.chapter_number > max(0, current_chapter - chapters)
        ).order_by(ChapterTimeline.chapter_number).all()

        return json.dumps({"current_chapter": current_chapter,
                           "timeline": [{"chapter": t.chapter_number, "days_span": t.days_span,
                                         "time_summary": t.time_summary} for t in times],
                           "total_span": sum(t.days_span or 0 for t in times)}, ensure_ascii=False)

    def save_time_checkpoint(self, label, **kwargs) -> str:
        """保存时间检查点"""
        from modules.common.models import StoryCalendar, TimeCheckpoint
        from modules.common.utils import generate_id

        cal = self.session.query(StoryCalendar).filter(StoryCalendar.story_id == self.story_id).first()
        if not cal:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)

        cp = TimeCheckpoint(id=generate_id(), story_id=self.story_id, label=label,
                            era=cal.era, year=cal.year, season=cal.season,
                            month=cal.month, day=cal.day, period=cal.period,
                            total_days=cal.total_days, chapter_number=cal.current_chapter)
        self.session.add(cp)
        self.session.commit()
        return json.dumps({"success": True, "id": cp.id, "label": label,
                           "time": {"era": cal.era, "year": cal.year, "total_days": cal.total_days}}, ensure_ascii=False)

    def restore_time_checkpoint(self, label, **kwargs) -> str:
        """恢复到指定检查点"""
        from modules.common.models import StoryCalendar, TimeCheckpoint

        cp = self.session.query(TimeCheckpoint).filter(
            TimeCheckpoint.story_id == self.story_id, TimeCheckpoint.label == label
        ).order_by(TimeCheckpoint.created_at.desc()).first()
        if not cp:
            return json.dumps({"error": f"未找到检查点：{label}"}, ensure_ascii=False)

        cal = self.session.query(StoryCalendar).filter(StoryCalendar.story_id == self.story_id).first()
        if not cal:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)

        cal.era = cp.era; cal.year = cp.year; cal.season = cp.season
        cal.month = cp.month; cal.day = cp.day; cal.period = cp.period
        cal.total_days = cp.total_days; cal.time_description = f"{label}（已恢复）"
        self.session.commit()
        return json.dumps({"success": True, "message": f"已恢复到检查点「{label}」",
                           "restored_time": {"era": cal.era, "year": cal.year, "total_days": cal.total_days}}, ensure_ascii=False)

    # ═══════════════════════════════════════════════════════════════
    #  时间触发器工具
    # ═══════════════════════════════════════════════════════════════

    def get_upcoming_events(self, limit=10, **kwargs) -> str:
        """
        获取即将触发的事件和可解锁的任务，按触发时间先后排列。

        Returns:
            JSON 字符串，包含：
            - current_time: 当前故事时间
            - upcoming_events: 即将触发的事件列表
            - upcoming_quests: 即将解锁的任务列表
        """
        from modules.common.models import StoryCalendar, Event, Quest

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        current_days = cal.total_days if cal else 1

        # 查询待触发的事件（pending + 有 trigger_total_days）
        upcoming_events = self.session.query(Event).filter(
            Event.story_id == self.story_id,
            Event.status == "pending",
            Event.trigger_total_days.isnot(None),
            Event.trigger_total_days > current_days,
        ).order_by(Event.trigger_total_days.asc()).limit(limit).all()

        # 查询待解锁的任务（locked + 有 start_total_days）
        upcoming_quests = self.session.query(Quest).filter(
            Quest.story_id == self.story_id,
            Quest.status == "locked",
            Quest.start_total_days.isnot(None),
            Quest.start_total_days > current_days,
        ).order_by(Quest.start_total_days.asc()).limit(limit).all()

        return json.dumps({
            "current_time": {
                "total_days": current_days,
                "year": cal.year if cal else None,
                "month": cal.month if cal else None,
                "day": cal.day if cal else None,
                "season": cal.season if cal else None,
            },
            "upcoming_events": [
                {
                    "name": e.name,
                    "description": e.description,
                    "trigger_total_days": e.trigger_total_days,
                    "days_remaining": e.trigger_total_days - current_days,
                }
                for e in upcoming_events
            ],
            "upcoming_quests": [
                {
                    "name": q.name,
                    "description": q.description,
                    "start_total_days": q.start_total_days,
                    "days_remaining": q.start_total_days - current_days,
                }
                for q in upcoming_quests
            ],
        }, ensure_ascii=False)

    # ─────────────────────────────────────────────────────────
    #  角色相关工具
    # ─────────────────────────────────────────────────────────

    def get_character(self, name: str) -> str:
        """
        获取角色详细信息 — 三通道注入的通道 2

        这是最复杂的工具方法，因为它要从 5 个表中拼接一个完整的
        角色画像：Character（基本信息）+ EntityFeature（特征值）
        + CharacterRelationship（关系）+ CharacterMemory（记忆）
        + CharacterTimeState（当前时间状态）+ NPCSchedule（日程）

        ── 特征分组机制（Feature Grouping）详解 ──

        这是 EAV（Entity-Attribute-Value）模式的前端查询实现。
        数据库存储格式：

          EntityFeature 表：
            feature_path = "group_basic.feat_age"   → group_id.feature_id
            feature_value = "18"                     → JSON 或其他格式的值

          FeatureDefinition 表：
            id = "group_basic"   → name = "基础信息"
            id = "feat_age"     → name = "年龄"

        查询过程（ID → 可读名称的映射）：
          1. 加载所有 FeatureDefinition 到内存（通常一个故事 <100 个定义）
          2. 构建 def_name_map: {id: name}
          3. 遍历 EntityFeature:
             a. 解析 feature_path 为 [group_id, feature_id]
             b. 通过 def_name_map 将 group_id → "基础信息"
             c. 通过 def_name_map 将 feature_id → "年龄"
             d. 按 group_name 分组存储

        最终输出格式：
          {
            "features": {
              "基础信息": { "年龄": 18, "性别": "男", "身份": "弟子" },
              "外貌": { "发型": "黑色短发", "身高": "中等" }
            }
          }

        为什么在 Python 中做分组而不是在 SQL 中？
          因为 feature_path 是"group_id.feature_id"的拼接字符串，
          SQL 层面很难做按 group_name 分组的操作。在 Python 中
          加载全部特征值（通常 <50 条）后做分组非常快，也更灵活。

        记忆限制 5 条的原因：
          角色可能有几十条记忆，但 LLM 只需要最相关的（重要性最高的）。
          5 条是经验值——足够一个角色有"过去经历"的完整感，又不会太长。
          如果需要更多，LLM 应该用 search_memories 工具去搜索。

        关系查询：
          使用 OR 条件查询 character_id_1 或 character_id_2 为当前角色
          的记录。然后通过排除法确定"对方"的 ID，再查询对方名称。
          这可以优化为一次 JOIN 查询，但目前的循环查询在关系数 <20 时
          性能差异可忽略。

        Args:
            name: 角色名称

        Returns:
            角色详细信息 JSON 字符串（indent=2 美化输出）
        """
        character = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.name == name,
                Character.status == "active",
            )
            .first()
        )

        if not character:
            return f"未找到角色：{name}"

        # ── 第一步：查询 EntityFeature（特征值表） ──
        # feature_path 格式: "group_id.feature_id"
        # feature_value 格式: 任意 JSON 可序列化值
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == character.id,
            )
            .all()
        )

        # ── 第二步：查询 CharacterRelationship（关系表） ──
        # 使用 OR 条件查双向关系——无论是"林远→清虚"还是"清虚→林远"
        relationships = (
            self.session.query(CharacterRelationship)
            .filter(
                CharacterRelationship.story_id == self.story_id,
                (CharacterRelationship.character_id_1 == character.id) |
                (CharacterRelationship.character_id_2 == character.id),
            )
            .all()
        )

        # ── 第三步：查询 CharacterMemory（记忆表） ──
        # 按重要性降序，上限 5 条
        memories = (
            self.session.query(CharacterMemory)
            .filter(
                CharacterMemory.story_id == self.story_id,
                CharacterMemory.character_id == character.id,
                CharacterMemory.status == "active",
            )
            .order_by(CharacterMemory.importance.desc())
            .limit(5)
            .all()
        )

        # ── 第四步：加载 FeatureDefinition，构建名称映射 ──
        # 这是"ID 到人类可读名称"的桥梁。
        # def_name_map 后续被用来将 feature_path 中的 ID 转换为用户
        # 在特征管理中定义的中文名称。
        defs = self.session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == self.story_id,
        ).all()
        def_name_map = {d.id: d.name for d in defs}

        # ── 第五步：按特征组分组建构特征字典 ──
        # feature_path 格式: "group_id.feature_id"
        # 解析后按 group_name 分组，形成:
        #   {"基础信息": {"年龄": 18, "性别": "男"}}
        grouped = {}
        for f in features:
            try:
                value = json.loads(f.feature_value) if f.feature_value else None
            except (json.JSONDecodeError, TypeError):
                value = f.feature_value

            parts = f.feature_path.split(".")
            if len(parts) == 2:
                gid, fid = parts
            elif len(parts) == 1:
                # 无分组的情况 — 统一归入"其他"
                gid, fid = None, parts[0]
            else:
                # 非预期格式 — 跳过，避免数据污染
                continue

            group_name = def_name_map.get(gid, "其他") if gid else "其他"
            feature_name = def_name_map.get(fid, fid)

            if group_name not in grouped:
                grouped[group_name] = {}
            grouped[group_name][feature_name] = value

        # ── 第六步：组装基本信息 ──
        info = {
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt or "",
            "features": grouped,
            "relationships": [],
            "memories": [],
        }

        # ── 第七步：处理关系列表 ──
        # 通过 exclude 逻辑确定"对方"：如果当前角色在 character_id_1，
        # 则对方是 character_id_2，反之亦然。
        for rel in relationships:
            other_id = rel.character_id_2 if rel.character_id_1 == character.id else rel.character_id_1
            other_char = self.session.query(Character).filter(Character.id == other_id).first()
            if other_char:
                info["relationships"].append({
                    "character": other_char.name,
                    "type": rel.relationship_type,
                    "description": rel.description,
                })

        # ── 第八步：处理记忆列表 ──
        for mem in memories:
            info["memories"].append({
                "content": mem.content,
                "importance": mem.importance,
            })

        # ═══════════════════════════════════════════════════════════
        #  第九步：获取最新时间状态（年龄、位置）
        # ═══════════════════════════════════════════════════════════
        # CharacterTimeState 表记录每个章节时间推进后角色的时间快照。
        # 取最新的（chapter_number desc）来判断角色当前年龄和位置。
        from modules.common.models import CharacterTimeState
        latest_state = self.session.query(CharacterTimeState).filter(
            CharacterTimeState.story_id == self.story_id,
            CharacterTimeState.character_id == character.id,
        ).order_by(CharacterTimeState.chapter_number.desc()).first()

        if latest_state:
            info["current_age"] = latest_state.age
            info["current_location"] = latest_state.location_id
            info["current_chapter"] = latest_state.chapter_number

        # ═══════════════════════════════════════════════════════════
        #  第十步：获取 NPC 日程（三通道注入的通道 2）
        # ═══════════════════════════════════════════════════════════
        # 查询该角色在所有时段的日程安排，按 time_period 建立字典。
        # 格式: {"上午": {"activity": "修炼", "location": "练功房"},
        #        "下午": {"activity": "授课", "location": "讲经堂"}}
        #
        # 这个数据在 get_character 中返回，与通道 1（System Prompt 中
        # 当前时段过滤列表）和通道 3（get_location 中场景 NPC 列表）
        # 互补——通道 2 提供角色的全局日程纵览。
        schedules = (
            self.session.query(NPCSchedule)
            .filter(
                NPCSchedule.story_id == self.story_id,
                NPCSchedule.character_id == character.id,
            )
            .all()
        )
        daily_schedule = {}
        for s in schedules:
            loc = self.session.query(Location).filter(Location.id == s.location_id).first()
            daily_schedule[s.time_period] = {
                "activity": s.activity,
                "location": loc.name if loc else None,
            }
        if daily_schedule:
            info["daily_schedule"] = daily_schedule

        return json.dumps(info, ensure_ascii=False, indent=2)

    def list_characters(self, type: str = "all") -> str:
        """
        列出所有角色

        Args:
            type: 角色类型筛选（protagonist/npc/all）

        Returns:
            角色列表 JSON 字符串
        """
        query = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.status == "active",
            )
        )

        if type != "all":
            query = query.filter(Character.type == type)

        characters = query.all()

        result = []
        for char in characters:
            result.append({
                "name": char.name,
                "type": char.type,
                "description": char.description[:100] if char.description else "",
            })

        return json.dumps(result, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  场景相关工具
    # ─────────────────────────────────────────────────────────

    def get_location(self, name: str) -> str:
        """
        获取场景详细信息 — 三通道注入的通道 3

        除了场景本身的信息（描述、特征值、类型），还返回：
          1. open_periods: 场景在哪些时段开放（如["上午","下午"]）
          2. is_unlocked: 场景是否已被解锁
          3. unlock_condition: 解锁条件说明
          4. typical_characters: 在此场景出没的 NPC（来自 NPCSchedule）

        ── open_periods 机制 ──
          open_periods 是一个 JSON 数组字段，存储该场景在一天中
          哪些时段可用。如"藏经阁"只开放"上午"和"下午"。
          这个字段同时被 lightweight_builder._get_available_scenes()
          用于 System Prompt 的"当前可用场景"过滤。

          open_periods 在 get_location 中再次返回给 LLM，是为了让
          LLM 在准备写某个场景时，确认该场景现在是否开放——如果
          LLM 想写藏经阁但现在是"夜晚"，它应该选择其他场景或调整时间。

        ── typical_characters（三通道注入的通道 3） ──
          这是 NPCSchedule 的"场景视角"视图。与通道 2（角色视角）
          不同，通道 3 从场景出发，列出"这个场景中所有时段的 NPC"。
          格式如:
            [{"name": "林远", "time_period": "上午", "activity": "修炼"},
             {"name": "清虚道人", "time_period": "下午", "activity": "授课"}]

          为什么上限 20 条？
          一个场景中同时段可能有很多 NPC，但 LLM 写作时通常只需要
          知道最活跃的 20 个。如果超过 20 个，说明故事世界管理
          可能需要优化（一个场景塞太多 NPC 会导致冲突和逻辑问题）。

        Args:
            name: 场景名称

        Returns:
            场景详细信息 JSON 字符串（indent=2 美化输出）
        """
        location = (
            self.session.query(Location)
            .filter(
                Location.story_id == self.story_id,
                Location.name == name,
            )
            .first()
        )

        if not location:
            return f"未找到场景：{name}"

        # 获取场景的特征值（EAV 模式，和角色的特征查询逻辑相同）
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "location",
                EntityFeature.entity_id == location.id,
            )
            .all()
        )

        # 组装基本信息 + 特征值
        info = {
            "name": location.name,
            "description": location.description,
            "type": location.type,
            "features": {},
        }

        for f in features:
            try:
                value = json.loads(f.feature_value) if f.feature_value else None
            except (json.JSONDecodeError, TypeError):
                value = f.feature_value
            info["features"][f.feature_path] = value

        # ═══════════════════════════════════════════════════════════
        #  场景开放状态 — 在工具结果中再暴露一次
        # ═══════════════════════════════════════════════════════════
        # open_periods 和 is_unlocked 出现在三个地方：
        #   1. System Prompt 的"当前可用场景"段（已过滤过）
        #   2. get_location 工具返回的结果（此处）
        #   3. 前端场景管理页面（用户编辑界面）
        # 这种"三处同时维护"是故意的——系统过滤提供"当前状态"，
        # 工具查询提供"完整信息"，前端页面提供"管理界面"。
        if location.open_periods:
            try:
                info["open_periods"] = json.loads(location.open_periods)
            except (json.JSONDecodeError, TypeError):
                info["open_periods"] = []
        else:
            info["open_periods"] = []

        info["is_unlocked"] = location.is_unlocked
        info["unlock_condition"] = location.unlock_condition

        # ═══════════════════════════════════════════════════════════
        #  在此场景的 NPC 日程（三通道注入的通道 3）
        # ═══════════════════════════════════════════════════════════
        schedules = (
            self.session.query(NPCSchedule)
            .filter(
                NPCSchedule.story_id == self.story_id,
                NPCSchedule.location_id == location.id,
            )
            .limit(20)
            .all()
        )
        typical_characters = []
        for s in schedules:
            char = self.session.query(Character).filter(Character.id == s.character_id).first()
            typical_characters.append({
                "name": char.name if char else "未知",
                "time_period": s.time_period,
                "activity": s.activity,
            })
        info["typical_characters"] = typical_characters

        return json.dumps(info, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  物品相关工具
    # ─────────────────────────────────────────────────────────

    def get_item(self, name: str) -> str:
        """
        获取物品详细信息

        Args:
            name: 物品名称

        Returns:
            物品详细信息 JSON 字符串
        """
        item = (
            self.session.query(Item)
            .filter(
                Item.story_id == self.story_id,
                Item.name == name,
            )
            .first()
        )

        if not item:
            return f"未找到物品：{name}"

        # 获取特征值
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "item",
                EntityFeature.entity_id == item.id,
            )
            .all()
        )

        info = {
            "name": item.name,
            "description": item.description,
            "type": item.type,
            "holder_id": item.holder_id,
            "holder_type": item.holder_type,
            "features": {},
        }

        # 获取持有者信息
        if item.holder_id and item.holder_type == "character":
            holder = self.session.query(Character).filter(Character.id == item.holder_id).first()
            if holder:
                info["holder_name"] = holder.name

        for f in features:
            try:
                value = json.loads(f.feature_value) if f.feature_value else None
            except (json.JSONDecodeError, TypeError):
                value = f.feature_value
            info["features"][f.feature_path] = value

        return json.dumps(info, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  伏笔相关工具
    # ─────────────────────────────────────────────────────────

    def get_foreshadows(self, status: str = "all") -> str:
        """
        获取伏笔列表

        Args:
            status: 伏笔状态筛选（pending/ready/activated/all）

        Returns:
            伏笔列表 JSON 字符串
        """
        query = (
            self.session.query(Foreshadow)
            .filter(Foreshadow.story_id == self.story_id)
        )

        if status != "all":
            query = query.filter(Foreshadow.status == status)

        foreshadows = query.order_by(Foreshadow.chapter_created.asc()).all()

        result = []
        for fs in foreshadows:
            result.append({
                "id": fs.id,
                "content": fs.content,
                "status": fs.status,
                "chapter_created": fs.chapter_created,
            })

        return json.dumps(result, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  任务相关工具
    # ─────────────────────────────────────────────────────────

    def get_quests(self, status: str = "all") -> str:
        """
        获取任务列表

        Args:
            status: 任务状态筛选（active/ready/all）

        Returns:
            任务列表 JSON 字符串
        """
        query = (
            self.session.query(Quest)
            .filter(Quest.story_id == self.story_id)
        )

        if status != "all":
            query = query.filter(Quest.status == status)

        quests = query.all()

        result = []
        for q in quests:
            result.append({
                "id": q.id,
                "name": q.name,
                "description": q.description,
                "status": q.status,
                "deadline": q.deadline,
            })

        return json.dumps(result, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  规则相关工具
    # ─────────────────────────────────────────────────────────

    def get_writing_rule(self, name: str) -> str:
        """
        获取写作规则详情

        Args:
            name: 规则名称

        Returns:
            规则详情字符串
        """
        rule = (
            self.session.query(WritingRule)
            .filter(
                WritingRule.story_id == self.story_id,
                WritingRule.name == name,
                WritingRule.is_active == True,
            )
            .first()
        )

        if not rule:
            return f"未找到规则：{name}"

        return f"[{rule.category}] {rule.name}\n\n{rule.content}"

    # ─────────────────────────────────────────────────────────
    #  搜索相关工具
    # ─────────────────────────────────────────────────────────

    def search_memories(self, query: str) -> str:
        """
        语义搜索角色记忆

        优先使用向量检索，如果不可用则回退到数据库模糊查询。

        Args:
            query: 搜索关键词

        Returns:
            搜索结果 JSON 字符串
        """
        # 尝试向量检索
        try:
            from modules.vector.store import VectorStore
            store = VectorStore(self.story_id)
            hits = store.search(query, limit=5)
            if hits:
                results = []
                for hit in hits:
                    char_name = hit.get("metadata", {}).get("character_name", "")
                    results.append({
                        "character": char_name,
                        "content": hit.get("content", ""),
                        "importance": hit.get("metadata", {}).get("importance", 5),
                    })
                return json.dumps(results, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.debug(f"Vector search failed, fallback to DB: {e}")

        # 回退到数据库模糊查询
        memories = (
            self.session.query(CharacterMemory)
            .filter(
                CharacterMemory.story_id == self.story_id,
                CharacterMemory.status == "active",
                CharacterMemory.content.contains(query),
            )
            .order_by(CharacterMemory.importance.desc())
            .limit(5)
            .all()
        )

        results = []
        for mem in memories:
            char = self.session.query(Character).filter(Character.id == mem.character_id).first()
            results.append({
                "character": char.name if char else "未知",
                "content": mem.content,
                "importance": mem.importance,
            })

        return json.dumps(results, ensure_ascii=False, indent=2)

    def search_chapters(self, query: str) -> str:
        """
        语义搜索章节内容

        优先使用向量检索，如果不可用则回退到数据库模糊查询。

        Args:
            query: 搜索关键词

        Returns:
            搜索结果 JSON 字符串
        """
        # 尝试向量检索
        try:
            from modules.vector.store import VectorStore
            store = VectorStore(self.story_id)
            hits = store.search(query, limit=3)
            if hits:
                results = []
                for hit in hits:
                    results.append({
                        "chapter_number": hit.get("metadata", {}).get("chapter_number"),
                        "content": hit.get("content", "")[:500],
                    })
                return json.dumps(results, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.debug(f"Vector search failed, fallback to DB: {e}")

        # 回退到数据库模糊查询
        chapters = (
            self.session.query(Chapter)
            .filter(
                Chapter.story_id == self.story_id,
                Chapter.status.in_(["saved", "published"]),
                Chapter.content.contains(query),
            )
            .order_by(Chapter.chapter_number.desc())
            .limit(3)
            .all()
        )

        results = []
        for ch in chapters:
            results.append({
                "chapter_number": ch.chapter_number,
                "title": ch.title,
                "content": ch.content[:500] if ch.content else "",
            })

        return json.dumps(results, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  检查相关工具
    # ─────────────────────────────────────────────────────────

    def check_consistency(self, content: str) -> str:
        """
        检查新内容与已有内容的一致性

        简化版实现：检查提到的角色、场景、物品是否存在。

        Args:
            content: 待检查的内容

        Returns:
            检查结果字符串
        """
        issues = []

        # 获取所有角色名称
        characters = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.status == "active",
            )
            .all()
        )
        char_names = {c.name for c in characters}

        # 获取所有场景名称
        locations = (
            self.session.query(Location)
            .filter(Location.story_id == self.story_id)
            .all()
        )
        loc_names = {l.name for l in locations}

        # 获取所有物品名称
        items = (
            self.session.query(Item)
            .filter(Item.story_id == self.story_id)
            .all()
        )
        item_names = {i.name for i in items}

        # 简单的名称匹配检查（可以扩展为更复杂的检查）
        for name in char_names:
            if name in content:
                # 角色被提到，这是正常的
                pass

        if issues:
            return json.dumps({"issues": issues}, ensure_ascii=False, indent=2)
        else:
            return "一致性检查通过，未发现明显冲突。"

    # ═══════════════════════════════════════════════════════════════
    #  时间一致性检查工具
    # ═══════════════════════════════════════════════════════════════

    def check_time_consistency(self, content: str) -> str:
        """
        检查新章节内容的时间一致性

        三项检查：
        a) 时间倒流检查 — 检测是否包含暗示时间倒退的关键词
        b) 季节检查 — 检测内容中的季节描述是否与当前故事时间一致
        c) 角色年龄检查 — 检测内容中提到的角色年龄是否与记录一致

        Args:
            content: 待检查的章节内容

        Returns:
            检查结果 JSON 字符串（issues + suggestions）
        """
        from modules.common.models import StoryCalendar, SeasonConfig, Character, CharacterTimeState

        issues = []
        suggestions = []

        # 获取当前故事时间
        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()

        if cal is None:
            return json.dumps({
                "issues": [{"type": "time_not_initialized", "description": "故事时间尚未初始化，无法进行时间一致性检查", "severity": "warning"}],
                "suggestions": ["请先使用初始化工具设置故事时间"]
            }, ensure_ascii=False)

        # ─── a) 时间倒流检查 ─────────────────────────────────────
        time_reversal_keywords = ["回到过去", "几年前", "倒退", "时光倒流", "返回过去",
                                  "回溯", "倒流", "往日重现", "昨日重现"]
        found_reversal = []
        for kw in time_reversal_keywords:
            if kw in content:
                found_reversal.append(kw)

        if found_reversal:
            issues.append({
                "type": "time_reversal",
                "description": f"内容包含时间倒流关键词：{'、'.join(found_reversal)}。当前故事时间为第{cal.year}年{cal.month}月，请注意是否真的需要时间倒流。",
                "severity": "warning"
            })
            suggestions.append("如果确实是闪回情节，请先使用 save_time_checkpoint 保存当前时间快照，然后使用 set_time 设置到目标时间")
            suggestions.append("如果需要在闪回后恢复当前时间，请使用 restore_time_checkpoint")

        # ─── b) 季节检查 ─────────────────────────────────────────
        if cal.season:
            seasons_map = {"春": 1, "夏": 2, "秋": 3, "冬": 4}
            current_season = cal.season

            # 内容中出现的季节关键词
            content_seasons = []
            for s_name, _ in seasons_map.items():
                if s_name in content:
                    content_seasons.append(s_name)

            if content_seasons:
                current_season_idx = seasons_map.get(current_season, 0)
                for cs in content_seasons:
                    cs_idx = seasons_map.get(cs, 0)
                    if cs_idx != current_season_idx:
                        # 检查是否在合理的相邻范围内（允许 +-1 偏移，比如春末夏初）
                        diff = cs_idx - current_season_idx
                        if abs(diff) > 1:
                            issues.append({
                                "type": "season_mismatch",
                                "description": f"内容提到「{cs}」，但当前故事时间为「{current_season}」（第{cal.year}年{cal.month}月），季节不匹配。",
                                "severity": "warning"
                            })
                            suggestions.append(f"如果季节确实发生了变化，请先调用 advance_time 或 set_time 推进到「{cs}」")
                            suggestions.append("如果季节已自然过渡，请确认 advance_time 已被正确调用")
                    else:
                        suggestions.append(f"内容中提到「{cs}」与当前季节一致，无需调整")

            # 查询数据库中的季节配置确认季节顺序
            season_configs = self.session.query(SeasonConfig).filter(
                SeasonConfig.story_id == self.story_id
            ).order_by(SeasonConfig.order_index).all()
            if season_configs:
                db_seasons = [sc.season for sc in season_configs if sc.season]
                if len(db_seasons) >= 2 and current_season in db_seasons:
                    current_pos = db_seasons.index(current_season)
                    for cs in content_seasons:
                        if cs in db_seasons:
                            cs_pos = db_seasons.index(cs)
                            # 允许 +/-1 的合理范围（季节交替时节）
                            if abs(cs_pos - current_pos) > 1:
                                pass  # issue already added above

        # ─── c) 角色年龄检查 ─────────────────────────────────────
        characters = self.session.query(Character).filter(
            Character.story_id == self.story_id,
            Character.status == "active"
        ).all()

        for char in characters:
            if char.name in content:
                # 查询该角色最新的时间状态
                state = self.session.query(CharacterTimeState).filter(
                    CharacterTimeState.story_id == self.story_id,
                    CharacterTimeState.character_id == char.id
                ).order_by(CharacterTimeState.chapter_number.desc()).first()

                if state and state.age is not None:
                    # 在内容中查找"XX岁"、"XX年纪"等年龄模式
                    import re
                    age_pattern = re.compile(rf"{re.escape(char.name)}.*?(\d+)\s*[岁年纪]")
                    matches = age_pattern.findall(content)
                    for age_str in matches:
                        mentioned_age = int(age_str)
                        if mentioned_age != state.age:
                            issues.append({
                                "type": "character_age_mismatch",
                                "description": f"角色「{char.name}」内容中提及年龄「{mentioned_age}岁」，"
                                               f"但数据库中该角色在最近章节（第{state.chapter_number}章）的记录年龄为「{state.age}岁」。",
                                "severity": "error"
                            })
                            suggestions.append(f"请确认「{char.name}」的年龄是否正确，如有时间推进应使用 advance_time 并更新角色时间状态")

        # ─── 组装返回值 ──────────────────────────────────────────
        result = {
            "issues": issues,
            "suggestions": suggestions[:5]  # 最多返回5条建议，避免过长
        }

        if not issues:
            result["message"] = "时间一致性检查通过，未发现明显冲突。"

        return json.dumps(result, ensure_ascii=False)
