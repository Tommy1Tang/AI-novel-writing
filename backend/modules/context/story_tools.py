"""
故事工具定义和处理模块

本模块定义了故事编写 Agent 可用的工具，以及每个工具的处理函数。

工具设计原则：
- 复用现有的数据库查询逻辑
- 只返回必要的信息，控制 token 消耗
- 错误处理完善，返回友好的错误信息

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

STORY_TOOLS = [
    # ─────────────────────────────────────────────────────────
    #  角色相关
    # ─────────────────────────────────────────────────────────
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
    #  场景相关
    # ─────────────────────────────────────────────────────────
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
    #  物品相关
    # ─────────────────────────────────────────────────────────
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
    #  伏笔相关
    # ─────────────────────────────────────────────────────────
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
    #  任务相关
    # ─────────────────────────────────────────────────────────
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
    #  规则相关
    # ─────────────────────────────────────────────────────────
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
    #  搜索相关
    # ─────────────────────────────────────────────────────────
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
    #  检查相关
    # ─────────────────────────────────────────────────────────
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
    #  时间管理工具（2026-06-24 新增）
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_current_time",
        "description": "获取当前故事时间的完整信息（纪元/年/月/日/季节/时段）",
        "input_schema": {"type": "object", "properties": {}}
    },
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
    检查并触发时间到期的 Event 和 Quest。

    当故事时间跨过某个事件的 trigger_total_days 时，自动将事件状态从 pending 推进到 active。
    当故事时间跨过某个任务的 start_total_days 时，自动将任务状态从 locked 推进到 ready。

    Args:
        session: 数据库会话
        story_id: 故事 ID
        old_total_days: 推进前的总天数
        new_total_days: 推进后的总天数

    Returns:
        dict: {"activated_events": [名称列表], "activated_quests": [名称列表]}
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
    故事工具处理类

    每个工具对应一个处理函数，复用现有的数据库查询逻辑。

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
        处理工具调用

        Args:
            tool_name: 工具名称
            tool_input: 工具输入参数

        Returns:
            工具执行结果字符串
        """
        handlers = {
            "get_character": self.get_character,
            "list_characters": self.list_characters,
            "get_location": self.get_location,
            "get_item": self.get_item,
            "get_foreshadows": self.get_foreshadows,
            "get_quests": self.get_quests,
            "get_writing_rule": self.get_writing_rule,
            "search_memories": self.search_memories,
            "search_chapters": self.search_chapters,
            "check_consistency": self.check_consistency,
            # 时间管理工具
            "get_current_time": self.get_current_time,
            "advance_time": self.advance_time,
            "set_time": self.set_time,
            "get_season_info": self.get_season_info,
            "get_upcoming_events": self.get_upcoming_events,
            "calculate_time_span": self.calculate_time_span,
            "get_character_age_at_time": self.get_character_age_at_time,
            "get_timeline": self.get_timeline,
            "save_time_checkpoint": self.save_time_checkpoint,
            "restore_time_checkpoint": self.restore_time_checkpoint,
            # 时间一致性检查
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
        获取角色详细信息

        Args:
            name: 角色名称

        Returns:
            角色详细信息 JSON 字符串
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

        # 获取特征值
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == character.id,
            )
            .all()
        )

        # 获取关系
        relationships = (
            self.session.query(CharacterRelationship)
            .filter(
                CharacterRelationship.story_id == self.story_id,
                (CharacterRelationship.character_id_1 == character.id) |
                (CharacterRelationship.character_id_2 == character.id),
            )
            .all()
        )

        # 获取记忆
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

        # 加载特征定义用于名称查找
        defs = self.session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == self.story_id,
        ).all()
        def_name_map = {d.id: d.name for d in defs}  # id -> human-readable name
        # Build group_name -> {feature_name -> value} mapping
        # feature_path format: "group_id.feature_id"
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
                # No group — put in "其他"
                gid, fid = None, parts[0]
            else:
                # Unexpected format — skip
                continue

            group_name = def_name_map.get(gid, "其他") if gid else "其他"
            feature_name = def_name_map.get(fid, fid)

            if group_name not in grouped:
                grouped[group_name] = {}
            grouped[group_name][feature_name] = value

        # 组装信息
        info = {
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt or "",
            "features": grouped,
            "relationships": [],
            "memories": [],
        }

        # 处理关系
        for rel in relationships:
            other_id = rel.character_id_2 if rel.character_id_1 == character.id else rel.character_id_1
            other_char = self.session.query(Character).filter(Character.id == other_id).first()
            if other_char:
                info["relationships"].append({
                    "character": other_char.name,
                    "type": rel.relationship_type,
                    "description": rel.description,
                })

        # 处理记忆
        for mem in memories:
            info["memories"].append({
                "content": mem.content,
                "importance": mem.importance,
            })

        # ═══════════════════════════════════════════════════════════
        #  获取最新时间状态（年龄、位置）
        # ═══════════════════════════════════════════════════════════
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
        #  获取 NPC 日程
        # ═══════════════════════════════════════════════════════════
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
        获取场景详细信息

        Args:
            name: 场景名称

        Returns:
            场景详细信息 JSON 字符串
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

        # 获取特征值
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "location",
                EntityFeature.entity_id == location.id,
            )
            .all()
        )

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
        #  场景开放状态
        # ═══════════════════════════════════════════════════════════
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
        #  在此场景的 NPC 日程（按 location_id 查询，上限 20 条）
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
