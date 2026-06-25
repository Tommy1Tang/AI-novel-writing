"""
伏笔管理 API (Foreshadow Management API)

本模块提供故事中伏笔(Foreshadow)的 CRUD 操作和生命周期管理功能。
伏笔是故事创作中的重要叙事手法——先埋设线索，在适当时机回收揭示，形成前后呼应的效果。

伏笔状态流转（线性递进，不可逆）：
    pending → ready → activated
    - pending:   已埋设阶段，伏笔已创建但条件尚未成熟
    - ready:     条件已满足阶段，可以在剧情中回收利用
    - activated: 已回收/揭示阶段，伏笔已在章节中被回收展开，终态不可再变更

API 端点：
- GET    /                          获取伏笔列表（支持按状态筛选）
- GET    /{foreshadow_id}           获取单个伏笔的详细信息
- POST   /                          创建新的伏笔
- PUT    /{foreshadow_id}           更新伏笔的内容或关联信息
- DELETE /{foreshadow_id}           删除伏笔
- PUT    /{foreshadow_id}/activate  将伏笔状态推进一步（按状态机规则）
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Foreshadow
from modules.common.utils import generate_id

router = APIRouter()

# ---------------------------------------------------------------------------
# 伏笔状态转换规则定义（状态机）
# 状态机严格按线性顺序流转，不允许跳过中间状态：
#   pending → ready → activated
# activated 为终态，无后续可转换状态。
# 与 events.py 的 VALID_STATUS_TRANSITIONS 设计思路一致。
# ---------------------------------------------------------------------------
STATUS_TRANSITIONS = {
    "pending": ["ready"],      # pending → ready：条件成熟
    "ready": ["activated"],    # ready → activated：回收揭示
    "activated": []            # activated 是终态，不可再转换
}


def _serialize_foreshadow(f: Foreshadow) -> dict:
    """
    将 Foreshadow ORM 对象序列化为前端可用的 JSON 字典。

    对 activation_conditions、related_characters、related_locations
    等 JSON 字段做反序列化，返回 Python 原生对象。

    Args:
        f: Foreshadow ORM 数据库对象（SQLAlchemy 模型实例）

    Returns:
        dict: 伏笔信息字典，包含：
            - id / story_id: 主键和外键
            - chapter_created: 伏笔埋设的章节号
            - content: 伏笔内容描述
            - status: 当前生命周期状态
            - activation_conditions: 激活条件（JSON 反序列化后的 dict）
            - activation_chapter: 回收揭示的章节号
            - related_characters / related_locations: 关联的角色和场景 ID 列表
            - result_quest_id / result_event_id: 伏笔揭示后产生的任务/事件 ID
            - created_at / updated_at: 时间戳
    """
    return {
        "id": f.id,
        "story_id": f.story_id,
        "chapter_created": f.chapter_created,
        "content": f.content,
        "status": f.status,
        # activation_conditions 在数据库中是 JSON 字符串，反序列化为 dict
        "activation_conditions": json.loads(f.activation_conditions) if f.activation_conditions else None,
        "activation_chapter": f.activation_chapter,
        # related_characters 和 related_locations 在数据库中是 JSON 字符串，反序列化为 list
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
    获取故事的所有伏笔列表。

    支持按伏笔状态进行筛选，结果按创建时间倒序排列（最新的在前）。
    常用于故事编写页面展示未回收的伏笔，帮助作者了解当前伏笔布局。

    Args:
        story_id: 所属故事的 ID（路径参数）
        status: 伏笔状态筛选条件（查询参数，可选），
                可选值: pending / ready / activated

    Returns:
        list[dict]: 伏笔信息字典列表，每个元素由 _serialize_foreshadow 序列化

    设计要点：
        - Query 参数使用 FastAPI 的 Query 类做详细描述
        - 筛选按需追加到 query chain，无需多重 if-else
        - session 在 finally 中确保关闭
    """
    session = get_session(story_id)
    try:
        # 步骤 1：构建基础查询，筛选属于当前故事的伏笔
        query = session.query(Foreshadow).filter(Foreshadow.story_id == story_id)
        # 步骤 2：若传入了 status 参数，追加状态过滤
        if status:
            query = query.filter(Foreshadow.status == status)
        # 步骤 3：按创建时间倒序排列
        foreshadows = query.order_by(Foreshadow.created_at.desc()).all()

        return [_serialize_foreshadow(f) for f in foreshadows]
    finally:
        session.close()


@router.get("/{foreshadow_id}")
async def get_foreshadow(story_id: str, foreshadow_id: str):
    """
    获取指定伏笔的详细信息。

    通过 story_id（所属故事）和 foreshadow_id（伏笔 ID）联合查询，
    确保只能访问当前故事范围内的伏笔。

    Args:
        story_id: 所属故事的 ID（路径参数）
        foreshadow_id: 目标伏笔的 ID（路径参数）

    Returns:
        dict: 伏笔详细信息（经过 _serialize_foreshadow 序列化）

    Raises:
        HTTPException 404: 伏笔不存在或不属于当前故事
    """
    session = get_session(story_id)
    try:
        # 联合主键查询：story_id + id 双重校验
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
    在故事中埋设一个新的伏笔。

    新伏笔创建时默认状态为 pending（待激活）。
    content 字段为必填项，用于描述伏笔的具体内容。
    JSON 类型字段（activation_conditions 等）在入库前会被序列化。

    Args:
        story_id: 所属故事的 ID（路径参数）
        data: 伏笔创建数据（请求体 JSON），字段说明：
            - content (str, required): 伏笔内容描述（必填）
            - chapter_created (int, optional): 伏笔埋设的章节号
            - activation_conditions (dict, optional): 激活条件配置
            - related_characters (list[str], optional): 关联角色 ID 列表
            - related_locations (list[str], optional): 关联场景 ID 列表

    Returns:
        dict: 创建成功的伏笔信息

    Raises:
        HTTPException 400: content 为空或数据库写入异常

    设计要点：
        - 前置校验：先检查 content 再操作数据库
        - status 默认 "pending"（新伏笔待激活）
    """
    # 前置校验：content 为必填字段
    if not data.get("content"):
        raise HTTPException(status_code=400, detail="content is required")

    session = get_session(story_id)
    try:
        # 构造 Foreshadow ORM 对象，status 默认 "pending"
        foreshadow = Foreshadow(
            id=generate_id(),
            story_id=story_id,
            chapter_created=data.get("chapter_created"),
            content=data["content"],
            status="pending",  # 新伏笔默认待激活状态
            # JSON 字段需序列化后入库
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
    更新伏笔的信息字段（部分更新/PATCH 语义）。

    仅修改请求体中显式提供的字段，未传字段保持不变。
    支持更新 content、chapter_created、activation_conditions、
    related_characters、related_locations、result_quest_id、result_event_id。
    注意：status 字段不在此处更新，应使用 /{foreshadow_id}/activate 端点。

    Args:
        story_id: 所属故事的 ID（路径参数）
        foreshadow_id: 目标伏笔的 ID（路径参数）
        data: 需要更新的字段字典（请求体 JSON）

    Returns:
        dict: 更新后的伏笔信息

    Raises:
        HTTPException 404: 伏笔不存在
        HTTPException 400: 数据库写入异常
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标伏笔
        foreshadow = session.query(Foreshadow).filter(
            Foreshadow.id == foreshadow_id,
            Foreshadow.story_id == story_id
        ).first()

        if not foreshadow:
            raise HTTPException(status_code=404, detail="Foreshadow not found")

        # 步骤 2：部分更新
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
    从数据库中物理删除指定的伏笔。

    注意：此操作不可逆，数据会从 story.db 中永久移除。
    如需标记伏笔为已完成，请使用 /{foreshadow_id}/activate 端点推进状态至 activated。

    Args:
        story_id: 所属故事的 ID（路径参数）
        foreshadow_id: 目标伏笔的 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Foreshadow deleted"}

    Raises:
        HTTPException 404: 伏笔不存在
        HTTPException 400: 数据库删除异常
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标伏笔
        foreshadow = session.query(Foreshadow).filter(
            Foreshadow.id == foreshadow_id,
            Foreshadow.story_id == story_id
        ).first()

        if not foreshadow:
            raise HTTPException(status_code=404, detail="Foreshadow not found")

        # 步骤 2：物理删除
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
    将伏笔状态沿状态机推进一个阶段。

    状态流转规则：pending → ready → activated（线性不可逆）
    - pending 状态的伏笔调用后变为 ready（条件成熟）
    - ready 状态的伏笔调用后变为 activated（已回收揭示）
    - activated 是终态，再次调用会返回 400 错误

    当推进到 activated 时，可传入 activation_chapter 记录回收章节号。

    Args:
        story_id: 所属故事的 ID（路径参数）
        foreshadow_id: 目标伏笔的 ID（路径参数）
        data: 可选参数（请求体 JSON）：
            - activation_chapter (int, optional): 伏笔回收时的章节号

    Returns:
        dict: 状态更新后的伏笔信息

    Raises:
        HTTPException 404: 伏笔不存在
        HTTPException 400: 已在终态无法继续推进，或数据库异常

    设计要点：
        - 与 events.py 的状态更新不同，本接口自动推导下一个状态
        - 从 STATUS_TRANSITIONS 查询当前状态的允许后继
        - activated 时记录回收章节号用于叙事分析
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标伏笔
        foreshadow = session.query(Foreshadow).filter(
            Foreshadow.id == foreshadow_id,
            Foreshadow.story_id == story_id
        ).first()

        if not foreshadow:
            raise HTTPException(status_code=404, detail="Foreshadow not found")

        # 步骤 2：查询当前状态允许的下一个状态
        current_status = foreshadow.status
        allowed_next = STATUS_TRANSITIONS.get(current_status, [])

        # 步骤 3：无允许的下一个状态（即已是 activated 终态）
        if not allowed_next:
            raise HTTPException(
                status_code=400,
                detail=f"Foreshadow is already '{current_status}', cannot activate further"
            )

        # 步骤 4：取第一个（也是唯一一个）允许的下一个状态
        next_status = allowed_next[0]
        foreshadow.status = next_status

        # 步骤 5：如果推进到终态 activated，记录回收章节号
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
