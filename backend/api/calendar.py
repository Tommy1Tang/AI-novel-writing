"""
故事日历 API (Story Calendar API)

本模块管理故事的当前时间状态。
日历用于记录故事世界的时间流逝，支持自定义时间单位体系。
total_days 是唯一的时间运算基准，所有时间计算都基于它。

时间计算规则：
- 1 年 = 12 月 = 360 天（每月固定 30 天，简化计算）
- 每天分为 4 个时段：morning(早晨) / afternoon(下午) / evening(傍晚) / night(夜晚)
- year = ((total_days - 1) // 360) + 1
- month = (((total_days - 1) % 360) // 30) + 1
- day = ((total_days - 1) % 30) + 1

API 端点：
- GET    /calendar              获取当前时间
- PUT    /calendar              设置时间
- POST   /calendar/advance      推进时间
- POST   /calendar/reset        重置时间
- GET    /calendar/upcoming     获取即将发生的事件/任务

关键设计模式：
- _init_calendar：懒加载创建日历记录，不存在时自动初始化
- total_days 为唯一运算基准，所有时间组件反算得出
- 时间推进时自动检查事件/任务触发器（check_time_triggers）
- 季节通过 SeasonManager 从月份自动推导
"""

import json
from fastapi import APIRouter, HTTPException
from modules.common.database import get_session
from modules.common.models import StoryCalendar, Event, Quest
from modules.common.utils import generate_id
from modules.time.season_manager import SeasonManager
from modules.context.story_tools import check_time_triggers

router = APIRouter()


def _period_name(period: str) -> str:
    """
    将时段英文标识转换为中文名称。

    Args:
        period: 时段英文标识（morning/afternoon/evening/night）

    Returns:
        str: 时段中文名称
    """
    return {
        "morning": "早晨", "afternoon": "下午",
        "evening": "傍晚", "night": "夜晚",
    }.get(period, period)


def _format_calendar(cal: StoryCalendar) -> dict:
    """
    将 StoryCalendar ORM 对象序列化为前端可用的 JSON 字典。

    同时生成 formatted_time（格式化时间字符串）用于展示。
    time_description 用于存储自定义时间描述（如"三更天"）。

    Args:
        cal: StoryCalendar ORM 数据库对象

    Returns:
        dict: 日历信息字典，包含格式化时间和各时间组件
    """
    parts = []
    if cal.era: parts.append(cal.era)
    if cal.year: parts.append(f"第{cal.year}年")
    if cal.season: parts.append(cal.season)
    if cal.month: parts.append(f"{cal.month}月")
    if cal.day: parts.append(f"{cal.day}日")
    if cal.period: parts.append(_period_name(cal.period))

    return {
        "id": cal.id,
        "story_id": cal.story_id,
        "era": cal.era,
        "year": cal.year,
        "season": cal.season,
        "month": cal.month,
        "day": cal.day,
        "period": cal.period,
        "period_name": _period_name(cal.period) if cal.period else None,
        "total_days": cal.total_days,  # 时间运算的基准值
        "time_description": cal.time_description or "·".join(parts),
        "current_chapter": cal.current_chapter,
        "formatted_time": " ".join(parts),  # 前端展示用
    }


def _init_calendar(session, story_id: str) -> StoryCalendar:
    """
    初始化故事日历记录。

    如果数据库中不存在当前故事的日历记录，则自动创建一个
    默认日历（第 1 年 春 1 月 1 日 早晨）。

    这就是「懒加载初始化」模式：用到时如果不存在就自动创建。

    Args:
        session: 数据库会话
        story_id: 故事 ID

    Returns:
        StoryCalendar: 日历 ORM 对象
    """
    cal = session.query(StoryCalendar).filter(
        StoryCalendar.story_id == story_id
    ).first()
    if not cal:
        # 默认初始时间：第 1 年 春 1 月 1 日 早晨
        cal = StoryCalendar(
            id=generate_id(),
            story_id=story_id,
            year=1, season="春", month=1, day=1,
            period="morning", total_days=1,
        )
        session.add(cal)
        session.commit()
    return cal


@router.get("/calendar")
async def get_calendar(story_id: str):
    """
    获取故事当前的日历时间。

    如果日历尚未初始化，会自动创建默认日历。
    返回包含格式化时间字符串的完整时间信息。

    Args:
        story_id: 故事 ID（路径参数）

    Returns:
        dict: 当前时间信息（经 _format_calendar 格式化）
    """
    session = get_session(story_id)
    try:
        # _init_calendar 确保日历记录存在
        cal = _init_calendar(session, story_id)
        return _format_calendar(cal)
    finally:
        session.close()


@router.put("/calendar")
async def set_calendar(story_id: str, data: dict):
    """
    手动设置故事时间。

    用于手动调整时间、闪回场景的初始化、时间跳跃等场景。
    当 year/month/day 变化时，会自动重新计算 total_days。
    当 month 变化且未显式设置 season 时，自动推导季节。

    Args:
        story_id: 故事 ID（路径参数）
        data: 时间设置数据（请求体 JSON）：
            - era/season/period (str, optional): 纪元/季节/时段
            - year/month/day (int, optional): 年/月/日
            - time_description (str, optional): 自定义时间描述

    Returns:
        dict: 更新后的日历信息
    """
    session = get_session(story_id)
    try:
        cal = _init_calendar(session, story_id)

        # 使用 setattr 循环更新多个字段
        for field in ["era", "year", "season", "month", "day", "period", "time_description"]:
            if field in data and data[field] is not None:
                setattr(cal, field, data[field])

        # 从 year/month/day 重新计算 total_days（唯一运算基准）
        if "year" in data or "month" in data or "day" in data:
            y = cal.year or 1
            m = cal.month or 1
            d = cal.day or 1
            cal.total_days = (y - 1) * 360 + (m - 1) * 30 + d

        # 自动更新季节（如果 month 变了且未显式指定 season）
        if cal.month and "season" not in data:
            cal.season = SeasonManager.get_season_from_month(cal.month)

        session.commit()
        session.refresh(cal)
        return _format_calendar(cal)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.put("/calendar/advance")
async def advance_calendar_v2(story_id: str, data: dict):
    """
    推进时间（PUT 方法别名，兼容旧版前端）。

    与 POST /calendar/advance 功能相同。
    """
    return await advance_calendar(story_id, data)


@router.post("/calendar/advance")
async def advance_calendar(story_id: str, data: dict):
    """
    向前推进故事时间。

    这是时间系统的核心操作，所有时间变更都通过此接口完成。
    推进时会：
    1. 记录推进前的时间快照
    2. 根据 days/months/years 计算 total_days 偏移量
    3. 从 total_days 反算各时间组件
    4. 检查时间触发器（自动激活到期的事件和任务）
    5. 返回变化摘要和触发详情

    Args:
        story_id: 故事 ID（路径参数）
        data: 推进参数（请求体 JSON）：
            - days (int, optional): 天数偏移
            - months (int, optional): 月数偏移（1月=30天）
            - years (int, optional): 年数偏移（1年=360天）
            - season (str, optional): 覆盖季节设置
            - period (str, optional): 覆盖时段设置

    Returns:
        dict: 包含推进前/后时间、跨度、触发事件/任务的信息
    """
    session = get_session(story_id)
    try:
        cal = _init_calendar(session, story_id)

        # 记录推进前的时间快照（用于后续对比和触发检查）
        old_time = {
            "era": cal.era, "year": cal.year, "season": cal.season,
            "month": cal.month, "day": cal.day, "period": cal.period,
            "total_days": cal.total_days,
        }

        # 计算偏移量（唯一运算入口：所有时间单位都转为天数）
        total_offset = 0
        total_offset += data.get("days", 0)
        total_offset += data.get("months", 0) * 30  # 1月=30天
        total_offset += data.get("years", 0) * 360  # 1年=360天

        if total_offset > 0:
            cal.total_days = (cal.total_days or 1) + total_offset

        # 从 total_days 反算各时间组件
        td = cal.total_days or 1
        cal.year = ((td - 1) // 360) + 1
        remainder = (td - 1) % 360
        cal.month = (remainder // 30) + 1
        cal.day = (remainder % 30) + 1
        cal.season = SeasonManager.get_season_from_month(cal.month)

        # 覆盖季节/时段（如果请求中提供）
        if data.get("season"):
            cal.season = data["season"]
        if data.get("period"):
            cal.period = data["period"]

        days_span = cal.total_days - old_time["total_days"]

        # 检查时间触发器：自动激活到期的事件和任务
        triggers = check_time_triggers(session, story_id, old_time["total_days"], cal.total_days)
        trigger_detail = ""
        if triggers["activated_events"]:
            trigger_detail += f" 事件触发：{'、'.join(triggers['activated_events'])}。"
        if triggers["activated_quests"]:
            trigger_detail += f" 任务解锁：{'、'.join(triggers['activated_quests'])}。"

        session.commit()
        session.refresh(cal)

        return {
            "success": True,
            "previous_time": old_time,
            "current_time": _format_calendar(cal),
            "days_span": days_span,
            "triggers": triggers,
            "message": (f"时间已推进{days_span}天" if days_span else "时间未变化") + trigger_detail,
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get("/calendar/upcoming")
async def get_upcoming(story_id: str, limit: int = 20):
    """
    获取未来将要触发的事件和可解锁的任务。

    按时间先后排列，用于前端「即将发生的事件」面板展示。
    LLM 通过 get_upcoming_events 工具调用此接口获取信息。
    days_remaining = trigger_total_days - current_days，正值表示还剩多少天。

    Args:
        story_id: 故事 ID（路径参数）
        limit: 最多返回条数（查询参数，默认 20）

    Returns:
        dict: 包含当前时间、待触发事件列表、待解锁任务列表。
              每个事件/任务包含 days_remaining 倒计时字段（<=7 天前端显示红色警告）
    """
    session = get_session(story_id)
    try:
        from modules.common.models import Event, Quest

        # 获取当前时间
        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        current_days = cal.total_days if cal else 1

        # 查询待触发的事件（status=pending, trigger_total_days > 当前时间）
        upcoming_events = session.query(Event).filter(
            Event.story_id == story_id,
            Event.status == "pending",
            Event.trigger_total_days.isnot(None),
            Event.trigger_total_days > current_days,
        ).order_by(Event.trigger_total_days.asc()).limit(limit).all()

        # 查询待解锁的任务（status=locked, start_total_days > 当前时间）
        upcoming_quests = session.query(Quest).filter(
            Quest.story_id == story_id,
            Quest.status == "locked",
            Quest.start_total_days.isnot(None),
            Quest.start_total_days > current_days,
        ).order_by(Quest.start_total_days.asc()).limit(limit).all()

        return {
            "current_time": _format_calendar(cal) if cal else None,
            "total_days": current_days,
            "upcoming_events": [
                {
                    "id": e.id,
                    "name": e.name,
                    "description": e.description,
                    "type": e.type,
                    "trigger_total_days": e.trigger_total_days,
                    "trigger_time": e.trigger_time,
                    "days_remaining": e.trigger_total_days - current_days,  # 倒计时
                }
                for e in upcoming_events
            ],
            "upcoming_quests": [
                {
                    "id": q.id,
                    "name": q.name,
                    "description": q.description,
                    "type": q.type,
                    "start_total_days": q.start_total_days,
                    "start_time": q.start_time,
                    "days_remaining": q.start_total_days - current_days,  # 倒计时
                }
                for q in upcoming_quests
            ],
        }
    finally:
        session.close()


@router.post("/calendar/reset")
async def reset_calendar(story_id: str, data: dict = None):
    """
    重置故事时间到初始状态。

    支持通过请求体指定新的初始时间值，
    未指定时使用默认值（第 1 年 春 1 月 1 日 早晨）。
    重置时 total_days 恢复为 1，current_chapter 清 0。

    Args:
        story_id: 故事 ID（路径参数）
        data: 可选，新的初始时间值（请求体 JSON）

    Returns:
        dict: 重置后的日历信息
    """
    session = get_session(story_id)
    try:
        cal = _init_calendar(session, story_id)

        data = data or {}
        # 更新时间组件，未提供的字段使用默认值
        cal.era = data.get("era")
        cal.year = data.get("year", 1)
        cal.season = data.get("season", "春")
        cal.month = data.get("month", 1)
        cal.day = data.get("day", 1)
        cal.period = data.get("period", "morning")
        cal.total_days = 1  # total_days 基准值重置
        cal.time_description = None
        cal.current_chapter = 0

        session.commit()
        session.refresh(cal)
        return _format_calendar(cal)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
