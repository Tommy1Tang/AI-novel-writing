"""
时间线 API (Timeline API)

本模块提供章节时间线记录和时间检查点管理功能。

1. 章节时间线（ChapterTimeline）：
   记录每个章节的起止时间，用于可视化展示故事的时间节奏。
   支持时间跳跃和闪回章节的标注（通过 status 字段区分）。

2. 时间检查点（TimeCheckpoint）：
   用于闪回叙事和时间跳跃后的状态恢复。
   在闪回场景开始前保存当前时间快照，场景结束后一键恢复。

时间线 status 值：
- provisional: 暂定时间线（章节刚刚生成，时间待确认）
- confirmed:   已确认时间线（章节确认保存后）
- flashback:   闪回章节（时间顺序上为回忆/倒叙）
- time_jump:   时间跳跃（章节之间有显著时间间隔）

API 端点：
- GET    /chapters/{cid}/timeline           获取章节时间线
- POST   /chapters/{cid}/timeline           创建章节时间线
- GET    /timeline                          获取时间线摘要
- POST   /time-checkpoints                  保存时间检查点
- GET    /time-checkpoints                  获取检查点列表
- POST   /time-checkpoints/{cpid}/restore   恢复到检查点
- DELETE /time-checkpoints/{cpid}           删除检查点

关键设计模式：
- get_session → 操作 → finally close 会话生命周期
- HTTPException 404：资源不存在
- HTTPException 400：前置条件不满足（如时间未初始化）
- 检查点 restore：将 StoryCalendar 恢复为检查点的快照值
"""

import json
from fastapi import APIRouter, HTTPException
from modules.common.database import get_session
from modules.common.models import ChapterTimeline, TimeCheckpoint, StoryCalendar
from modules.common.utils import generate_id

router = APIRouter()


def _format_timeline(tl: ChapterTimeline) -> dict:
    """
    将 ChapterTimeline ORM 对象序列化为前端可用的 JSON 字典。

    start 和 end 分别封装为嵌套字典，包含完整的时间组件，
    方便前端直接使用 total_days 进行时间计算。

    Args:
        tl: ChapterTimeline ORM 数据库对象

    Returns:
        dict: 时间线信息字典，包含起止时间、时间跨度、摘要和状态
    """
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
        "days_span": tl.days_span,        # 时间跨度（天）
        "time_summary": tl.time_summary,  # 时间描述摘要
        "status": tl.status,              # provisional/confirmed/flashback/time_jump
    }


# ═══════════════════════════════════════════════════════════════
#  章节时间线 (Chapter Timeline)
#  记录每个章节的起止时间，支持按章节号范围查询。
# ═══════════════════════════════════════════════════════════════

@router.get("/chapters/{chapter_id}/timeline")
async def get_chapter_timeline(story_id: str, chapter_id: str):
    """
    获取指定章节的时间线记录。

    每个章节有唯一的起止时间记录，
    用于时间线视图展示和 LLM 的时间一致性检查。

    Args:
        story_id: 所属故事 ID（路径参数）
        chapter_id: 目标章节 ID（路径参数）

    Returns:
        dict: 章节时间线信息（经 _format_timeline 格式化）

    Raises:
        HTTPException 404: 时间线记录不存在
    """
    session = get_session(story_id)
    try:
        # 查询章节时间线（联合 story_id 和 chapter_id）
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
    """
    创建章节的时间线记录。

    章节生成后调用此接口记录其起止时间。
    包含完整的时间组件（年/月/日/时段）和 total_days 基准值。
    默认 status 为 provisional（暂定），确认后改为 confirmed。

    Args:
        story_id: 所属故事 ID（路径参数）
        chapter_id: 章节 ID（路径参数）
        data: 时间线数据（请求体 JSON）：
            - chapter_number (int): 章节号
            - start_* / end_*: 起止时间的各组件
            - start_total_days / end_total_days: 起止 total_days
            - days_span (int): 时间跨度
            - time_summary (str): 时间描述
            - status (str): 状态，默认 provisional

    Returns:
        dict: 创建成功的时间线信息
    """
    session = get_session(story_id)
    try:
        # 构造 ChapterTimeline ORM 对象
        tl = ChapterTimeline(
            id=generate_id(),
            story_id=story_id,
            chapter_id=chapter_id,
            chapter_number=data.get("chapter_number", 0),
            # 起始时间组件
            start_era=data.get("start_era"),
            start_year=data.get("start_year"),
            start_season=data.get("start_season"),
            start_month=data.get("start_month"),
            start_day=data.get("start_day"),
            start_period=data.get("start_period"),
            start_total_days=data.get("start_total_days"),
            # 结束时间组件
            end_era=data.get("end_era"),
            end_year=data.get("end_year"),
            end_season=data.get("end_season"),
            end_month=data.get("end_month"),
            end_day=data.get("end_day"),
            end_period=data.get("end_period"),
            end_total_days=data.get("end_total_days"),
            days_span=data.get("days_span", 0),
            time_summary=data.get("time_summary"),
            status=data.get("status", "provisional"),  # 默认暂定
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
    """
    获取时间线摘要信息。

    返回最近 N 个章节的时间线记录和总时间跨度。
    用于前端时间线视图的概览展示。

    Args:
        story_id: 所属故事 ID（路径参数）
        chapters: 最近章节数量（查询参数，默认 5）

    Returns:
        dict: 包含当前章节号、时间线列表和总跨度
    """
    session = get_session(story_id)
    try:
        # 获取当前章节号
        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        current_chapter = cal.current_chapter if cal else 0

        # 查询最近 N 个章节的时间线（按章节号正序）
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


# ═══════════════════════════════════════════════════════════════
#  时间检查点 (Time Checkpoint)
#  用于闪回叙事：保存当前时间 → 跳转到过去 → 恢复
# ═══════════════════════════════════════════════════════════════

@router.post("/time-checkpoints")
async def save_checkpoint(story_id: str, data: dict):
    """
    保存当前时间为一个检查点。

    在闪回场景开始前调用，保存当前时间快照。
    闪回结束后可通过 restore 接口一键恢复。

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 检查点数据（请求体 JSON）：
            - label (str, optional): 检查点标签，默认"未命名"

    Returns:
        dict: 包含检查点 ID、标签和保存的时间快照
    """
    session = get_session(story_id)
    try:
        # 获取当前日历状态作为检查点快照
        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        if not cal:
            raise HTTPException(status_code=400, detail="时间未初始化")

        # 从日历当前值创建检查点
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
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get("/time-checkpoints")
async def list_checkpoints(story_id: str):
    """
    获取故事的所有时间检查点列表。

    按创建时间倒序排列，最新的检查点排在最前面。
    用于前端检查点管理界面的列表展示。

    Args:
        story_id: 所属故事 ID（路径参数）

    Returns:
        list[dict]: 检查点列表，包含 ID、标签、时间快照和创建时间
    """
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
    """
    将故事时间恢复到指定检查点的快照。

    此操作用于闪回叙事场景：
    1. 闪回前：save_checkpoint 保存当前时间
    2. 闪回中：时间跳跃到过去
    3. 闪回后：restore_checkpoint 恢复到闪回前的时间

    Args:
        story_id: 所属故事 ID（路径参数）
        checkpoint_id: 检查点 ID（路径参数）

    Returns:
        dict: 恢复确认信息和恢复后的时间快照

    Raises:
        HTTPException 404: 检查点不存在
        HTTPException 400: 故事时间未初始化
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找检查点
        cp = session.query(TimeCheckpoint).filter(
            TimeCheckpoint.id == checkpoint_id,
            TimeCheckpoint.story_id == story_id
        ).first()
        if not cp:
            raise HTTPException(status_code=404, detail="检查点不存在")

        # 步骤 2：查找故事日历
        cal = session.query(StoryCalendar).filter(
            StoryCalendar.story_id == story_id
        ).first()
        if not cal:
            raise HTTPException(status_code=400, detail="时间未初始化")

        # 步骤 3：将日历时间恢复为检查点的快照值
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
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.delete("/time-checkpoints/{checkpoint_id}")
async def delete_checkpoint(story_id: str, checkpoint_id: str):
    """
    从数据库中物理删除指定的时间检查点。

    注意：此操作不可逆。删除后该检查点无法再用于时间恢复。

    Args:
        story_id: 所属故事 ID（路径参数）
        checkpoint_id: 目标检查点 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True}

    Raises:
        HTTPException 404: 检查点不存在
    """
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
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
