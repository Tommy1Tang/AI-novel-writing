"""
事件管理 API

本模块提供事件的 CRUD 操作和状态管理功能。

事件状态流转：
    pending → active → resolved / abandoned
    - pending: 待触发
    - active: 进行中
    - resolved: 已解决
    - abandoned: 已放弃

API 端点：
- GET    /                    获取事件列表（支持按状态筛选）
- POST   /                    创建事件
- GET    /{event_id}          获取事件详情
- PUT    /{event_id}          更新事件
- DELETE /{event_id}          删除事件
- PUT    /{event_id}/status   更新事件状态（状态流转）
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Event
from modules.common.utils import generate_id

router = APIRouter()

# 事件状态流转规则
VALID_STATUS_TRANSITIONS = {
    "pending": ["active"],
    "active": ["resolved", "abandoned"],
}


def _serialize_event(event: Event) -> dict:
    """
    序列化 Event 对象为字典

    Args:
        event: Event 数据库对象

    Returns:
        事件信息字典
    """
    return {
        "id": event.id,
        "story_id": event.story_id,
        "name": event.name,
        "description": event.description,
        "type": event.type,
        "status": event.status,
        "trigger_time": event.trigger_time,
        "trigger_location_id": event.trigger_location_id,
        "trigger_conditions": json.loads(event.trigger_conditions) if event.trigger_conditions else None,
        "visibility": event.visibility,
        "related_characters": json.loads(event.related_characters) if event.related_characters else [],
    }


@router.get("/")
async def list_events(story_id: str, status: Optional[str] = None):
    """
    获取事件列表

    Args:
        story_id: 故事 ID
        status: 按状态筛选（可选）

    Returns:
        事件列表，按创建时间倒序
    """
    session = get_session(story_id)
    try:
        query = session.query(Event).filter(Event.story_id == story_id)
        if status:
            query = query.filter(Event.status == status)
        events = query.order_by(Event.created_at.desc()).all()

        return [_serialize_event(e) for e in events]
    finally:
        session.close()


@router.post("/")
async def create_event(story_id: str, data: dict):
    """
    创建事件

    Args:
        story_id: 故事 ID
        data: 事件数据，包含：
            - name (str): 事件名称
            - description (str): 事件描述
            - type (str): 事件类型
            - trigger_time (str): 触发时间
            - trigger_location_id (str): 触发场景 ID
            - trigger_conditions (dict): 触发条件
            - visibility (str): 可见性（public/restricted）
            - related_characters (list): 关联角色 ID 列表

    Returns:
        创建的事件信息
    """
    session = get_session(story_id)
    try:
        event = Event(
            id=data.get("id", generate_id()),
            story_id=story_id,
            name=data.get("name"),
            description=data.get("description"),
            type=data.get("type"),
            status="pending",
            trigger_time=data.get("trigger_time"),
            trigger_location_id=data.get("trigger_location_id"),
            trigger_conditions=json.dumps(data.get("trigger_conditions"), ensure_ascii=False) if data.get("trigger_conditions") else None,
            visibility=data.get("visibility", "public"),
            related_characters=json.dumps(data.get("related_characters", []), ensure_ascii=False),
        )
        session.add(event)
        session.commit()
        session.refresh(event)

        return _serialize_event(event)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/{event_id}")
async def get_event(story_id: str, event_id: str):
    """
    获取事件详情

    Args:
        story_id: 故事 ID
        event_id: 事件 ID

    Returns:
        事件详细信息
    """
    session = get_session(story_id)
    try:
        event = session.query(Event).filter(
            Event.id == event_id,
            Event.story_id == story_id
        ).first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        return _serialize_event(event)
    finally:
        session.close()


@router.put("/{event_id}")
async def update_event(story_id: str, event_id: str, data: dict):
    """
    更新事件

    Args:
        story_id: 故事 ID
        event_id: 事件 ID
        data: 更新数据

    Returns:
        更新后的事件信息
    """
    session = get_session(story_id)
    try:
        event = session.query(Event).filter(
            Event.id == event_id,
            Event.story_id == story_id
        ).first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        if "name" in data:
            event.name = data["name"]
        if "description" in data:
            event.description = data["description"]
        if "type" in data:
            event.type = data["type"]
        if "trigger_time" in data:
            event.trigger_time = data["trigger_time"]
        if "trigger_location_id" in data:
            event.trigger_location_id = data["trigger_location_id"]
        if "trigger_conditions" in data:
            event.trigger_conditions = json.dumps(data["trigger_conditions"], ensure_ascii=False) if data["trigger_conditions"] else None
        if "visibility" in data:
            event.visibility = data["visibility"]
        if "related_characters" in data:
            event.related_characters = json.dumps(data["related_characters"], ensure_ascii=False)

        session.commit()
        session.refresh(event)

        return _serialize_event(event)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{event_id}")
async def delete_event(story_id: str, event_id: str):
    """
    删除事件

    Args:
        story_id: 故事 ID
        event_id: 事件 ID

    Returns:
        {"success": true, "message": "Event deleted"}
    """
    session = get_session(story_id)
    try:
        event = session.query(Event).filter(
            Event.id == event_id,
            Event.story_id == story_id
        ).first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        session.delete(event)
        session.commit()

        return {"success": True, "message": "Event deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{event_id}/status")
async def update_event_status(story_id: str, event_id: str, data: dict):
    """
    更新事件状态

    按照状态流转规则推进：pending → active → resolved / abandoned

    Args:
        story_id: 故事 ID
        event_id: 事件 ID
        data: {"status": "new_status"}

    Returns:
        更新后的事件信息
    """
    session = get_session(story_id)
    try:
        event = session.query(Event).filter(
            Event.id == event_id,
            Event.story_id == story_id
        ).first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        new_status = data.get("status")
        if not new_status:
            raise HTTPException(status_code=400, detail="status is required")

        allowed = VALID_STATUS_TRANSITIONS.get(event.status, [])
        if new_status not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot transition from '{event.status}' to '{new_status}'. Allowed: {allowed}"
            )

        event.status = new_status
        session.commit()
        session.refresh(event)

        return _serialize_event(event)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
