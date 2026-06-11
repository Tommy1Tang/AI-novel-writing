"""
任务管理 API

本模块提供任务的 CRUD 操作和状态管理功能。

任务状态流转：
    locked → ready → active → completed / failed
    - locked: 锁定，前置条件未满足
    - ready: 就绪，可以接受
    - active: 进行中
    - completed: 已完成
    - failed: 已失败

API 端点：
- POST   /                     创建任务
- GET    /                     获取任务列表（支持按状态筛选）
- GET    /{quest_id}           获取任务详情
- PUT    /{quest_id}           更新任务
- DELETE /{quest_id}           删除任务
- PUT    /{quest_id}/status    更新任务状态（状态流转）
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Quest
from modules.common.utils import generate_id

router = APIRouter()

# 任务状态流转规则
VALID_STATUS_TRANSITIONS = {
    "locked": ["ready"],
    "ready": ["active"],
    "active": ["completed", "failed"],
}


def _quest_to_dict(quest: Quest) -> dict:
    """
    将 Quest 对象转换为字典

    JSON 字段会被解析为 Python 对象。

    Args:
        quest: Quest 数据库对象

    Returns:
        任务信息字典
    """
    return {
        "id": quest.id,
        "story_id": quest.story_id,
        "name": quest.name,
        "description": quest.description,
        "type": quest.type,
        "status": quest.status,
        "prerequisite_quests": json.loads(quest.prerequisite_quests) if quest.prerequisite_quests else [],
        "prerequisite_events": json.loads(quest.prerequisite_events) if quest.prerequisite_events else [],
        "start_time": quest.start_time,
        "deadline": quest.deadline,
        "related_location_id": quest.related_location_id,
        "related_characters": json.loads(quest.related_characters) if quest.related_characters else [],
        "rewards": json.loads(quest.rewards) if quest.rewards else [],
    }


@router.post("/")
async def create_quest(story_id: str, data: dict):
    """
    创建任务

    Args:
        story_id: 故事 ID
        data: 任务数据，包含：
            - name (str): 任务名称
            - description (str): 任务描述
            - type (str): 任务类型
            - status (str): 初始状态，默认 locked
            - prerequisite_quests (list): 前置任务 ID 列表
            - prerequisite_events (list): 前置事件 ID 列表
            - start_time (str): 开始时间
            - deadline (str): 截止时间
            - related_location_id (str): 关联场景 ID
            - related_characters (list): 关联角色 ID 列表
            - rewards (list): 奖励列表

    Returns:
        创建的任务信息
    """
    session = get_session(story_id)
    try:
        quest = Quest(
            id=data.get("id", generate_id()),
            story_id=story_id,
            name=data.get("name"),
            description=data.get("description"),
            type=data.get("type"),
            status=data.get("status", "locked"),
            prerequisite_quests=json.dumps(data.get("prerequisite_quests", []), ensure_ascii=False),
            prerequisite_events=json.dumps(data.get("prerequisite_events", []), ensure_ascii=False),
            start_time=data.get("start_time"),
            deadline=data.get("deadline"),
            related_location_id=data.get("related_location_id"),
            related_characters=json.dumps(data.get("related_characters", []), ensure_ascii=False),
            rewards=json.dumps(data.get("rewards", []), ensure_ascii=False),
        )
        session.add(quest)
        session.commit()
        session.refresh(quest)

        return _quest_to_dict(quest)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_quests(story_id: str, status: Optional[str] = None):
    """
    获取任务列表

    Args:
        story_id: 故事 ID
        status: 按状态筛选（可选）

    Returns:
        任务列表，按创建时间排序
    """
    session = get_session(story_id)
    try:
        query = session.query(Quest).filter(Quest.story_id == story_id)

        if status:
            query = query.filter(Quest.status == status)

        quests = query.order_by(Quest.created_at).all()

        return [_quest_to_dict(q) for q in quests]
    finally:
        session.close()


@router.get("/{quest_id}")
async def get_quest(story_id: str, quest_id: str):
    """
    获取任务详情

    Args:
        story_id: 故事 ID
        quest_id: 任务 ID

    Returns:
        任务详细信息
    """
    session = get_session(story_id)
    try:
        quest = session.query(Quest).filter(
            Quest.id == quest_id,
            Quest.story_id == story_id
        ).first()

        if not quest:
            raise HTTPException(status_code=404, detail="Quest not found")

        return _quest_to_dict(quest)
    finally:
        session.close()


@router.put("/{quest_id}")
async def update_quest(story_id: str, quest_id: str, data: dict):
    """
    更新任务

    Args:
        story_id: 故事 ID
        quest_id: 任务 ID
        data: 更新数据

    Returns:
        更新后的任务信息
    """
    session = get_session(story_id)
    try:
        quest = session.query(Quest).filter(
            Quest.id == quest_id,
            Quest.story_id == story_id
        ).first()

        if not quest:
            raise HTTPException(status_code=404, detail="Quest not found")

        if "name" in data:
            quest.name = data["name"]
        if "description" in data:
            quest.description = data["description"]
        if "type" in data:
            quest.type = data["type"]
        if "prerequisite_quests" in data:
            quest.prerequisite_quests = json.dumps(data["prerequisite_quests"], ensure_ascii=False)
        if "prerequisite_events" in data:
            quest.prerequisite_events = json.dumps(data["prerequisite_events"], ensure_ascii=False)
        if "start_time" in data:
            quest.start_time = data["start_time"]
        if "deadline" in data:
            quest.deadline = data["deadline"]
        if "related_location_id" in data:
            quest.related_location_id = data["related_location_id"]
        if "related_characters" in data:
            quest.related_characters = json.dumps(data["related_characters"], ensure_ascii=False)
        if "rewards" in data:
            quest.rewards = json.dumps(data["rewards"], ensure_ascii=False)

        session.commit()
        session.refresh(quest)

        return _quest_to_dict(quest)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{quest_id}")
async def delete_quest(story_id: str, quest_id: str):
    """
    删除任务

    Args:
        story_id: 故事 ID
        quest_id: 任务 ID

    Returns:
        {"success": true, "message": "Quest deleted"}
    """
    session = get_session(story_id)
    try:
        quest = session.query(Quest).filter(
            Quest.id == quest_id,
            Quest.story_id == story_id
        ).first()

        if not quest:
            raise HTTPException(status_code=404, detail="Quest not found")

        session.delete(quest)
        session.commit()

        return {"success": True, "message": "Quest deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{quest_id}/status")
async def update_quest_status(story_id: str, quest_id: str, data: dict):
    """
    更新任务状态

    按照状态流转规则推进任务状态：locked → ready → active → completed / failed

    Args:
        story_id: 故事 ID
        quest_id: 任务 ID
        data: {"status": "new_status"}

    Returns:
        更新后的任务信息
    """
    session = get_session(story_id)
    try:
        quest = session.query(Quest).filter(
            Quest.id == quest_id,
            Quest.story_id == story_id
        ).first()

        if not quest:
            raise HTTPException(status_code=404, detail="Quest not found")

        new_status = data.get("status")
        if not new_status:
            raise HTTPException(status_code=400, detail="status is required")

        current_status = quest.status
        allowed_transitions = VALID_STATUS_TRANSITIONS.get(current_status, [])

        if new_status not in allowed_transitions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status transition: {current_status} -> {new_status}. Allowed: {allowed_transitions}"
            )

        quest.status = new_status
        session.commit()
        session.refresh(quest)

        return _quest_to_dict(quest)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
