# 伏笔管理 API
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Foreshadow
from modules.common.utils import generate_id

router = APIRouter()

# 伏笔状态转换规则
STATUS_TRANSITIONS = {
    "pending": ["ready"],
    "ready": ["activated"],
    "activated": []
}


def _serialize_foreshadow(f: Foreshadow) -> dict:
    """序列化伏笔对象"""
    return {
        "id": f.id,
        "story_id": f.story_id,
        "chapter_created": f.chapter_created,
        "content": f.content,
        "status": f.status,
        "activation_conditions": json.loads(f.activation_conditions) if f.activation_conditions else None,
        "activation_chapter": f.activation_chapter,
        "related_characters": json.loads(f.related_characters) if f.related_characters else [],
        "related_locations": json.loads(f.related_locations) if f.related_locations else [],
        "result_quest_id": f.result_quest_id,
        "result_event_id": f.result_event_id,
        "created_at": str(f.created_at) if f.created_at else None,
        "updated_at": str(f.updated_at) if f.updated_at else None
    }


@router.get("/")
async def list_foreshadows(story_id: str, status: Optional[str] = Query(None, description="按状态筛选: pending, ready, activated")):
    """获取伏笔列表"""
    session = get_session(story_id)
    try:
        query = session.query(Foreshadow).filter(Foreshadow.story_id == story_id)

        if status:
            query = query.filter(Foreshadow.status == status)

        foreshadows = query.order_by(Foreshadow.created_at.desc()).all()

        return [_serialize_foreshadow(f) for f in foreshadows]
    finally:
        session.close()


@router.get("/{foreshadow_id}")
async def get_foreshadow(story_id: str, foreshadow_id: str):
    """获取伏笔详情"""
    session = get_session(story_id)
    try:
        foreshadow = session.query(Foreshadow).filter(
            Foreshadow.id == foreshadow_id,
            Foreshadow.story_id == story_id
        ).first()

        if not foreshadow:
            raise HTTPException(status_code=404, detail="Foreshadow not found")

        return _serialize_foreshadow(foreshadow)
    finally:
        session.close()


@router.post("/")
async def create_foreshadow(story_id: str, data: dict):
    """创建伏笔"""
    if not data.get("content"):
        raise HTTPException(status_code=400, detail="content is required")

    session = get_session(story_id)
    try:
        foreshadow = Foreshadow(
            id=generate_id(),
            story_id=story_id,
            chapter_created=data.get("chapter_created"),
            content=data["content"],
            status="pending",
            activation_conditions=json.dumps(data.get("activation_conditions"), ensure_ascii=False) if data.get("activation_conditions") else None,
            related_characters=json.dumps(data.get("related_characters", []), ensure_ascii=False),
            related_locations=json.dumps(data.get("related_locations", []), ensure_ascii=False)
        )
        session.add(foreshadow)
        session.commit()
        session.refresh(foreshadow)

        return _serialize_foreshadow(foreshadow)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{foreshadow_id}")
async def update_foreshadow(story_id: str, foreshadow_id: str, data: dict):
    """更新伏笔"""
    session = get_session(story_id)
    try:
        foreshadow = session.query(Foreshadow).filter(
            Foreshadow.id == foreshadow_id,
            Foreshadow.story_id == story_id
        ).first()

        if not foreshadow:
            raise HTTPException(status_code=404, detail="Foreshadow not found")

        if "content" in data:
            foreshadow.content = data["content"]
        if "chapter_created" in data:
            foreshadow.chapter_created = data["chapter_created"]
        if "activation_conditions" in data:
            foreshadow.activation_conditions = json.dumps(data["activation_conditions"], ensure_ascii=False) if data["activation_conditions"] else None
        if "related_characters" in data:
            foreshadow.related_characters = json.dumps(data["related_characters"], ensure_ascii=False)
        if "related_locations" in data:
            foreshadow.related_locations = json.dumps(data["related_locations"], ensure_ascii=False)
        if "result_quest_id" in data:
            foreshadow.result_quest_id = data["result_quest_id"]
        if "result_event_id" in data:
            foreshadow.result_event_id = data["result_event_id"]

        session.commit()
        session.refresh(foreshadow)

        return _serialize_foreshadow(foreshadow)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{foreshadow_id}")
async def delete_foreshadow(story_id: str, foreshadow_id: str):
    """删除伏笔"""
    session = get_session(story_id)
    try:
        foreshadow = session.query(Foreshadow).filter(
            Foreshadow.id == foreshadow_id,
            Foreshadow.story_id == story_id
        ).first()

        if not foreshadow:
            raise HTTPException(status_code=404, detail="Foreshadow not found")

        session.delete(foreshadow)
        session.commit()

        return {"success": True, "message": "Foreshadow deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{foreshadow_id}/activate")
async def activate_foreshadow(story_id: str, foreshadow_id: str, data: dict = {}):
    """激活伏笔 (pending → ready → activated)"""
    session = get_session(story_id)
    try:
        foreshadow = session.query(Foreshadow).filter(
            Foreshadow.id == foreshadow_id,
            Foreshadow.story_id == story_id
        ).first()

        if not foreshadow:
            raise HTTPException(status_code=404, detail="Foreshadow not found")

        current_status = foreshadow.status
        allowed_next = STATUS_TRANSITIONS.get(current_status, [])

        if not allowed_next:
            raise HTTPException(
                status_code=400,
                detail=f"Foreshadow is already '{current_status}', cannot activate further"
            )

        next_status = allowed_next[0]
        foreshadow.status = next_status

        if next_status == "activated":
            foreshadow.activation_chapter = data.get("activation_chapter")

        session.commit()
        session.refresh(foreshadow)

        return _serialize_foreshadow(foreshadow)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
