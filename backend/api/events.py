"""
事件管理 API (Event Management API)

本模块提供故事中事件的 CRUD 操作和状态管理功能。
事件是故事剧情中的重要节点，用于描述关键情节的发生与推进。

事件状态流转生命周期：
    pending → active → resolved / abandoned
    - pending:   待触发状态，事件已创建但尚未在剧情中发生
    - active:    进行中状态，事件已在剧情中触发，正在发展
    - resolved:  已解决状态，事件已得到妥善处理或自然结束
    - abandoned: 已放弃状态，事件被跳过或不再继续推进

API 端点说明：
- GET    /                     获取事件列表（支持按状态筛选）
- POST   /                     创建新事件
- GET    /{event_id}           获取指定事件的详细信息
- PUT    /{event_id}           更新指定事件的字段
- DELETE /{event_id}           删除指定事件
- PUT    /{event_id}/status    更新事件状态（严格遵循状态流转规则）
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Event
from modules.common.utils import generate_id

router = APIRouter()

# ---------------------------------------------------------------------------
# 事件状态流转规则 (State Machine)
# 定义每个状态允许转换到的下一个状态，严格限制非法状态跳转。
# 状态机设计确保事件生命周期不可逆：
#   pending → active → resolved / abandoned
# 例如：pending 状态下只能转为 active，不能直接跳转到 resolved。
# ---------------------------------------------------------------------------
VALID_STATUS_TRANSITIONS = {
    "pending": ["active"],               # 待触发 → 进行中
    "active": ["resolved", "abandoned"], # 进行中 → 已解决 / 已放弃
}


def _serialize_event(event: Event) -> dict:
    """
    将 Event ORM 对象序列化为前端可用的 JSON 字典。

    对 trigger_conditions 和 related_characters 这两个 JSON 字段做反序列化，
    确保返回给前端的是 Python 对象而非原始 JSON 字符串。

    Args:
        event: Event ORM 数据库对象（SQLAlchemy 模型实例）

    Returns:
        dict: 事件信息字典，包含所有字段的规范化表示：
            - id / story_id: 主键和外键
            - name / description: 事件基本描述
            - type / status: 事件类型和当前生命周期状态
            - trigger_time / trigger_location_id: 触发条件和关联场景
            - trigger_total_days: 与日历对齐的精确天数触发点
            - trigger_conditions: JSON 反序列化后的触发条件对象
            - visibility: 可见性（public/restricted）
            - related_characters: 关联的角色 ID 列表
    """
    return {
        "id": event.id,
        "story_id": event.story_id,
        "name": event.name,
        "description": event.description,
        "type": event.type,
        "status": event.status,
        "trigger_time": event.trigger_time,
        "trigger_total_days": event.trigger_total_days,
        "trigger_location_id": event.trigger_location_id,
        # trigger_conditions 在数据库中存为 JSON 字符串，反序列化为 dict
        "trigger_conditions": json.loads(event.trigger_conditions) if event.trigger_conditions else None,
        "visibility": event.visibility,
        # related_characters 在数据库中存为 JSON 字符串，反序列化为 list
        "related_characters": json.loads(event.related_characters) if event.related_characters else [],
    }


@router.get("/")
async def list_events(story_id: str, status: Optional[str] = None):
    """
    获取事件列表，支持按状态筛选。

    返回的事件列表按创建时间倒序排列，最新的事件排在最前面。

    Args:
        story_id: 所属故事的 ID（路径参数）
        status: 状态筛选条件（查询参数，可选），
                可选值：pending / active / resolved / abandoned

    Returns:
        list[dict]: 事件信息字典列表，每个元素由 _serialize_event 序列化

    设计要点：
        - 查询参数通过 Optional[str] 声明可选
        - 筛选条件按需追加到 query chain
        - session 在 finally 中确保关闭
    """
    session = get_session(story_id)
    try:
        # 步骤 1：构建基础查询，按 story_id 过滤
        query = session.query(Event).filter(Event.story_id == story_id)
        # 步骤 2：如果传入了 status 参数，追加状态过滤
        if status:
            query = query.filter(Event.status == status)
        # 步骤 3：按创建时间倒序排列
        events = query.order_by(Event.created_at.desc()).all()

        return [_serialize_event(e) for e in events]
    finally:
        session.close()


@router.post("/")
async def create_event(story_id: str, data: dict):
    """
    创建新事件。

    事件创建时默认状态为 pending（待触发）。
    JSON 类型的字段（trigger_conditions、related_characters）在入库前会被 json.dumps 序列化。

    Args:
        story_id: 所属故事的 ID（路径参数）
        data: 事件创建数据（请求体 JSON），支持字段：
            - name (str): 事件名称（推荐填写）
            - description (str): 事件描述说明
            - type (str): 事件类型分类
            - id (str, optional): 自定义 ID，不传则自动生成
            - trigger_time (str, optional): 计划触发时间（自由文本描述）
            - trigger_total_days (int, optional): 计划触发总天数（与日历对齐的精确触发点）
            - trigger_location_id (str, optional): 触发时所在场景 ID
            - trigger_conditions (dict, optional): 触发条件（JSON 对象）
            - visibility (str, optional): 可见性，默认 "public"
            - related_characters (list, optional): 关联角色 ID 列表

    Returns:
        dict: 创建成功的事件信息（经过 _serialize_event 序列化）

    Raises:
        HTTPException 400: 数据校验失败或数据库写入异常时抛出
    """
    session = get_session(story_id)
    try:
        # 构造 Event ORM 对象，status 默认 "pending"
        event = Event(
            id=data.get("id", generate_id()),
            story_id=story_id,
            name=data.get("name"),
            description=data.get("description"),
            type=data.get("type"),
            status="pending",  # 新事件默认待触发状态
            trigger_time=data.get("trigger_time"),
            trigger_total_days=data.get("trigger_total_days"),
            trigger_location_id=data.get("trigger_location_id"),
            # JSON 字段需序列化为字符串再入库
            trigger_conditions=json.dumps(data.get("trigger_conditions"), ensure_ascii=False) if data.get("trigger_conditions") else None,
            visibility=data.get("visibility", "public"),
            related_characters=json.dumps(data.get("related_characters", []), ensure_ascii=False),
        )
        session.add(event)
        session.commit()
        session.refresh(event)

        return _serialize_event(event)
    except Exception as e:
        session.rollback()  # 异常时回滚，保证数据一致性
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/{event_id}")
async def get_event(story_id: str, event_id: str):
    """
    获取指定事件的详细信息。

    通过 story_id（所属故事）和 event_id（事件 ID）联合查询，
    确保只能访问当前故事范围内的事件。

    Args:
        story_id: 所属故事的 ID（路径参数）
        event_id: 目标事件的 ID（路径参数）

    Returns:
        dict: 事件详细信息（经过 _serialize_event 序列化）

    Raises:
        HTTPException 404: 事件不存在或不属于当前故事

    设计要点：
        - 联合主键查询：同时过滤 id 和 story_id
        - entity not found → HTTPException 404（所有文件一致的标准模式）
    """
    session = get_session(story_id)
    try:
        # 联合查询：事件 ID + 所属故事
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
    更新事件的指定字段（部分更新/PATCH 语义）。

    仅更新请求体中存在的字段，未传字段保持不变。
    支持更新 name, description, type, trigger_time,
    trigger_location_id, trigger_conditions, visibility, related_characters。
    注意：status 字段应使用 /{event_id}/status 端点更新。

    Args:
        story_id: 所属故事的 ID（路径参数）
        event_id: 目标事件的 ID（路径参数）
        data: 需要更新的字段字典（请求体 JSON）

    Returns:
        dict: 更新后的事件信息

    Raises:
        HTTPException 404: 事件不存在
        HTTPException 400: 数据库写入异常时抛出
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标事件
        event = session.query(Event).filter(
            Event.id == event_id,
            Event.story_id == story_id
        ).first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        # 步骤 2：部分更新——只修改请求体中显式提供的字段
        if "name" in data:
            event.name = data["name"]
        if "description" in data:
            event.description = data["description"]
        if "type" in data:
            event.type = data["type"]
        if "trigger_time" in data:
            event.trigger_time = data["trigger_time"]
        if "trigger_total_days" in data:
            event.trigger_total_days = data["trigger_total_days"]
        if "trigger_location_id" in data:
            event.trigger_location_id = data["trigger_location_id"]
        if "trigger_conditions" in data:
            # JSON 字段需要先序列化再存入数据库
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
    从数据库中物理删除指定事件。

    注意：此操作不可逆，数据会从 story.db 中永久移除。
    如需标记事件为不再推进，建议使用 /{event_id}/status 更新状态为 "abandoned"。

    Args:
        story_id: 所属故事的 ID（路径参数）
        event_id: 目标事件的 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Event deleted"}

    Raises:
        HTTPException 404: 事件不存在
        HTTPException 400: 数据库删除异常
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标事件
        event = session.query(Event).filter(
            Event.id == event_id,
            Event.story_id == story_id
        ).first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        # 步骤 2：物理删除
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
    更新事件的生命周期状态（状态机流转）。

    严格按照 VALID_STATUS_TRANSITIONS 定义的状态流转规则推进：
      pending → active → resolved / abandoned
    不允许跳过中间状态或逆向流转。

    Args:
        story_id: 所属故事的 ID（路径参数）
        event_id: 目标事件的 ID（路径参数）
        data: 状态更新请求体，格式: {"status": "目标状态名"}

    Returns:
        dict: 更新后的事件信息

    Raises:
        HTTPException 400: 缺少 status 字段或状态转换非法
        HTTPException 404: 事件不存在

    设计要点：
        - 状态机设计：VALID_STATUS_TRANSITIONS 是唯一的流转规则定义
        - 先查存在性 → 再校验合法性 → 最后执行更新（三段式模式）
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标事件，确保存在且属于当前故事
        event = session.query(Event).filter(
            Event.id == event_id,
            Event.story_id == story_id
        ).first()

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        # 步骤 2：校验请求中是否提供了新状态
        new_status = data.get("status")
        if not new_status:
            raise HTTPException(status_code=400, detail="status is required")

        # 步骤 3：校验状态转换是否合法
        # 从 VALID_STATUS_TRANSITIONS 中查找当前状态允许的下一个状态
        allowed = VALID_STATUS_TRANSITIONS.get(event.status, [])
        if new_status not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot transition from '{event.status}' to '{new_status}'. Allowed: {allowed}"
            )

        # 步骤 4：执行状态更新并持久化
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
