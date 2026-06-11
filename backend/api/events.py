# 事件管理 API
from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Event
from modules.common.utils import generate_id

router = APIRouter()

# 合法的状态转换
VALID_STATUS_TRANSITIONS = {
    "pending": ["active"],
    "active": ["resolved", "abandoned"],
}


@router.get("/")
async def list_events(story_id: str, status: Optional[str] = None):
    """获取事件列表（支持按 status 筛选）"""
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
    """创建事件"""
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
    """获取事件详情"""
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
    """更新事件"""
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
    """删除事件"""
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
    """更新事件状态（pending → active → resolved / abandoned）"""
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


def _serialize_event(event: Event) -> dict:
    """序列化 Event 对象为字典"""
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
