"""
故事日历 API

管理故事的当前时间状态。

API 端点：
- GET    /calendar              获取当前时间
- PUT    /calendar              设置时间
- POST   /calendar/advance      推进时间
- POST   /calendar/reset        重置时间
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
    """时段→中文名"""
    return {
        "morning": "早晨", "afternoon": "下午",
        "evening": "傍晚", "night": "夜晚",
    }.get(period, period)


def _format_calendar(cal: StoryCalendar) -> dict:
    """格式化日历为字典"""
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
        "total_days": cal.total_days,
        "time_description": cal.time_description or "·".join(parts),
        "current_chapter": cal.current_chapter,
        "formatted_time": " ".join(parts),
    }


def _init_calendar(session, story_id: str) -> StoryCalendar:
    """初始化故事日历（不存在时自动创建）"""
    cal = session.query(StoryCalendar).filter(
        StoryCalendar.story_id == story_id
    ).first()
    if not cal:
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
    """获取当前时间"""
    session = get_session(story_id)
    try:
        cal = _init_calendar(session, story_id)
        return _format_calendar(cal)
    finally:
        session.close()


@router.put("/calendar")
async def set_calendar(story_id: str, data: dict):
    """设置时间（用于手动调整、闪回初始化等）"""
    session = get_session(story_id)
    try:
        cal = _init_calendar(session, story_id)

        for field in ["era", "year", "season", "month", "day", "period", "time_description"]:
            if field in data and data[field] is not None:
                setattr(cal, field, data[field])

        # 从 month/day/year 重新计算 total_days
        if "year" in data or "month" in data or "day" in data:
            y = cal.year or 1
            m = cal.month or 1
            d = cal.day or 1
            cal.total_days = (y - 1) * 360 + (m - 1) * 30 + d

        # 自动更新季节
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
    """推进时间（别名，兼容 PUT 方法）"""
    return await advance_calendar(story_id, data)


@router.post("/calendar/advance")
async def advance_calendar(story_id: str, data: dict):
    """推进时间"""
    session = get_session(story_id)
    try:
        cal = _init_calendar(session, story_id)

        old_time = {
            "era": cal.era, "year": cal.year, "season": cal.season,
            "month": cal.month, "day": cal.day, "period": cal.period,
            "total_days": cal.total_days,
        }

        # 计算 offset（唯一运算入口）
        total_offset = 0
        total_offset += data.get("days", 0)
        total_offset += data.get("months", 0) * 30
        total_offset += data.get("years", 0) * 360

        if total_offset > 0:
            cal.total_days = (cal.total_days or 1) + total_offset

        # 从 total_days 反算 month/day/year/season
        td = cal.total_days or 1
        cal.year = ((td - 1) // 360) + 1
        remainder = (td - 1) % 360
        cal.month = (remainder // 30) + 1
        cal.day = (remainder % 30) + 1
        cal.season = SeasonManager.get_season_from_month(cal.month)

        # 覆盖季节/时段
        if data.get("season"):
            cal.season = data["season"]
        if data.get("period"):
            cal.period = data["period"]

        days_span = cal.total_days - old_time["total_days"]

        # ── 检查时间触发器（自动激活到期的事件和任务） ──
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
    获取未来将要触发的事件和可解锁的任务，按时间先后排列。

    前端用于「即将发生的事件」面板，LLM 通过 get_upcoming_events 工具获取。

    Args:
        story_id: 故事 ID
        limit: 最多返回条数（默认 20）

    Returns:
        dict: 包含当前时间、即将触发的事件列表、即将解锁的任务列表
    """
    session = get_session(story_id)
    try:
        from modules.common.models import Event, Quest

        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        current_days = cal.total_days if cal else 1

        # 待触发的事件（按触发时间升序）
        upcoming_events = session.query(Event).filter(
            Event.story_id == story_id,
            Event.status == "pending",
            Event.trigger_total_days.isnot(None),
            Event.trigger_total_days > current_days,
        ).order_by(Event.trigger_total_days.asc()).limit(limit).all()

        # 待解锁的任务（按 start_total_days 升序）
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
                    "days_remaining": e.trigger_total_days - current_days,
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
                    "days_remaining": q.start_total_days - current_days,
                }
                for q in upcoming_quests
            ],
        }
    finally:
        session.close()


@router.post("/calendar/reset")
async def reset_calendar(story_id: str, data: dict = None):
    """重置时间到初始状态"""
    session = get_session(story_id)
    try:
        cal = _init_calendar(session, story_id)

        data = data or {}
        cal.era = data.get("era")
        cal.year = data.get("year", 1)
        cal.season = data.get("season", "春")
        cal.month = data.get("month", 1)
        cal.day = data.get("day", 1)
        cal.period = data.get("period", "morning")
        cal.total_days = 1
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
