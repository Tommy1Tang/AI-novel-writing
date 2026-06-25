"""
任务管理 API (Quest Management API)

本模块提供故事中任务(Quest)的 CRUD 操作和生命周期状态管理功能。
任务是驱动剧情发展的核心要素，角色通过完成任务推进故事主线或支线。

任务状态流转（单向递进，不可逆）：
    locked → ready → active → completed / failed
    - locked:    锁定状态，前置条件（前置任务/事件）未满足，不可接取
    - ready:     就绪状态，前置条件已满足，角色可以开始执行
    - active:    进行中状态，角色正在执行该任务
    - completed: 已完成状态，任务目标已达成
    - failed:    已失败状态，任务未能在期限内完成或条件已失效

API 端点说明：
- POST   /                     创建新任务
- GET    /                     获取任务列表（支持按状态筛选）
- GET    /{quest_id}           获取指定任务的详细信息
- PUT    /{quest_id}           更新任务的字段信息
- DELETE /{quest_id}           删除指定任务
- PUT    /{quest_id}/status    更新任务状态（严格遵循状态流转规则）
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Quest
from modules.common.utils import generate_id

router = APIRouter()

# ---------------------------------------------------------------------------
# 任务状态流转规则定义（状态机）
# 每个状态严格定义了可转换的下一个状态：
#   locked    → ready（前置条件满足后解锁）
#   ready     → active（开始执行）
#   active    → completed（成功达成）或 failed（失败）
# 终态（completed/failed）不可再转换。
#
# 与 events.py、foreshadows.py 的状态机设计保持一致的风格。
# ---------------------------------------------------------------------------
VALID_STATUS_TRANSITIONS = {
    "locked": ["ready"],
    "ready": ["active"],
    "active": ["completed", "failed"],
}


def _quest_to_dict(quest: Quest) -> dict:
    """
    将 Quest ORM 对象序列化为前端可用的 JSON 字典。

    对 prerequisite_quests、prerequisite_events、related_characters、
    rewards 等 JSON 字段做反序列化，返回 Python 原生对象。

    Args:
        quest: Quest ORM 数据库对象（SQLAlchemy 模型实例）

    Returns:
        dict: 任务信息字典，包含：
            - id / story_id: 主键和外键
            - name / description: 任务名称和描述
            - type: 任务类型（如 main/side/daily）
            - status: 当前生命周期状态
            - prerequisite_quests: 前置任务 ID 列表（JSON 反序列化）
            - prerequisite_events: 前置事件 ID 列表（JSON 反序列化）
            - start_time / deadline: 开始和截止时间
            - start_total_days: 用于时间触发的精确天数
            - related_location_id: 关联场景 ID
            - related_characters: 关联角色 ID 列表（JSON 反序列化）
            - rewards: 任务奖励列表（JSON 反序列化）
    """
    return {
        "id": quest.id,
        "story_id": quest.story_id,
        "name": quest.name,
        "description": quest.description,
        "type": quest.type,
        "status": quest.status,
        # JSON 数组字段：前置任务/事件 ID 列表（反序列化）
        "prerequisite_quests": json.loads(quest.prerequisite_quests) if quest.prerequisite_quests else [],
        "prerequisite_events": json.loads(quest.prerequisite_events) if quest.prerequisite_events else [],
        "start_time": quest.start_time,
        "start_total_days": quest.start_total_days,
        "deadline": quest.deadline,
        "related_location_id": quest.related_location_id,
        "related_characters": json.loads(quest.related_characters) if quest.related_characters else [],
        "rewards": json.loads(quest.rewards) if quest.rewards else [],
    }


@router.post("/")
async def create_quest(story_id: str, data: dict):
    """
    创建一个新的任务。

    新任务默认状态为 "locked"（锁定状态），
    需满足前置条件后通过 /{quest_id}/status 推进到 ready。
    如果设置了 start_total_days，时间推进到对应天数时任务会自动解锁。

    Args:
        story_id: 所属故事的 ID（路径参数）
        data: 任务创建数据（请求体 JSON），支持字段：
            - name (str, recommended): 任务名称
            - description (str, optional): 任务详细描述
            - type (str, optional): 任务类型（如 main/side/daily）
            - status (str, optional): 初始状态，默认 "locked"
            - prerequisite_quests (list[str], optional): 前置任务 ID 列表
            - prerequisite_events (list[str], optional): 前置事件 ID 列表
            - start_time (str, optional): 可接取开始时间（自由文本描述）
            - start_total_days (int, optional): 可接取开始总天数（到达后自动 locked→ready）
            - deadline (str, optional): 截止时间
            - related_location_id (str, optional): 关联场景 ID
            - related_characters (list[str], optional): 关联角色 ID 列表
            - rewards (list[dict], optional): 任务奖励列表

    Returns:
        dict: 创建成功的任务信息

    Raises:
        HTTPException 400: 数据库写入异常
    """
    session = get_session(story_id)
    try:
        # 构造 Quest ORM 对象，所有 JSON 字段需先序列化
        quest = Quest(
            id=data.get("id", generate_id()),
            story_id=story_id,
            name=data.get("name"),
            description=data.get("description"),
            type=data.get("type"),
            status=data.get("status", "locked"),  # 默认锁定状态
            # JSON 数组字段需要序列化后存入数据库
            prerequisite_quests=json.dumps(data.get("prerequisite_quests", []), ensure_ascii=False),
            prerequisite_events=json.dumps(data.get("prerequisite_events", []), ensure_ascii=False),
            start_time=data.get("start_time"),
            start_total_days=data.get("start_total_days"),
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
    获取故事的任务列表。

    支持按任务状态进行筛选，结果按创建时间正序排列（最早的在前）。
    常用于故事编写页面展示当前活跃任务，辅助作者规划剧情走向。

    Args:
        story_id: 所属故事的 ID（路径参数）
        status: 任务状态筛选条件（查询参数，可选），
                可选值: locked / ready / active / completed / failed

    Returns:
        list[dict]: 任务信息字典列表

    设计要点：
        - 状态筛选通过可选查询参数实现
        - 按创建时间正序使最早创建的任务排在前面
    """
    session = get_session(story_id)
    try:
        # 步骤 1：构建基础查询
        query = session.query(Quest).filter(Quest.story_id == story_id)
        # 步骤 2：按状态筛选（可选）
        if status:
            query = query.filter(Quest.status == status)
        # 步骤 3：按创建时间正序排列
        quests = query.order_by(Quest.created_at).all()

        return [_quest_to_dict(q) for q in quests]
    finally:
        session.close()


@router.get("/{quest_id}")
async def get_quest(story_id: str, quest_id: str):
    """
    获取指定任务的详细信息。

    通过 story_id（所属故事）和 quest_id（任务 ID）联合查询，
    确保只能访问当前故事范围内的任务。

    Args:
        story_id: 所属故事的 ID（路径参数）
        quest_id: 目标任务的 ID（路径参数）

    Returns:
        dict: 任务详细信息（经过 _quest_to_dict 序列化）

    Raises:
        HTTPException 404: 任务不存在或不属于当前故事
    """
    session = get_session(story_id)
    try:
        # 联合主键查询：story_id + id 双重校验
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
    更新任务的指定字段（部分更新/PATCH 语义）。

    仅修改请求体中显式提供的字段，未传字段保持不变。
    支持更新 name、description、type 及前置条件、时间、关联角色等信息。
    注意：status 字段不在此处更新，应使用 /{quest_id}/status 端点。

    Args:
        story_id: 所属故事的 ID（路径参数）
        quest_id: 目标任务的 ID（路径参数）
        data: 需要更新的字段字典（请求体 JSON）

    Returns:
        dict: 更新后的任务信息

    Raises:
        HTTPException 404: 任务不存在
        HTTPException 400: 数据库写入异常
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标任务
        quest = session.query(Quest).filter(
            Quest.id == quest_id,
            Quest.story_id == story_id
        ).first()

        if not quest:
            raise HTTPException(status_code=404, detail="Quest not found")

        # 步骤 2：部分更新
        if "name" in data:
            quest.name = data["name"]
        if "description" in data:
            quest.description = data["description"]
        if "type" in data:
            quest.type = data["type"]
        # JSON 数组字段需先序列化
        if "prerequisite_quests" in data:
            quest.prerequisite_quests = json.dumps(data["prerequisite_quests"], ensure_ascii=False)
        if "prerequisite_events" in data:
            quest.prerequisite_events = json.dumps(data["prerequisite_events"], ensure_ascii=False)
        if "start_time" in data:
            quest.start_time = data["start_time"]
        if "start_total_days" in data:
            quest.start_total_days = data["start_total_days"]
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
    从数据库中物理删除指定的任务。

    注意：此操作不可逆，数据会从 story.db 中永久移除。
    如需标记任务为已完成/失败，请使用 /{quest_id}/status 端点更新状态。

    Args:
        story_id: 所属故事的 ID（路径参数）
        quest_id: 目标任务的 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Quest deleted"}

    Raises:
        HTTPException 404: 任务不存在
        HTTPException 400: 数据库删除异常
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标任务
        quest = session.query(Quest).filter(
            Quest.id == quest_id,
            Quest.story_id == story_id
        ).first()

        if not quest:
            raise HTTPException(status_code=404, detail="Quest not found")

        # 步骤 2：物理删除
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
    更新任务的生命周期状态（状态机流转）。

    严格按照 VALID_STATUS_TRANSITIONS 定义的状态流转规则推进：
      locked → ready → active → completed / failed
    不允许跳过中间状态、逆向流转或从终态继续流转。

    Args:
        story_id: 所属故事的 ID（路径参数）
        quest_id: 目标任务的 ID（路径参数）
        data: 状态更新请求体，格式: {"status": "目标状态名"}

    Returns:
        dict: 状态更新后的任务信息

    Raises:
        HTTPException 400: 缺少 status 字段或状态转换非法
        HTTPException 404: 任务不存在

    设计要点：
        - 三段式校验：存在性 → 参数合法性 → 状态转换合法性
        - 状态机字典定义了唯一的流转规则
        - 与其他状态机 API（events/foreshadows）保持设计一致
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标任务，确保存在
        quest = session.query(Quest).filter(
            Quest.id == quest_id,
            Quest.story_id == story_id
        ).first()

        if not quest:
            raise HTTPException(status_code=404, detail="Quest not found")

        # 步骤 2：验证请求中是否提供了新状态
        new_status = data.get("status")
        if not new_status:
            raise HTTPException(status_code=400, detail="status is required")

        # 步骤 3：检查状态转换是否合法
        current_status = quest.status
        allowed_transitions = VALID_STATUS_TRANSITIONS.get(current_status, [])

        if new_status not in allowed_transitions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status transition: {current_status} -> {new_status}. Allowed: {allowed_transitions}"
            )

        # 步骤 4：执行状态更新并持久化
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
