"""
时间线 API

提供章节时间线记录和时间检查点管理。

API 端点：
- GET    /chapters/{cid}/timeline          获取章节时间线
- POST   /chapters/{cid}/timeline          创建章节时间线
- GET    /timeline                         获取时间线摘要
- POST   /time-checkpoints                 保存时间检查点
- GET    /time-checkpoints                 获取检查点列表
- POST   /time-checkpoints/{cpid}/restore  恢复到检查点
- DELETE /time-checkpoints/{cpid}          删除检查点
"""

import json
from fastapi import APIRouter, HTTPException
from modules.common.database import get_session
from modules.common.models import ChapterTimeline, TimeCheckpoint, StoryCalendar
from modules.common.utils import generate_id

router = APIRouter()


# ═══════════════════════════════════════════════════════════════
#  章节时间线
# ═══════════════════════════════════════════════════════════════

@router.get("/chapters/{chapter_id}/timeline")
async def get_chapter_timeline(story_id: str, chapter_id: str):
    """获取章节时间线"""
    session = get_session(story_id)
    try:
        timeline = session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == story_id,
            ChapterTimeline.chapter_id == chapter_id
        ).first()
        if not timeline:
            raise HTTPException(status_code=404, detail="时间线不存在")
        return _format_timeline(timeline)
    finally:
        session.close()


@router.post("/chapters/{chapter_id}/timeline")
async def create_chapter_timeline(story_id: str, chapter_id: str, data: dict):
    """创建章节时间线"""
    session = get_session(story_id)
    try:
        tl = ChapterTimeline(
            id=generate_id(),
            story_id=story_id,
            chapter_id=chapter_id,
            chapter_number=data.get("chapter_number", 0),
            start_era=data.get("start_era"),
            start_year=data.get("start_year"),
            start_season=data.get("start_season"),
            start_month=data.get("start_month"),
            start_day=data.get("start_day"),
            start_period=data.get("start_period"),
            start_total_days=data.get("start_total_days"),
            end_era=data.get("end_era"),
            end_year=data.get("end_year"),
            end_season=data.get("end_season"),
            end_month=data.get("end_month"),
            end_day=data.get("end_day"),
            end_period=data.get("end_period"),
            end_total_days=data.get("end_total_days"),
            days_span=data.get("days_span", 0),
            time_summary=data.get("time_summary"),
            status=data.get("status", "provisional"),
        )
        session.add(tl)
        session.commit()
        session.refresh(tl)
        return _format_timeline(tl)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get("/timeline")
async def get_timeline_summary(story_id: str, chapters: int = 5):
    """获取时间线摘要"""
    session = get_session(story_id)
    try:
        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        current_chapter = cal.current_chapter if cal else 0

        chapter_times = session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == story_id,
            ChapterTimeline.chapter_number > max(0, current_chapter - chapters)
        ).order_by(ChapterTimeline.chapter_number).all()

        return {
            "current_chapter": current_chapter,
            "timeline": [_format_timeline(ct) for ct in chapter_times],
            "total_span": sum(ct.days_span or 0 for ct in chapter_times),
        }
    finally:
        session.close()


def _format_timeline(tl: ChapterTimeline) -> dict:
    return {
        "id": tl.id,
        "chapter_id": tl.chapter_id,
        "chapter_number": tl.chapter_number,
        "start": {"era": tl.start_era, "year": tl.start_year, "season": tl.start_season,
                   "month": tl.start_month, "day": tl.start_day, "period": tl.start_period,
                   "total_days": tl.start_total_days},
        "end": {"era": tl.end_era, "year": tl.end_year, "season": tl.end_season,
                 "month": tl.end_month, "day": tl.end_day, "period": tl.end_period,
                 "total_days": tl.end_total_days},
        "days_span": tl.days_span,
        "time_summary": tl.time_summary,
        "status": tl.status,
    }


# ═══════════════════════════════════════════════════════════════
#  时间检查点（闪回恢复用）
# ═══════════════════════════════════════════════════════════════

@router.post("/time-checkpoints")
async def save_checkpoint(story_id: str, data: dict):
    """保存时间检查点"""
    session = get_session(story_id)
    try:
        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        if not cal:
            raise HTTPException(status_code=400, detail="时间未初始化")

        cp = TimeCheckpoint(
            id=generate_id(),
            story_id=story_id,
            label=data.get("label", "未命名"),
            era=cal.era, year=cal.year, season=cal.season,
            month=cal.month, day=cal.day, period=cal.period,
            total_days=cal.total_days,
            chapter_number=cal.current_chapter,
        )
        session.add(cp)
        session.commit()
        session.refresh(cp)
        return {
            "id": cp.id, "label": cp.label,
            "time": {"era": cp.era, "year": cp.year, "season": cp.season,
                      "month": cp.month, "day": cp.day, "total_days": cp.total_days},
        }
    except HTTPException: raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get("/time-checkpoints")
async def list_checkpoints(story_id: str):
    """获取检查点列表"""
    session = get_session(story_id)
    try:
        cps = session.query(TimeCheckpoint).filter(
            TimeCheckpoint.story_id == story_id
        ).order_by(TimeCheckpoint.created_at.desc()).all()
        return [{"id": cp.id, "label": cp.label, "era": cp.era, "year": cp.year,
                  "season": cp.season, "total_days": cp.total_days,
                  "chapter_number": cp.chapter_number,
                  "created_at": str(cp.created_at)} for cp in cps]
    finally:
        session.close()


@router.post("/time-checkpoints/{checkpoint_id}/restore")
async def restore_checkpoint(story_id: str, checkpoint_id: str):
    """恢复到指定检查点"""
    session = get_session(story_id)
    try:
        cp = session.query(TimeCheckpoint).filter(
            TimeCheckpoint.id == checkpoint_id,
            TimeCheckpoint.story_id == story_id
        ).first()
        if not cp:
            raise HTTPException(status_code=404, detail="检查点不存在")

        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        if not cal:
            raise HTTPException(status_code=400, detail="时间未初始化")

        cal.era = cp.era
        cal.year = cp.year
        cal.season = cp.season
        cal.month = cp.month
        cal.day = cp.day
        cal.period = cp.period
        cal.total_days = cp.total_days
        cal.time_description = f"{cp.label}（已恢复）"
        session.commit()

        return {
            "success": True,
            "message": f"已恢复到检查点「{cp.label}」",
            "restored_time": {"era": cal.era, "year": cal.year, "season": cal.season,
                               "month": cal.month, "day": cal.day, "total_days": cal.total_days},
        }
    except HTTPException: raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.delete("/time-checkpoints/{checkpoint_id}")
async def delete_checkpoint(story_id: str, checkpoint_id: str):
    """删除检查点"""
    session = get_session(story_id)
    try:
        cp = session.query(TimeCheckpoint).filter(
            TimeCheckpoint.id == checkpoint_id,
            TimeCheckpoint.story_id == story_id
        ).first()
        if not cp:
            raise HTTPException(status_code=404, detail="检查点不存在")
        session.delete(cp)
        session.commit()
        return {"success": True}
    except HTTPException: raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
