"""
伏笔管理 API

本模块提供伏笔的 CRUD 操作和状态管理功能。

伏笔状态流转：
    pending → ready → activated
    - pending: 已埋设，等待条件成熟
    - ready: 条件已满足，可以回收
    - activated: 已回收/揭示

API 端点：
- GET    /                          获取伏笔列表（支持按状态筛选）
- GET    /{foreshadow_id}           获取伏笔详情
- POST   /                          创建伏笔
- PUT    /{foreshadow_id}           更新伏笔
- DELETE /{foreshadow_id}           删除伏笔
- PUT    /{foreshadow_id}/activate  激活伏笔（状态推进）
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Foreshadow
from modules.common.utils import generate_id

router = APIRouter()

# 伏笔状态转换规则
STATUS_TRANSITIONS = {
    "pending": ["ready"],      # pending 只能转为 ready
    "ready": ["activated"],    # ready 只能转为 activated
    "activated": []            # activated 是终态
}


def _serialize_foreshadow(f: Foreshadow) -> dict:
    """
    序列化伏笔对象

    Args:
        f: Foreshadow 数据库对象

    Returns:
        伏笔信息字典，JSON 字段会被解析
    """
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
    """
    获取伏笔列表

    Args:
        story_id: 故事 ID
        status: 按状态筛选（可选）

    Returns:
        伏笔列表，按创建时间倒序
    """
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
    """
    获取伏笔详情

    Args:
        story_id: 故事 ID
        foreshadow_id: 伏笔 ID

    Returns:
        伏笔详细信息
    """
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
    """
    创建伏笔

    Args:
        story_id: 故事 ID
        data: 伏笔数据，必填：
            - content (str): 伏笔内容描述
            可选：
            - chapter_created (int): 埋设章节号
            - activation_conditions (dict): 激活条件
            - related_characters (list): 关联角色 ID 列表
            - related_locations (list): 关联场景 ID 列表

    Returns:
        创建的伏笔信息
    """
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
    """
    更新伏笔

    Args:
        story_id: 故事 ID
        foreshadow_id: 伏笔 ID
        data: 更新数据

    Returns:
        更新后的伏笔信息
    """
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
    """
    删除伏笔

    Args:
        story_id: 故事 ID
        foreshadow_id: 伏笔 ID

    Returns:
        {"success": true, "message": "Foreshadow deleted"}
    """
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
    """
    激活伏笔（推进状态）

    伏笔状态流转：pending → ready → activated
    每次调用推进一步，activated 是终态。

    Args:
        story_id: 故事 ID
        foreshadow_id: 伏笔 ID
        data: 可选参数：
            - activation_chapter (int): 伏笔回收的章节号（activated 时使用）

    Returns:
        更新后的伏笔信息
    """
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

        # 如果是最终激活，记录回收章节号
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
